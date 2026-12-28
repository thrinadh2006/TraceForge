from math import ceil
from datetime import timedelta

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
)

from sqlalchemy.orm import Session
from sqlalchemy import case, func

from app.database import get_db

from app.dependencies.auth import get_current_user

from app.models.user1 import User
from app.models.monitor1 import Monitor
from app.models.incident1 import Incident
from app.core.time_utils import utc_now_naive
from app.services.access_service import accessible_monitor_ids
from app.services.audit_service import record_audit

from app.schemas.incident import (
    IncidentResponse,
    IncidentPageResponse,
    IncidentStatsResponse,
    ReliabilityMetricsResponse
)


router = APIRouter()


# --------------------------------------------------
# COMMON USER-SCOPED INCIDENT QUERY
# --------------------------------------------------

def get_user_incident_query(
    db: Session,
    current_user: User
):

    return (
        db.query(Incident)
        .join(
            Monitor,
            Incident.monitor_id == Monitor.id
        )
        .filter(
            Monitor.id.in_(accessible_monitor_ids(db, current_user.id))
        )
    )


# --------------------------------------------------
# 1. INCIDENT STATISTICS
# --------------------------------------------------

@router.get(
    "/stats",
    response_model=IncidentStatsResponse
)
def get_incident_statistics(

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    query = get_user_incident_query(
        db,
        current_user
    )

    total_incidents = query.count()

    open_incidents = query.filter(
        Incident.status.in_(["open", "acknowledged"])
    ).count()

    resolved_incidents = query.filter(
        Incident.status == "resolved"
    ).count()

    total_failures = (
        query.with_entities(
            func.coalesce(
                func.sum(Incident.failure_count),
                0
            )
        ).scalar()
    )

    severity_rows = (
        query.with_entities(
            Incident.severity,
            func.count(Incident.id)
        )
        .group_by(Incident.severity)
        .all()
    )

    severity_breakdown = {
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0
    }

    for severity, count in severity_rows:

        if severity in severity_breakdown:

            severity_breakdown[severity] = count

    error_rows = (
        query.with_entities(
            Incident.error_type,
            func.count(Incident.id)
        )
        .group_by(Incident.error_type)
        .all()
    )

    error_type_breakdown = {}

    for error_type, count in error_rows:

        error_type_breakdown[error_type] = count

    return {

        "total_incidents": total_incidents,

        "open_incidents": open_incidents,

        "resolved_incidents": resolved_incidents,

        "total_failures": int(total_failures),

        "critical_incidents": severity_breakdown["critical"],

        "high_incidents": severity_breakdown["high"],

        "medium_incidents": severity_breakdown["medium"],

        "low_incidents": severity_breakdown["low"],

        "severity_breakdown": severity_breakdown,

        "error_type_breakdown": error_type_breakdown

    }


# --------------------------------------------------
# 2. PAGINATED INCIDENT RETRIEVAL
# --------------------------------------------------

@router.get(
    "/paginated",
    response_model=IncidentPageResponse
)
def get_paginated_incidents(

    page: int = Query(default=1, ge=1),

    page_size: int = Query(default=10, ge=1, le=100),

    incident_status: str | None = Query(
        default=None,
        alias="status",
        pattern="^(open|acknowledged|resolved)$"
    ),

    severity: str | None = Query(
        default=None,
        pattern="^(low|medium|high|critical)$"
    ),

    error_type: str | None = None,

    monitor_id: str | None = None,

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    query = get_user_incident_query(
        db,
        current_user
    )

    if incident_status:

        query = query.filter(
            Incident.status == incident_status
        )

    if severity:

        query = query.filter(
            Incident.severity == severity
        )

    if error_type:

        query = query.filter(
            Incident.error_type == error_type
        )

    if monitor_id:

        query = query.filter(
            Incident.monitor_id == monitor_id
        )

    total = query.count()

    total_pages = ceil(total / page_size) if total else 0

    offset = (page - 1) * page_size

    incidents = (
        query
        .order_by(Incident.started_at.desc())
        .offset(offset)
        .limit(page_size)
        .all()
    )

    return {

        "incidents": incidents,

        "total": total,

        "page": page,

        "page_size": page_size,

        "total_pages": total_pages

    }


# --------------------------------------------------
# 3. RELIABILITY METRICS
# --------------------------------------------------

@router.get(
    "/reliability",
    response_model=ReliabilityMetricsResponse
)
def get_reliability_metrics(

    period_days: int = Query(
        default=30,
        ge=1,
        le=365
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    # SELECT INCIDENTS FROM REQUESTED PERIOD

    start_date = (
        utc_now_naive()
        - timedelta(days=period_days)
    )

    query = get_user_incident_query(
        db,
        current_user
    ).filter(
        Incident.started_at >= start_date
    )

    incidents = query.all()

    total_incidents = len(incidents)

    resolved = [
        incident
        for incident in incidents
        if incident.status == "resolved"
        and incident.resolved_at is not None
    ]

    resolved_count = len(resolved)

    # Current unresolved incidents are independent of the selected trend period.
    open_count = get_user_incident_query(
        db,
        current_user
    ).filter(
        Incident.status.in_(["open", "acknowledged"])
    ).count()

    # RESOLUTION RATE

    resolution_rate = 0.0

    if total_incidents:

        resolution_rate = (
            resolved_count / total_incidents
        ) * 100

    # AVERAGE FAILURES PER INCIDENT

    total_failures = sum(
        incident.failure_count
        for incident in incidents
    )

    average_failures = 0.0

    if total_incidents:

        average_failures = (
            total_failures / total_incidents
        )

    # MTTR - MEAN TIME TO RECOVERY

    resolution_times = []

    for incident in resolved:

        duration = (
            incident.resolved_at - incident.started_at
        ).total_seconds() / 60

        resolution_times.append(duration)

    mttr = None

    if resolution_times:

        mttr = round(
            sum(resolution_times) / len(resolution_times),
            2
        )

    # RECURRING INCIDENTS BY MONITOR

    monitor_counts = {}

    monitor_names = {}

    for incident in incidents:

        monitor_id = incident.monitor_id

        monitor_counts[monitor_id] = (
            monitor_counts.get(monitor_id, 0) + 1
        )

    monitor_records = (
        db.query(Monitor)
        .filter(
            Monitor.id.in_(accessible_monitor_ids(db, current_user.id))
        )
        .all()
    )

    for monitor in monitor_records:

        monitor_names[monitor.id] = monitor.name

    recurring = [
        {
            "monitor_id": monitor_id,
            "monitor_name": monitor_names.get(
                monitor_id,
                "Unknown monitor"
            ),
            "incident_count": count
        }
        for monitor_id, count in monitor_counts.items()
        if count > 1
    ]

    recurring.sort(
        key=lambda item: item["incident_count"],
        reverse=True
    )

    most_affected = recurring[:5]

    daily_rows = (
        query.with_entities(
            func.date(Incident.started_at).label("day"),
            func.count(Incident.id).label("total_incidents"),
            func.sum(
                case(
                    (Incident.status == "resolved", 1),
                    else_=0,
                )
            ).label("resolved_incidents"),
        )
        .group_by(func.date(Incident.started_at))
        .order_by(func.date(Incident.started_at))
        .all()
    )

    return {

        "period_days": period_days,

        "total_incidents": total_incidents,

        "resolved_incidents": resolved_count,

        "open_incidents": open_count,

        "resolution_rate": round(
            resolution_rate,
            2
        ),

        "average_failures_per_incident": round(
            average_failures,
            2
        ),

        "mttr_minutes": mttr,

        "average_resolution_minutes": mttr,

        "recurring_monitors": len(recurring),

        "most_affected_monitors": most_affected,
        "daily_trends": [
            {
                "date": day.isoformat() if hasattr(day, "isoformat") else str(day),
                "total_incidents": int(total or 0),
                "resolved_incidents": int(resolved_total or 0),
            }
            for day, total, resolved_total in daily_rows
        ]

    }


# --------------------------------------------------
# 4. GET ALL INCIDENTS
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[IncidentResponse]
)
def get_all_incidents(

    monitor_id: str | None = None,

    incident_status: str | None = Query(
        default=None,
        alias="status",
        pattern="^(open|resolved)$"
    ),

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    query = get_user_incident_query(
        db,
        current_user
    )

    if monitor_id:

        query = query.filter(
            Incident.monitor_id == monitor_id
        )

    if incident_status:

        query = query.filter(
            Incident.status == incident_status
        )

    return (
        query
        .order_by(Incident.started_at.desc())
        .all()
    )


# --------------------------------------------------
# 5. GET ONE INCIDENT
# --------------------------------------------------

@router.get(
    "/{incident_id}",
    response_model=IncidentResponse
)
def get_incident(

    incident_id: str,

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    incident = (
        get_user_incident_query(
            db,
            current_user
        )
        .filter(
            Incident.id == incident_id
        )
        .first()
    )

    if incident is None:

        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return incident


# --------------------------------------------------
# 6. ACKNOWLEDGE INCIDENT
# --------------------------------------------------

@router.post(
    "/{incident_id}/acknowledge",
    response_model=IncidentResponse
)
def acknowledge_incident(

    incident_id: str,

    request: Request,

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    incident = (
        get_user_incident_query(
            db,
            current_user
        )
        .filter(
            Incident.id == incident_id
        )
        .first()
    )

    if incident is None:

        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    if incident.status == "resolved":

        raise HTTPException(
            status_code=409,
            detail="Resolved incidents cannot be acknowledged"
        )

    incident.status = "acknowledged"
    incident.updated_at = utc_now_naive()

    db.commit()
    db.refresh(incident)

    record_audit(db, actor=current_user, action="incident.acknowledged", resource_type="incident", resource_id=incident.id, request_id=getattr(request.state, "request_id", None))
    db.commit()

    return incident


# --------------------------------------------------
# 7. RESOLVE INCIDENT
# --------------------------------------------------

@router.post(
    "/{incident_id}/resolve",
    response_model=IncidentResponse
)
def resolve_incident(

    incident_id: str,

    request: Request,

    db: Session = Depends(get_db),

    current_user: User = Depends(get_current_user)

):

    incident = (
        get_user_incident_query(
            db,
            current_user
        )
        .filter(
            Incident.id == incident_id
        )
        .first()
    )

    if incident is None:

        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    incident.status = "resolved"
    incident.resolved_at = utc_now_naive()
    incident.updated_at = utc_now_naive()

    db.commit()
    db.refresh(incident)

    record_audit(db, actor=current_user, action="incident.resolved", resource_type="incident", resource_id=incident.id, request_id=getattr(request.state, "request_id", None))
    db.commit()

    return incident