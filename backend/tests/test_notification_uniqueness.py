import pytest
from uuid import uuid4
from sqlalchemy.exc import IntegrityError

from app.models.user1 import User
from app.models.monitor1 import Monitor
from app.models.alert_rule1 import AlertRule
from app.models.alert_event1 import AlertEvent
from app.models.monitoring_result1 import MonitoringResult
from app.models.notification1 import NotificationDelivery
from app.services.alert_service import evaluate_alert_rules
from app.services.notification_service import queue_notification


def create_test_alert(db_session):
    """Create a user, monitor, alert rule and active alert event."""

    user = User(
        id=str(uuid4()),
        name="Uniqueness Test",
        email=f"{uuid4()}@example.test",
        hashed_password="test-password",
    )

    db_session.add(user)
    db_session.flush()

    monitor = Monitor(
        id=str(uuid4()),
        user_id=user.id,
        name="Uniqueness Monitor",
        url="https://example.test",
        interval_seconds=60,
        enabled=True,
        status="down",
    )

    db_session.add(monitor)
    db_session.flush()

    rule = AlertRule(
        monitor_id=monitor.id,
        name="Uniqueness Alert",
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
        error_message="Test failure",
    )

    db_session.add_all([rule, result])
    db_session.flush()

    evaluate_alert_rules(db_session, monitor, result)
    db_session.commit()

    event = (
        db_session.query(AlertEvent)
        .filter_by(rule_id=rule.id)
        .one()
    )

    return user, event


def test_queue_notification_prevents_duplicate_event_type(db_session):
    user, event = create_test_alert(db_session)

    original = (
        db_session.query(NotificationDelivery)
        .filter_by(
            alert_event_id=event.id,
            notification_type="alert",
        )
        .one()
    )

    duplicate = queue_notification(
        db=db_session,
        user_id=user.id,
        alert_event_id=event.id,
        recipient_email=user.email,
        notification_type="alert",
        subject="Duplicate alert",
        message="This should not create another notification.",
    )

    db_session.commit()

    assert duplicate.id == original.id

    count = (
        db_session.query(NotificationDelivery)
        .filter_by(
            alert_event_id=event.id,
            notification_type="alert",
        )
        .count()
    )

    assert count == 1


def test_same_event_can_have_alert_and_recovery_notifications(db_session):
    user, event = create_test_alert(db_session)

    recovery = queue_notification(
        db=db_session,
        user_id=user.id,
        alert_event_id=event.id,
        recipient_email=user.email,
        notification_type="recovery",
        subject="API recovered",
        message="The monitored API has recovered.",
    )

    db_session.commit()

    assert recovery.notification_type == "recovery"

    count = (
        db_session.query(NotificationDelivery)
        .filter_by(alert_event_id=event.id)
        .count()
    )

    assert count == 2


def test_database_rejects_duplicate_notification_pair(db_session):
    user, event = create_test_alert(db_session)

    duplicate = NotificationDelivery(
        id=str(uuid4()),
        user_id=user.id,
        alert_event_id=event.id,
        recipient_email=user.email,
        notification_type="alert",
        subject="Duplicate database test",
        message="Testing database uniqueness.",
        status="pending",
        attempts=0,
        max_attempts=5,
    )

    db_session.add(duplicate)

    with pytest.raises(IntegrityError):
        db_session.flush()

    db_session.rollback()

    count = (
        db_session.query(NotificationDelivery)
        .filter_by(
            alert_event_id=event.id,
            notification_type="alert",
        )
        .count()
    )

    assert count == 1