from datetime import timedelta

from sqlalchemy.orm import Session

from app.models.alert_rule1 import AlertRule
from app.models.alert_event1 import AlertEvent
from app.models.monitor1 import Monitor
from app.models.monitoring_result1 import MonitoringResult
from app.models.user1 import User
from app.core.time_utils import utc_now_naive
from app.services.audit_service import record_audit

from app.services.notification_service import queue_notification


def create_alert_notification(
    db: Session,
    monitor: Monitor,
    event: AlertEvent,
    notification_type: str
):

    user = (
        db.query(User)
        .filter(User.id == monitor.user_id)
        .first()
    )

    if not user or not user.email:
        return

    if notification_type == "recovery":

        subject = (
            f"[TraceForge] API Recovered - {monitor.name}"
        )

        message = (
            "Hello,\n\n"
            f"Your monitored API '{monitor.name}' has recovered.\n\n"
            f"Monitor: {monitor.name}\n"
            f"Alert ID: {event.id}\n"
            f"Recovery Time: {utc_now_naive()}\n\n"
            "The monitoring system has detected that "
            "the alert condition has cleared.\n\n"
            "TraceForge Monitoring System"
        )

    else:

        subject = (
            f"[TraceForge] {event.severity.upper()} Alert - "
            f"{monitor.name}"
        )

        message = (
            "Hello,\n\n"
            "TraceForge has detected an API monitoring problem.\n\n"
            f"Monitor: {monitor.name}\n"
            f"Severity: {event.severity.upper()}\n"
            f"Alert Type: {event.event_type}\n"
            f"Message: {event.message}\n"
            f"Alert ID: {event.id}\n"
            f"Detected At: {event.triggered_at}\n\n"
            "Please investigate the issue using your "
            "TraceForge dashboard.\n\n"
            "TraceForge Monitoring System"
        )

    queue_notification(
        db=db,
        user_id=user.id,
        alert_event_id=event.id,
        recipient_email=user.email,
        notification_type=notification_type,
        subject=subject,
        message=message
    )


def evaluate_alert_rules(
    db: Session,
    monitor: Monitor,
    result: MonitoringResult
):

    db.flush()

    rules = (
        db.query(AlertRule)
        .filter(
            AlertRule.monitor_id == monitor.id,
            AlertRule.enabled.is_(True)
        )
        .with_for_update()
        .all()
    )

    now = utc_now_naive()

    for rule in rules:

        recent_results = (
            db.query(MonitoringResult)
            .filter(
                MonitoringResult.monitor_id == monitor.id
            )
            .order_by(
                MonitoringResult.checked_at.desc()
            )
            .limit(rule.failure_threshold)
            .all()
        )

        failure_triggered = (
            len(recent_results) >= rule.failure_threshold
            and all(
                not item.is_success
                for item in recent_results
            )
        )

        slow_response_triggered = (
            rule.response_time_threshold_ms is not None
            and result.response_time_ms is not None
            and result.response_time_ms
            >= rule.response_time_threshold_ms
        )

        triggered = (
            failure_triggered
            or slow_response_triggered
        )

        active_event = (
            db.query(AlertEvent)
            .filter(
                AlertEvent.rule_id == rule.id,
                AlertEvent.status.in_(
                    ["active", "acknowledged"]
                )
            )
            .order_by(
                AlertEvent.triggered_at.desc()
            )
            .first()
        )

        # --------------------------------
        # RECOVERY
        # --------------------------------

        if not triggered:

            if active_event:

                active_event.status = "resolved"

                active_event.resolved_at = now

                record_audit(
                    db,
                    actor=None,
                    action="alert.auto_resolved",
                    resource_type="alert_event",
                    resource_id=active_event.id,
                    details={"monitor_id": monitor.id, "rule_id": rule.id},
                )

                if rule.notify_on_recovery:

                    create_alert_notification(
                        db,
                        monitor,
                        active_event,
                        "recovery"
                    )

            continue

        # --------------------------------
        # DUPLICATE PREVENTION
        # --------------------------------

        if active_event:
            continue

        # --------------------------------
        # COOLDOWN
        # --------------------------------

        if rule.last_triggered_at:

            cooldown_end = (
                rule.last_triggered_at
                + timedelta(
                    minutes=rule.cooldown_minutes
                )
            )

            if now < cooldown_end:
                continue

        # --------------------------------
        # CLASSIFICATION
        # --------------------------------

        if failure_triggered:

            event_type = "consecutive_failures"

            severity = "critical"

            message = (
                f"{rule.failure_threshold} consecutive "
                f"failures detected for monitor "
                f"'{monitor.name}'."
            )

            triggered_value = float(
                rule.failure_threshold
            )

        else:

            event_type = "slow_response"

            severity = "warning"

            message = (
                f"Monitor '{monitor.name}' response time "
                f"exceeded "
                f"{rule.response_time_threshold_ms} ms."
            )

            triggered_value = result.response_time_ms

        # --------------------------------
        # CREATE EVENT
        # --------------------------------

        event = AlertEvent(
            rule_id=rule.id,
            monitor_id=monitor.id,
            event_type=event_type,
            severity=severity,
            status="active",
            message=message,
            triggered_value=triggered_value,
            triggered_at=now
        )

        db.add(event)

        db.flush()

        record_audit(
            db,
            actor=None,
            action="alert.triggered",
            resource_type="alert_event",
            resource_id=event.id,
            details={"monitor_id": monitor.id, "rule_id": rule.id, "event_type": event_type},
        )

        # --------------------------------
        # QUEUE EMAIL
        # --------------------------------

        create_alert_notification(
            db,
            monitor,
            event,
            "alert"
        )

        rule.last_triggered_at = now

    db.flush()


def acknowledge_alert(
    db: Session,
    event: AlertEvent
):

    if event.status == "resolved":
        return event

    if event.status == "active":

        event.status = "acknowledged"

        event.acknowledged_at = utc_now_naive()

    db.commit()

    db.refresh(event)

    return event


def resolve_alert(
    db: Session,
    event: AlertEvent
):

    if event.status != "resolved":

        event.status = "resolved"

        event.resolved_at = utc_now_naive()

    db.commit()

    db.refresh(event)

    return event