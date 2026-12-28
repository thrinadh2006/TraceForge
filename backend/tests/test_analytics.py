from datetime import timedelta
from uuid import uuid4

from app.core.time_utils import utc_now_naive
from app.routes.incidents import get_reliability_metrics
from app.models.incident1 import Incident
from app.models.monitor1 import Monitor
from app.models.monitoring_result1 import MonitoringResult
from app.models.user1 import User
from app.services.availability_service import calculate_availability


def _seed_user_and_monitor(db_session):
    user = User(
        id=str(uuid4()),
        name="Analytics User",
        email=f"analytics-{uuid4()}@example.test",
        hashed_password="not-used-in-this-test",
    )
    db_session.add(user)
    db_session.flush()

    monitor = Monitor(
        id=str(uuid4()),
        user_id=user.id,
        name="Analytics endpoint",
        url="https://api.example.test/health",
        interval_seconds=60,
        enabled=True,
        status="up",
    )
    db_session.add(monitor)
    db_session.flush()
    return user, monitor


def test_availability_daily_trends_and_response_average_ignore_missing_times(db_session):
    user, monitor = _seed_user_and_monitor(db_session)
    checked_at = utc_now_naive()
    db_session.add_all([
        MonitoringResult(
            monitor_id=monitor.id,
            status_code=200,
            response_time_ms=100,
            is_success=True,
            checked_at=checked_at,
        ),
        MonitoringResult(
            monitor_id=monitor.id,
            status_code=503,
            response_time_ms=300,
            is_success=False,
            checked_at=checked_at + timedelta(seconds=1),
        ),
        MonitoringResult(
            monitor_id=monitor.id,
            status_code=None,
            response_time_ms=None,
            is_success=False,
            checked_at=checked_at + timedelta(seconds=2),
        ),
    ])
    db_session.flush()

    result = calculate_availability(db_session, user.id, period_days=7)

    assert result["total_monitors"] == 1
    assert result["total_checks"] == 3
    assert result["uptime_percentage"] == 33.33
    assert result["average_response_time_ms"] == 200.0
    assert len(result["daily_trends"]) == 1
    assert result["daily_trends"][0]["total_checks"] == 3
    assert result["daily_trends"][0]["failed_checks"] == 2


def test_analytics_endpoints_return_empty_and_real_user_scoped_data(
    client,
    create_user_token,
):
    headers = create_user_token("analytics-api@example.com")
    empty_availability = client.get(
        "/api/v1/availability/?period_days=7",
        headers=headers,
    )
    empty_reliability = client.get(
        "/api/v1/incidents/reliability?period_days=7",
        headers=headers,
    )

    assert empty_availability.status_code == 200
    assert empty_availability.json()["monitors"] == []
    assert empty_availability.json()["daily_trends"] == []
    assert empty_reliability.status_code == 200
    assert empty_reliability.json()["daily_trends"] == []


def test_open_incident_count_is_current_not_limited_to_period_start(db_session):
    user, monitor = _seed_user_and_monitor(db_session)
    now = utc_now_naive()
    db_session.add_all([
        Incident(
            id=str(uuid4()),
            monitor_id=monitor.id,
            title="Older still-open incident",
            status="open",
            failure_count=1,
            started_at=now - timedelta(days=12),
            last_failure_at=now - timedelta(days=12),
        ),
        Incident(
            id=str(uuid4()),
            monitor_id=monitor.id,
            title="Recent resolved incident",
            status="resolved",
            failure_count=1,
            started_at=now - timedelta(days=2),
            last_failure_at=now - timedelta(days=2),
            resolved_at=now - timedelta(days=1),
        ),
    ])
    db_session.commit()

    result = get_reliability_metrics(
        period_days=7,
        db=db_session,
        current_user=user,
    )

    assert result["open_incidents"] == 1
    assert result["total_incidents"] == 1
    assert result["resolved_incidents"] == 1
    assert result["daily_trends"]
