from sqlalchemy.orm import Session

from app.models.monitoring_result1 import MonitoringResult


def get_monitor_history(db: Session, monitor_id: str, limit: int):

    return (
        db.query(MonitoringResult)
        .filter(MonitoringResult.monitor_id == monitor_id)
        .order_by(MonitoringResult.checked_at.desc())
        .limit(limit)
        .all()
    )