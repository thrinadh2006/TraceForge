from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.models.user1 import User
from app.models.team1 import Team
from app.services.teams_service import require_team_membership
from app.services.access_service import can_manage_monitor
from app.services.audit_service import record_audit

from app.dependencies.auth import get_current_user

from app.schemas.monitor import (
    MonitorCreate,
    MonitorUpdate,
    MonitorResponse
)

from app.schemas.monitoring_result import MonitoringResultResponse
from app.schemas.analytics import MonitorAnalyticsResponse

from app.services import (
    monitor_service,
    monitoring_engine,
    scheduler_service,
    analytics_service
)


router = APIRouter()


# GET OWNED MONITOR
def get_owned_monitor(
    db: Session,
    monitor_id: str,
    user_id: str
):

    monitor = monitor_service.get_user_monitor(
        db,
        monitor_id,
        user_id
    )

    if monitor is None:
        raise HTTPException(
            status_code=404,
            detail="Monitor not found"
        )

    return monitor


# CREATE MONITOR
@router.post(
    "/",
    response_model=MonitorResponse,
    status_code=status.HTTP_201_CREATED
)
def create_monitor(
    data: MonitorCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if data.team_id:
        team = db.query(Team).filter(Team.id == data.team_id, Team.is_active.is_(True)).first()
        if not team:
            raise HTTPException(status_code=404, detail="Team not found.")
        require_team_membership(db, current_user, team.id)

    monitor = monitor_service.create_monitor(
        db,
        data,
        current_user.id
    )

    record_audit(db, actor=current_user, action="monitor.created", resource_type="monitor", resource_id=monitor.id, request_id=getattr(request.state, "request_id", None))
    db.commit()

    scheduler_service.schedule_monitor(
        monitor.id,
        monitor.interval_seconds
    )

    return monitor


# GET ALL MONITORS
@router.get(
    "/",
    response_model=list[MonitorResponse]
)
def get_monitors(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return monitor_service.get_all_monitors(
        db,
        current_user.id
    )


# GET SINGLE MONITOR
@router.get(
    "/{monitor_id}",
    response_model=MonitorResponse
)
def get_monitor(
    monitor_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return get_owned_monitor(
        db,
        monitor_id,
        current_user.id
    )


# UPDATE MONITOR
@router.patch(
    "/{monitor_id}",
    response_model=MonitorResponse
)
def update_monitor(
    monitor_id: str,
    data: MonitorUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    monitor = get_owned_monitor(
        db,
        monitor_id,
        current_user.id
    )

    if not can_manage_monitor(db, current_user, monitor):
        raise HTTPException(status_code=403, detail="Monitor management access is required.")

    if "team_id" in data.model_fields_set and data.team_id:
        team = db.query(Team).filter(Team.id == data.team_id, Team.is_active.is_(True)).first()
        if not team:
            raise HTTPException(status_code=404, detail="Team not found.")
        require_team_membership(db, current_user, team.id)

    # IMPORTANT: Pass the Monitor object, not monitor.id.
    updated_monitor = monitor_service.update_monitor(
        db,
        monitor,
        data
    )

    record_audit(db, actor=current_user, action="monitor.updated", resource_type="monitor", resource_id=updated_monitor.id, details={"fields": sorted(data.model_fields_set)}, request_id=getattr(request.state, "request_id", None))
    db.commit()

    scheduler_service.schedule_monitor(
        updated_monitor.id,
        updated_monitor.interval_seconds
    )

    return updated_monitor


# DELETE MONITOR
@router.delete(
    "/{monitor_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_monitor(
    monitor_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    monitor = get_owned_monitor(
        db,
        monitor_id,
        current_user.id
    )

    if not can_manage_monitor(db, current_user, monitor):
        raise HTTPException(status_code=403, detail="Monitor management access is required.")

    scheduler_service.remove_monitor_schedule(
        monitor.id
    )

    record_audit(db, actor=current_user, action="monitor.deleted", resource_type="monitor", resource_id=monitor.id, request_id=getattr(request.state, "request_id", None))

    # IMPORTANT: Pass the Monitor object, not monitor.id.
    monitor_service.delete_monitor(
        db,
        monitor
    )

    db.commit()

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )


# GET MONITOR HISTORY
@router.get(
    "/{monitor_id}/history",
    response_model=list[MonitoringResultResponse]
)
def get_monitor_history(
    monitor_id: str,
    limit: int = Query(
        default=20,
        ge=1,
        le=100
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    get_owned_monitor(
        db,
        monitor_id,
        current_user.id
    )

    return monitoring_engine.get_monitor_history(
        db,
        monitor_id,
        limit
    )


# MANUAL MONITOR CHECK
@router.post(
    "/{monitor_id}/check",
    response_model=MonitoringResultResponse
)
def check_monitor(
    monitor_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    get_owned_monitor(
        db,
        monitor_id,
        current_user.id
    )

    result = monitoring_engine.run_monitor_check(
        db,
        monitor_id
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Monitor not found"
        )

    record_audit(db, actor=current_user, action="monitor.checked", resource_type="monitor", resource_id=monitor_id, details={"status_code": result.status_code, "is_success": result.is_success}, request_id=getattr(request.state, "request_id", None))
    db.commit()

    return result


# GET MONITOR ANALYTICS
@router.get(
    "/{monitor_id}/analytics",
    response_model=MonitorAnalyticsResponse
)
def get_monitor_analytics(
    monitor_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    get_owned_monitor(
        db,
        monitor_id,
        current_user.id
    )

    return analytics_service.get_monitor_analytics(
        db,
        monitor_id
    )
