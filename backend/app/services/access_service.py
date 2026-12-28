from sqlalchemy import or_
from sqlalchemy.orm import Query, Session

from app.models.monitor1 import Monitor
from app.models.team1 import TeamMembership
from app.models.user1 import User


def accessible_monitor_query(db: Session, user_id: str) -> Query:
    """Return monitors owned by a user or explicitly shared with their teams."""
    member_team_ids = db.query(TeamMembership.team_id).filter(
        TeamMembership.user_id == user_id
    )
    return db.query(Monitor).filter(
        or_(
            Monitor.user_id == user_id,
            Monitor.team_id.in_(member_team_ids),
        )
    )


def accessible_monitor_ids(db: Session, user_id: str):
    return accessible_monitor_query(db, user_id).with_entities(Monitor.id)


def user_team_role(db: Session, user_id: str, team_id: str) -> str | None:
    membership = (
        db.query(TeamMembership)
        .filter(
            TeamMembership.user_id == user_id,
            TeamMembership.team_id == team_id,
        )
        .first()
    )
    return membership.role if membership else None


def can_manage_monitor(db: Session, user: User, monitor: Monitor) -> bool:
    if user.role == "super_admin" or monitor.user_id == user.id:
        return True
    if not monitor.team_id:
        return False
    return user_team_role(db, user.id, monitor.team_id) in ("owner", "admin")
