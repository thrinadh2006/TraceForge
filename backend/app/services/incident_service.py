from uuid import uuid4

from sqlalchemy.orm import Session
from sqlalchemy.sql import func

from app.models.monitor1 import Monitor
from app.models.monitoring_result1 import MonitoringResult
from app.models.incident1 import Incident


# ========================================
# CLASSIFY FAILURE
# ========================================

def classify_failure(
    result: MonitoringResult,
    failure_count: int
):

    status_code = result.status_code

    error_message = (
        result.error_message or ""
    ).lower()

    # DEFAULT CLASSIFICATION
    error_type = "unknown"
    severity = "medium"

    # HTTP SERVER ERROR
    if status_code is not None and status_code >= 500:

        error_type = "server_error"
        severity = "critical"

    # HTTP CLIENT ERROR
    elif (
        status_code is not None
        and 400 <= status_code < 500
    ):

        error_type = "client_error"
        severity = "medium"

    # TIMEOUT
    elif (
        "timeout" in error_message
        or "timed out" in error_message
    ):

        error_type = "timeout"
        severity = "high"

    # CONNECTION ERROR
    elif any(
        keyword in error_message
        for keyword in [
            "connection refused",
            "connection error",
            "connecterror",
            "network is unreachable"
        ]
    ):

        error_type = "connection_error"
        severity = "high"

    # OTHER REQUEST ERRORS
    elif error_message:

        error_type = "request_error"
        severity = "medium"

    # AUTOMATIC SEVERITY ESCALATION
    if failure_count >= 5:

        severity = "critical"

    elif failure_count >= 3 and severity != "critical":

        severity = "high"

    return {
        "error_type": error_type,
        "severity": severity
    }


# ========================================
# PROCESS INCIDENT
# ========================================

def process_incident(
    db: Session,
    monitor: Monitor,
    result: MonitoringResult
):

    incident = (
        db.query(Incident)
        .filter(
            Incident.monitor_id == monitor.id,
            Incident.status.in_(["open", "acknowledged"])
        )
        .order_by(
            Incident.started_at.desc()
        )
        .first()
    )

    event_type = None

    # ====================================
    # API FAILURE
    # ====================================

    if not result.is_success:

        if incident:

            # UPDATE EXISTING INCIDENT

            incident.failure_count += 1

            incident.last_failure_at = func.now()

            incident.description = result.error_message

            classification = classify_failure(
                result,
                incident.failure_count
            )

            incident.error_type = classification["error_type"]

            incident.severity = classification["severity"]

            incident.status_code = result.status_code

            incident.response_time_ms = result.response_time_ms

        else:

            # CREATE NEW INCIDENT

            classification = classify_failure(
                result,
                1
            )

            incident = Incident(
                id=str(uuid4()),

                monitor_id=monitor.id,

                title=f"{monitor.name} is Down",

                description=result.error_message,

                status="open",

                failure_count=1,

                severity=classification["severity"],

                error_type=classification["error_type"],

                status_code=result.status_code,

                response_time_ms=result.response_time_ms
            )

            db.add(incident)

            event_type = "incident_created"

    # ====================================
    # API RECOVERY
    # ====================================

    else:

        if incident:

            incident.status = "resolved"

            incident.resolved_at = func.now()

            event_type = "incident_resolved"

    return incident, event_type