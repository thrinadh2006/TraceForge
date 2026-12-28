from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import require_admin, require_super_admin
from app.models.alert_event1 import AlertEvent
from app.models.audit_log1 import AuditLog
from app.models.incident1 import Incident
from app.models.monitor1 import Monitor
from app.models.notification1 import NotificationDelivery
from app.models.user1 import User
from app.schemas.admin import AdminPlatformStats, AdminUserResponse, AuditLogResponse, UserRoleUpdate, UserStatusUpdate
from app.services.audit_service import record_audit


router = APIRouter()


@router.get("/stats", response_model=AdminPlatformStats)
def get_platform_stats(
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    return {
        "users": db.query(User).count(),
        "active_users": db.query(User).filter(User.is_active.is_(True)).count(),
        "monitors": db.query(Monitor).count(),
        "enabled_monitors": db.query(Monitor).filter(Monitor.enabled.is_(True)).count(),
        "incidents": db.query(Incident).count(),
        "open_incidents": db.query(Incident).filter(Incident.status.in_(["open", "acknowledged"])).count(),
        "alert_events": db.query(AlertEvent).count(),
        "pending_notifications": db.query(NotificationDelivery).filter(
            NotificationDelivery.status.in_(["pending", "processing"])
        ).count(),
    }


@router.get("/users", response_model=list[AdminUserResponse])
def list_users(
    search: str | None = Query(default=None, max_length=255),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    query = db.query(User)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.filter(or_(User.email.ilike(pattern), User.name.ilike(pattern)))
    return query.order_by(User.created_at.desc()).offset(offset).limit(limit).all()


@router.get("/users/{user_id}", response_model=AdminUserResponse)
def get_user_details(
    user_id: str,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    return target


@router.patch("/users/{user_id}/status", response_model=AdminUserResponse)
def set_user_status(
    user_id: str,
    data: UserStatusUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    target = db.query(User).filter(User.id == user_id).with_for_update().first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == current_admin.id and not data.is_active:
        raise HTTPException(status_code=409, detail="You cannot deactivate your own account.")
    if target.role == "super_admin" and not data.is_active:
        active_super_admins = db.query(User).filter(
            User.role == "super_admin",
            User.is_active.is_(True),
        ).count()
        if active_super_admins <= 1:
            raise HTTPException(status_code=409, detail="The last active super administrator cannot be deactivated.")
        if current_admin.role != "super_admin":
            raise HTTPException(status_code=403, detail="Only a super administrator can deactivate another super administrator.")

    target.is_active = data.is_active
    record_audit(
        db,
        actor=current_admin,
        action="user.activated" if data.is_active else "user.deactivated",
        resource_type="user",
        resource_id=target.id,
        details={"is_active": data.is_active},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    db.refresh(target)
    return target


@router.patch("/users/{user_id}/role", response_model=AdminUserResponse)
def set_user_role(
    user_id: str,
    data: UserRoleUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_super_admin),
):
    target = db.query(User).filter(User.id == user_id).with_for_update().first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == current_admin.id and data.role != "super_admin":
        raise HTTPException(status_code=409, detail="A super administrator cannot demote their own account.")
    if target.role == "super_admin" and data.role != "super_admin":
        count = db.query(User).filter(User.role == "super_admin", User.is_active.is_(True)).count()
        if count <= 1:
            raise HTTPException(status_code=409, detail="The last super administrator cannot be demoted.")
    previous_role = target.role
    target.role = data.role
    record_audit(
        db,
        actor=current_admin,
        action="user.role_changed",
        resource_type="user",
        resource_id=target.id,
        details={"from_role": previous_role, "to_role": data.role},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    db.refresh(target)
    return target


@router.get("/roles")
def list_roles(current_admin: User = Depends(require_admin)):
    return [
        {"name": "user", "description": "Own monitors and joined-team resources."},
        {"name": "admin", "description": "Platform user administration and operational visibility; cannot grant privileged roles."},
        {"name": "super_admin", "description": "System-wide platform administration and role assignment."},
    ]


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
