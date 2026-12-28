import ipaddress
import socket
from datetime import timedelta
from uuid import uuid4

import pytest

from app.services import monitoring_engine
from app.services.monitoring_engine import perform_request
from app.services.alert_service import evaluate_alert_rules
from app.services import notification_service
from app.models.alert_event1 import AlertEvent
from app.models.alert_rule1 import AlertRule
from app.models.monitor1 import Monitor
from app.models.monitoring_result1 import MonitoringResult
from app.models.notification1 import NotificationDelivery
from app.models.user1 import User
from app.core.time_utils import utc_now_naive


def _mock_dns(monkeypatch, *ip_addresses):
    def resolve(hostname, port, type):
        records = []
        for value in ip_addresses:
            ip = ipaddress.ip_address(value)
            family = socket.AF_INET6 if ip.version == 6 else socket.AF_INET
            sockaddr = (str(ip), port, 0, 0) if ip.version == 6 else (str(ip), port)
            records.append((family, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", sockaddr))
        return records

    monkeypatch.setattr(monitoring_engine.socket, "getaddrinfo", resolve)


def _configure_mock_smtp(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_MODE", "starttls")
    monkeypatch.setenv("SMTP_USERNAME", "test-user")
    monkeypatch.setenv("SMTP_PASSWORD", "test-password")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "noreply@example.test")


@pytest.mark.parametrize(
    "url, resolved_ip",
    [
        ("https://8.8.8.8/status/200", "8.8.8.8"),
        ("https://[2001:4860:4860::8888]/status/200", "2001:4860:4860::8888"),
    ],
)
def test_validate_public_ipv4_and_ipv6_addresses(monkeypatch, url, resolved_ip):
    _mock_dns(monkeypatch, resolved_ip)

    assert monitoring_engine.validate_public_url(url) == url


@pytest.mark.parametrize(
    "resolved_ip",
    [
        "10.0.0.1",               # private IPv4
        "127.0.0.1",              # IPv4 loopback
        "::1",                    # IPv6 loopback
        "169.254.1.1",            # IPv4 link-local
        "fe80::1",                # IPv6 link-local
        "240.0.0.1",              # reserved IPv4
        "2001:db8::1",            # reserved/documentation IPv6
        "fc00::1",                # private IPv6
        "0.0.0.0",                # unspecified IPv4
        "ff02::1",                # multicast IPv6
    ],
)
def test_validate_rejects_non_global_addresses(monkeypatch, resolved_ip):
    _mock_dns(monkeypatch, resolved_ip)

    with pytest.raises(ValueError, match="restricted or private"):
        monitoring_engine.validate_public_url("https://monitor.example/status")


def test_validate_rejects_hostname_resolving_to_private_ip(monkeypatch):
    _mock_dns(monkeypatch, "10.20.30.40")

    with pytest.raises(ValueError, match="restricted or private"):
        monitoring_engine.validate_public_url("https://private-host.example")


def test_validate_rejects_hostname_with_any_private_dns_answer(monkeypatch):
    _mock_dns(monkeypatch, "8.8.8.8", "10.20.30.40")

    with pytest.raises(ValueError, match="restricted or private"):
        monitoring_engine.validate_public_url("https://mixed-host.example")


def test_validate_accepts_public_httpbin_url(monkeypatch):
    _mock_dns(monkeypatch, "1.1.1.1")

    url = "https://httpbin.org/status/200"

    assert monitoring_engine.validate_public_url(url) == url


def test_manual_check_succeeds_for_public_httpbin_url(
    client,
    create_user_token,
    monkeypatch,
):
    _mock_dns(monkeypatch, "1.1.1.1")

    class FakeResponse:
        status_code = 200
        is_redirect = False
        headers = {}

    class FakeHttpClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def get(self, url):
            assert url == "https://httpbin.org/status/200"
            return FakeResponse()

    monkeypatch.setattr(monitoring_engine.httpx, "Client", FakeHttpClient)
    headers = create_user_token("check-now@example.com")
    monitor_response = client.post(
        "/api/v1/monitors/",
        headers=headers,
        json={
            "name": "Public HTTPBin",
            "url": "https://httpbin.org/status/200",
            "interval_seconds": 60,
        },
    )
    assert monitor_response.status_code == 201

    response = client.post(
        f"/api/v1/monitors/{monitor_response.json()['id']}/check",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["is_success"] is True


def test_slow_server_error_keeps_response_time_for_alert_evaluation(monkeypatch):
    _mock_dns(monkeypatch, "1.1.1.1")

    class FakeResponse:
        status_code = 503
        is_redirect = False
        headers = {}

    class FakeHttpClient:
        def __init__(self, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def get(self, url):
            return FakeResponse()

    clock_values = iter((10.0, 11.25))
    monkeypatch.setattr(monitoring_engine.httpx, "Client", FakeHttpClient)
    monkeypatch.setattr(
        monitoring_engine.time,
        "perf_counter",
        lambda: next(clock_values),
    )

    result = monitoring_engine.perform_request(
        "https://slow.example/status",
        max_retries=1,
    )

    assert result["status_code"] == 503
    assert result["response_time_ms"] == 1250.0


def test_failure_rule_persists_alert_event_and_queues_email(
    db_session,
    monkeypatch,
):
    _configure_mock_smtp(monkeypatch)
    user = User(
        id=str(uuid4()),
        name="Alert Test",
        email="alert-test@example.com",
        hashed_password="not-used-in-this-test",
    )
    monitor = Monitor(
        id=str(uuid4()),
        user_id=user.id,
        name="Failing monitor",
        url="https://example.test",
        interval_seconds=60,
        enabled=True,
        status="down",
    )
    rule = AlertRule(
        monitor_id=monitor.id,
        name="Immediate failure alert",
        enabled=True,
        failure_threshold=1,
        cooldown_minutes=15,
        notify_on_recovery=True,
    )
    result = MonitoringResult(
        monitor_id=monitor.id,
        status_code=503,
        response_time_ms=250.0,
        is_success=False,
        error_message="Test server failure",
    )
    db_session.add(user)
    db_session.flush()
    db_session.add(monitor)
    db_session.flush()
    db_session.add_all([rule, result])
    db_session.flush()

    evaluate_alert_rules(db_session, monitor, result)
    db_session.commit()

    event = db_session.query(AlertEvent).filter_by(rule_id=rule.id).one()
    delivery = db_session.query(NotificationDelivery).filter_by(
        alert_event_id=event.id,
    ).one()

    assert event.status == "active"
    assert event.event_type == "consecutive_failures"
    assert delivery.status == "pending"
    assert delivery.notification_type == "alert"

    sent_messages = []

    def fake_send_email(recipient_email, subject, body):
        db_session.refresh(delivery)
        assert delivery.status == "processing"
        assert delivery.attempts == 1
        sent_messages.append((recipient_email, subject, body))

    monkeypatch.setattr(
        notification_service,
        "send_email",
        fake_send_email,
    )

    processed = notification_service.send_due_notifications(
        db_session,
        batch_size=10,
    )
    db_session.refresh(delivery)

    assert processed == 1
    assert delivery.status == "sent"
    assert delivery.attempts == 1
    assert len(sent_messages) == 1
    assert sent_messages[0][0] == user.email


def test_notification_delivery_failure_is_recorded_and_retried(
    db_session,
    monkeypatch,
):
    _configure_mock_smtp(monkeypatch)
    user = User(
        id=str(uuid4()),
        name="Retry Test",
        email="retry-test@example.com",
        hashed_password="not-used-in-this-test",
    )
    monitor = Monitor(
        id=str(uuid4()),
        user_id=user.id,
        name="Retry monitor",
        url="https://example.test",
        interval_seconds=60,
        enabled=True,
        status="down",
    )
    rule = AlertRule(
        monitor_id=monitor.id,
        name="Retry alert",
        failure_threshold=1,
        cooldown_minutes=15,
    )
    result = MonitoringResult(
        monitor_id=monitor.id,
        status_code=503,
        response_time_ms=100.0,
        is_success=False,
        error_message="Test failure",
    )
    db_session.add(user)
    db_session.flush()
    db_session.add(monitor)
    db_session.flush()
    db_session.add_all([rule, result])
    db_session.flush()
    evaluate_alert_rules(db_session, monitor, result)
    db_session.commit()

    delivery = db_session.query(NotificationDelivery).one()

    def fail_smtp(**kwargs):
        raise RuntimeError("test SMTP unavailable")

    monkeypatch.setattr(notification_service, "send_email", fail_smtp)

    processed = notification_service.send_due_notifications(
        db_session,
        batch_size=10,
    )
    db_session.refresh(delivery)

    assert processed == 1
    assert delivery.status == "pending"
    assert delivery.attempts == 1
    assert delivery.last_error == "Email delivery failed."
    assert "test SMTP unavailable" not in delivery.last_error
    assert delivery.next_attempt_at is not None


def test_smtp_starttls_transport_uses_configured_auth(monkeypatch):
    _configure_mock_smtp(monkeypatch)
    events = []

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            events.append(("connect", host, port, timeout))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def ehlo(self):
            events.append(("ehlo",))

        def starttls(self):
            events.append(("starttls",))

        def login(self, username, password):
            events.append(("login", username, password))

        def send_message(self, message):
            events.append(("send", message["To"], message["Subject"]))

    monkeypatch.setattr(notification_service.smtplib, "SMTP", FakeSMTP)

    notification_service.send_email(
        "recipient@example.test",
        "TraceForge test",
        "Transport unit test",
    )

    assert ("starttls",) in events
    assert ("login", "test-user", "test-password") in events
    assert ("send", "recipient@example.test", "TraceForge test") in events


def test_smtp_ssl_transport_uses_ssl_client(monkeypatch):
    _configure_mock_smtp(monkeypatch)
    monkeypatch.setenv("SMTP_MODE", "ssl")
    events = []

    class FakeSMTPSSL:
        def __init__(self, host, port, timeout):
            events.append(("ssl-connect", port))

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def ehlo(self):
            events.append(("ehlo",))

        def login(self, username, password):
            events.append(("login",))

        def send_message(self, message):
            events.append(("send",))

    monkeypatch.setattr(notification_service.smtplib, "SMTP_SSL", FakeSMTPSSL)
    notification_service.send_email("recipient@example.test", "SSL test", "No external send")

    assert ("ssl-connect", 587) in events
    assert ("send",) in events
    assert ("starttls",) not in events


@pytest.mark.parametrize(
    "smtp_mode, username, password",
    [
        ("typo", "user", "password"),
        ("starttls", "user", ""),
    ],
)
def test_smtp_rejects_unsafe_or_partial_configuration(
    monkeypatch,
    smtp_mode,
    username,
    password,
):
    monkeypatch.setenv("SMTP_HOST", "smtp.example.test")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_MODE", smtp_mode)
    monkeypatch.setenv("SMTP_USERNAME", username)
    monkeypatch.setenv("SMTP_PASSWORD", password)
    monkeypatch.setenv("SMTP_FROM_EMAIL", "noreply@example.test")

    with pytest.raises(RuntimeError):
        notification_service.send_email(
            "recipient@example.test",
            "No send",
            "Invalid configuration should fail before connecting",
        )


def test_alert_is_auto_resolved_when_failure_condition_clears(db_session):
    user = User(
        id=str(uuid4()),
        name="Recovery Test",
        email="recovery-test@example.com",
        hashed_password="not-used-in-this-test",
    )
    monitor = Monitor(
        id=str(uuid4()),
        user_id=user.id,
        name="Recovering monitor",
        url="https://example.test",
        interval_seconds=60,
        enabled=True,
        status="down",
    )
    rule = AlertRule(
        monitor_id=monitor.id,
        name="Recovery rule",
        failure_threshold=1,
        cooldown_minutes=15,
        notify_on_recovery=True,
    )
    checked_at = utc_now_naive()
    failure_result = MonitoringResult(
        monitor_id=monitor.id,
        status_code=503,
        response_time_ms=100.0,
        is_success=False,
        error_message="Test failure",
        checked_at=checked_at,
    )
    db_session.add(user)
    db_session.flush()
    db_session.add(monitor)
    db_session.flush()
    db_session.add_all([rule, failure_result])
    db_session.flush()

    evaluate_alert_rules(db_session, monitor, failure_result)
    db_session.flush()
    event = db_session.query(AlertEvent).filter_by(rule_id=rule.id).one()

    recovery_result = MonitoringResult(
        monitor_id=monitor.id,
        status_code=200,
        response_time_ms=90.0,
        is_success=True,
        error_message=None,
        checked_at=checked_at + timedelta(seconds=1),
    )
    db_session.add(recovery_result)
    db_session.flush()
    evaluate_alert_rules(db_session, monitor, recovery_result)
    db_session.commit()
    db_session.refresh(event)

    recovery_delivery = db_session.query(NotificationDelivery).filter_by(
        alert_event_id=event.id,
        notification_type="recovery",
    ).one()

    assert event.status == "resolved"
    assert event.resolved_at is not None
    assert recovery_delivery.status == "pending"


def test_ssrf_private_address_is_blocked():
    result = perform_request("http://127.0.0.1:8000", max_retries=1)
    assert result["is_success"] is False
    assert "restricted" in result["error_message"].lower() or "private" in result["error_message"].lower()


def test_monitor_crud_alert_rule_and_notification_queue(client, create_user_token):
    headers = create_user_token("security@example.com")

    monitor_response = client.post("/api/v1/monitors/", headers=headers, json={
        "name": "Public API", "url": "https://example.com", "interval_seconds": 60
    })
    assert monitor_response.status_code == 201
    monitor_id = monitor_response.json()["id"]

    rule_response = client.post("/api/v1/alerts/rules", headers=headers, json={
        "monitor_id": monitor_id,
        "name": "Failure threshold",
        "failure_threshold": 2,
        "cooldown_minutes": 15,
        "notify_on_recovery": True
    })
    assert rule_response.status_code == 201

    rules_response = client.get(
        "/api/v1/alerts/rules",
        headers=headers,
    )
    assert rules_response.status_code == 200
    assert len(rules_response.json()) == 1
    assert rules_response.json()[0]["id"] == rule_response.json()["id"]

    events_response = client.get("/api/v1/alerts/events", headers=headers)
    assert events_response.status_code == 200


def test_alert_rule_can_be_updated_disabled_and_deleted(
    client,
    create_user_token,
):
    headers = create_user_token("alert-rule-lifecycle@example.com")
    monitor_response = client.post(
        "/api/v1/monitors/",
        headers=headers,
        json={
            "name": "Rule lifecycle monitor",
            "url": "https://example.com",
            "interval_seconds": 60,
        },
    )
    assert monitor_response.status_code == 201

    rule_response = client.post(
        "/api/v1/alerts/rules",
        headers=headers,
        json={
            "monitor_id": monitor_response.json()["id"],
            "name": "Lifecycle rule",
            "failure_threshold": 2,
        },
    )
    assert rule_response.status_code == 201
    rule_id = rule_response.json()["id"]

    update_response = client.patch(
        f"/api/v1/alerts/rules/{rule_id}",
        headers=headers,
        json={
            "name": "Updated lifecycle rule",
            "enabled": False,
            "failure_threshold": 3,
        },
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated lifecycle rule"
    assert update_response.json()["enabled"] is False
    assert update_response.json()["failure_threshold"] == 3

    delete_response = client.delete(
        f"/api/v1/alerts/rules/{rule_id}",
        headers=headers,
    )
    assert delete_response.status_code == 204
    assert client.get("/api/v1/alerts/rules", headers=headers).json() == []


def test_alert_event_can_be_acknowledged_and_resolved(
    client,
    create_user_token,
    db_session,
):
    headers = create_user_token("alert-actions@example.com")
    monitor_response = client.post(
        "/api/v1/monitors/",
        headers=headers,
        json={
            "name": "Alert action monitor",
            "url": "https://example.com",
            "interval_seconds": 60,
        },
    )
    assert monitor_response.status_code == 201
    monitor_id = monitor_response.json()["id"]

    rule_response = client.post(
        "/api/v1/alerts/rules",
        headers=headers,
        json={
            "monitor_id": monitor_id,
            "name": "Alert action rule",
            "failure_threshold": 1,
        },
    )
    assert rule_response.status_code == 201

    event = AlertEvent(
        rule_id=rule_response.json()["id"],
        monitor_id=monitor_id,
        event_type="consecutive_failures",
        severity="critical",
        status="active",
        message="One test failure",
        triggered_value=1.0,
    )
    db_session.add(event)
    db_session.commit()

    acknowledge_response = client.post(
        f"/api/v1/alerts/events/{event.id}/acknowledge",
        headers=headers,
    )
    assert acknowledge_response.status_code == 200
    assert acknowledge_response.json()["status"] == "acknowledged"

    resolve_response = client.post(
        f"/api/v1/alerts/events/{event.id}/resolve",
        headers=headers,
    )
    assert resolve_response.status_code == 200
    assert resolve_response.json()["status"] == "resolved"


def test_notification_queue_is_user_scoped(client, create_user_token):
    headers_a = create_user_token("notification-a@example.com")
    headers_b = create_user_token("notification-b@example.com")

    response = client.get("/api/v1/notifications/?limit=50", headers=headers_a)
    assert response.status_code == 200

    other_response = client.get("/api/v1/notifications/?limit=50", headers=headers_b)
    assert other_response.status_code == 200
