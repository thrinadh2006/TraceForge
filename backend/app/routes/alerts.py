
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request,
    status
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies.auth import get_current_user

from app.models.user1 import User
from app.models.monitor1 import Monitor
from app.models.alert_rule1 import AlertRule
from app.models.alert_event1 import AlertEvent

from app.schemas.alert import (
    AlertRuleCreate,
    AlertRuleUpdate,
    AlertRuleResponse,
    AlertEventResponse
)

from app.services.alert_service import (
    acknowledge_alert,
    resolve_alert
)
from app.services.access_service import accessible_monitor_ids
from app.services.access_service import can_manage_monitor
from app.services.audit_service import record_audit

router = APIRouter()

def get_user_rule_query(db: Session, user: User):

    return (
        db.query(AlertRule)
        .join(
            Monitor,
            AlertRule.monitor_id == Monitor.id
        )
        .filter(
            Monitor.id.in_(accessible_monitor_ids(db, user.id))
        )
    )

def get_user_event_query(db: Session, user: User):

    return (
        db.query(AlertEvent)
        .join(
            Monitor,
            AlertEvent.monitor_id == Monitor.id
        )
        .filter(
            Monitor.id.in_(accessible_monitor_ids(db, user.id))
        )
    )

# CREATE ALERT RULE
@router.post(
    "/rules",
    response_model=AlertRuleResponse,
    status_code=status.HTTP_201_CREATED
)
def create_alert_rule(
    data: AlertRuleCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    monitor = (
        db.query(Monitor)
        .filter(
            Monitor.id == data.monitor_id,
            Monitor.id.in_(accessible_monitor_ids(db, current_user.id))
        )
        .first()
    )

    if not monitor:
        raise HTTPException(
            status_code=404,
            detail="Monitor not found."
        )

    if not can_manage_monitor(db, current_user, monitor):
        raise HTTPException(status_code=403, detail="Monitor alert-rule management access is required.")

    rule = AlertRule(**data.model_dump())

    db.add(rule)
    db.commit()
    db.refresh(rule)
    record_audit(db, actor=current_user, action="alert_rule.created", resource_type="alert_rule", resource_id=rule.id, request_id=getattr(request.state, "request_id", None))
    db.commit()

    return rule

# GET ALL ALERT RULES
@router.get(
    "/rules",
    response_model=list[AlertRuleResponse]
)
def get_alert_rules(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return (
        get_user_rule_query(db, current_user)
        .order_by(AlertRule.created_at.desc())
        .all()
    )

# GET SINGLE ALERT RULE
@router.get(
    "/rules/{rule_id}",
    response_model=AlertRuleResponse
)
def get_alert_rule(
    rule_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    rule = (
        get_user_rule_query(db, current_user)
        .filter(AlertRule.id == rule_id)
        .first()
    )

    if not rule:
        raise HTTPException(
            status_code=404,
            detail="Alert rule not found."
        )

    return rule

# UPDATE ALERT RULE
@router.patch(
    "/rules/{rule_id}",
    response_model=AlertRuleResponse
)
def update_alert_rule(
    rule_id: str,
    data: AlertRuleUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    rule = (
        get_user_rule_query(db, current_user)
        .filter(AlertRule.id == rule_id)
        .first()
    )

    if not rule:
        raise HTTPException(
            status_code=404,
            detail="Alert rule not found."
        )

    rule_monitor = db.query(Monitor).filter(Monitor.id == rule.monitor_id).first()
    if not rule_monitor or not can_manage_monitor(db, current_user, rule_monitor):
        raise HTTPException(status_code=403, detail="Monitor alert-rule management access is required.")

    updates = data.model_dump(exclude_unset=True)

    for field, value in updates.items():
        setattr(rule, field, value)

    db.commit()
    db.refresh(rule)
    record_audit(db, actor=current_user, action="alert_rule.updated", resource_type="alert_rule", resource_id=rule.id, details={"fields": sorted(updates)}, request_id=getattr(request.state, "request_id", None))
    db.commit()

    return rule

# DELETE ALERT RULE
@router.delete(
    "/rules/{rule_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_alert_rule(
    rule_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    rule = (
        get_user_rule_query(db, current_user)
        .filter(AlertRule.id == rule_id)
        .first()
    )

    if not rule:
        raise HTTPException(
            status_code=404,
            detail="Alert rule not found."
        )

    rule_monitor = db.query(Monitor).filter(Monitor.id == rule.monitor_id).first()
    if not rule_monitor or not can_manage_monitor(db, current_user, rule_monitor):
        raise HTTPException(status_code=403, detail="Monitor alert-rule management access is required.")

    rule_id_for_audit = rule.id
    db.delete(rule)
    record_audit(db, actor=current_user, action="alert_rule.deleted", resource_type="alert_rule", resource_id=rule_id_for_audit, request_id=getattr(request.state, "request_id", None))
    db.commit()

# GET ALERT HISTORY
@router.get(
    "/events",
    response_model=list[AlertEventResponse]
)
def get_alert_events(
    event_status: str | None = Query(
        default=None,
        alias="status"
    ),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    query = get_user_event_query(db, current_user)

    if event_status:

        allowed_statuses = [
            "active",
            "acknowledged",
            "resolved"
        ]

        if event_status not in allowed_statuses:
            raise HTTPException(
                status_code=400,
                detail="Invalid alert status."
            )

        query = query.filter(
            AlertEvent.status == event_status
        )

    return (
        query
        .order_by(AlertEvent.triggered_at.desc())
        .limit(limit)
        .all()
    )

# ACKNOWLEDGE ALERT
@router.post(
    "/events/{event_id}/acknowledge",
    response_model=AlertEventResponse
)
def acknowledge_alert_event(
    event_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    event = (
        get_user_event_query(db, current_user)
        .filter(AlertEvent.id == event_id)
        .first()
    )

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Alert event not found."
        )

    updated = acknowledge_alert(db, event)
    record_audit(db, actor=current_user, action="alert.acknowledged", resource_type="alert_event", resource_id=event.id, request_id=getattr(request.state, "request_id", None))
    db.commit()
    return updated

# RESOLVE ALERT
@router.post(
    "/events/{event_id}/resolve",
    response_model=AlertEventResponse
)
def resolve_alert_event(
    event_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    event = (
        get_user_event_query(db, current_user)
        .filter(AlertEvent.id == event_id)
        .first()
    )

    if not event:
        raise HTTPException(
            status_code=404,
            detail="Alert event not found."
        )

    updated = resolve_alert(db, event)
    record_audit(db, actor=current_user, action="alert.resolved", resource_type="alert_event", resource_id=event.id, request_id=getattr(request.state, "request_id", None))
    db.commit()
    return updated