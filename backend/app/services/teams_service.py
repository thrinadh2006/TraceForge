from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.team1 import TeamMembership
from app.models.user1 import User


def require_team_membership(db: Session, user: User, team_id: str) -> TeamMembership | None:
    if user.role == "super_admin":
        return None
    membership = (
        db.query(TeamMembership)
        .filter(
            TeamMembership.team_id == team_id,
            TeamMembership.user_id == user.id,
        )
        .first()
    )
    if not membership:
        raise HTTPException(status_code=404, detail="Team not found.")
    return membership
