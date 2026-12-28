import uuid

from sqlalchemy.orm import Session

from app.models.monitor1 import Monitor
from app.services.access_service import accessible_monitor_query
from app.schemas.monitor import MonitorCreate, MonitorUpdate


# CREATE MONITOR
def create_monitor(
    db: Session,
    monitor_data: MonitorCreate,
    user_id: str
):

    monitor = Monitor(
        id=str(uuid.uuid4()),
        user_id=user_id,
        name=monitor_data.name,
        url=str(monitor_data.url),
        interval_seconds=monitor_data.interval_seconds,
        enabled=monitor_data.enabled,
        timeout_seconds=monitor_data.timeout_seconds,
        max_retries=monitor_data.max_retries,
        team_id=monitor_data.team_id,
        status="pending"
    )

    db.add(monitor)

    db.commit()

    db.refresh(monitor)

    return monitor


# GET ALL USER MONITORS
def get_all_monitors(
    db: Session,
    user_id: str
):

    return (
        accessible_monitor_query(db, user_id)
        .order_by(Monitor.created_at.desc())
        .all()
    )


# GET SINGLE USER MONITOR
def get_user_monitor(
    db: Session,
    monitor_id: str,
    user_id: str
):

    return (
        accessible_monitor_query(db, user_id)
        .filter(Monitor.id == monitor_id)
        .first()
    )


# UPDATE MONITOR
def update_monitor(
    db: Session,
    monitor: Monitor,
    monitor_data: MonitorUpdate
):

    update_data = monitor_data.model_dump(
        exclude_unset=True
    )

    for field, value in update_data.items():

        if field == "url" and value is not None:
            value = str(value)

        setattr(monitor, field, value)

    db.commit()

    db.refresh(monitor)

    return monitor


# DELETE MONITOR
def delete_monitor(
    db: Session,
    monitor: Monitor
):

    db.delete(monitor)

    db.commit()

    return True