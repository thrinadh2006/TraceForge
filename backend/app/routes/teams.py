from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.time_utils import utc_now_naive
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.monitor1 import Monitor
from app.models.team1 import Team, TeamMembership
from app.models.user1 import User
from app.schemas.team import TeamCreate, TeamMemberAdd, TeamMemberResponse, TeamMemberRoleUpdate, TeamResponse, TeamUpdate
from app.services.audit_service import record_audit


router = APIRouter()


def _get_membership(db: Session, team_id: str, user_id: str):
    return (
        db.query(TeamMembership)
        .filter(
            TeamMembership.team_id == team_id,
            TeamMembership.user_id == user_id,
        )
        .first()
    )


def _get_team_for_user(db: Session, team_id: str, user: User) -> Team:
    team = db.query(Team).filter(Team.id == team_id, Team.is_active.is_(True)).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found.")
    if user.role != "super_admin" and not _get_membership(db, team_id, user.id):
        raise HTTPException(status_code=404, detail="Team not found.")
    return team


def _require_team_admin(db: Session, team_id: str, user: User) -> Team:
    team = _get_team_for_user(db, team_id, user)
    if user.role == "super_admin":
        return team
    membership = _get_membership(db, team_id, user.id)
    if not membership or membership.role not in ("owner", "admin"):
        raise HTTPException(status_code=403, detail="Team administrator access is required.")
    return team


def _team_payload(db: Session, team: Team, user: User) -> dict:
    membership = _get_membership(db, team.id, user.id)
    return {
        "id": team.id,
        "name": team.name,
        "created_by_user_id": team.created_by_user_id,
        "is_active": team.is_active,
        "created_at": team.created_at,
        "updated_at": team.updated_at,
        "role": membership.role if membership else ("super_admin" if user.role == "super_admin" else None),
        "member_count": db.query(TeamMembership).filter(TeamMembership.team_id == team.id).count(),
    }


@router.get("/", response_model=list[TeamResponse])
def list_teams(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role == "super_admin":
        teams = db.query(Team).filter(Team.is_active.is_(True)).order_by(Team.created_at.desc()).all()
    else:
        teams = (
            db.query(Team)
            .join(TeamMembership, TeamMembership.team_id == Team.id)
            .filter(TeamMembership.user_id == current_user.id, Team.is_active.is_(True))
            .order_by(Team.created_at.desc())
            .all()
        )
    return [_team_payload(db, team, current_user) for team in teams]


@router.post("/", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
def create_team(data: TeamCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = Team(
        id=str(uuid4()),
        name=data.name.strip(),
        created_by_user_id=current_user.id,
        is_active=True,
        created_at=utc_now_naive(),
        updated_at=utc_now_naive(),
    )
    db.add(team)
    db.flush()
    db.add(TeamMembership(team_id=team.id, user_id=current_user.id, role="owner"))
    record_audit(db, actor=current_user, action="team.created", resource_type="team", resource_id=team.id)
    db.commit()
    db.refresh(team)
    return _team_payload(db, team, current_user)


@router.get("/{team_id}", response_model=TeamResponse)
def get_team(team_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = _get_team_for_user(db, team_id, current_user)
    return _team_payload(db, team, current_user)


@router.patch("/{team_id}", response_model=TeamResponse)
def update_team(team_id: str, data: TeamUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = _require_team_admin(db, team_id, current_user)
    team.name = data.name.strip()
    team.updated_at = utc_now_naive()
    record_audit(db, actor=current_user, action="team.updated", resource_type="team", resource_id=team.id)
    db.commit()
    db.refresh(team)
    return _team_payload(db, team, current_user)


@router.get("/{team_id}/members", response_model=list[TeamMemberResponse])
def list_team_members(team_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _get_team_for_user(db, team_id, current_user)
    rows = (
        db.query(TeamMembership, User)
        .join(User, TeamMembership.user_id == User.id)
        .filter(TeamMembership.team_id == team_id)
        .order_by(TeamMembership.created_at.asc())
        .all()
    )
    return [
        {
            "user_id": member.id,
            "email": member.email,
            "name": member.name,
            "role": membership.role,
            "joined_at": membership.created_at,
        }
        for membership, member in rows
    ]


@router.post("/{team_id}/members", response_model=TeamMemberResponse, status_code=status.HTTP_201_CREATED)
def add_team_member(team_id: str, data: TeamMemberAdd, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = _require_team_admin(db, team_id, current_user)
    member = db.query(User).filter(func.lower(User.email) == str(data.email).lower(), User.is_active.is_(True)).first()
    if not member:
        raise HTTPException(status_code=404, detail="Active user not found.")
    if _get_membership(db, team_id, member.id):
        raise HTTPException(status_code=409, detail="User is already a team member.")
    membership = TeamMembership(team_id=team.id, user_id=member.id, role=data.role)
    db.add(membership)
    record_audit(db, actor=current_user, action="team.member_added", resource_type="team", resource_id=team.id, details={"member_user_id": member.id, "role": data.role})
    db.commit()
    db.refresh(membership)
    return {
        "user_id": member.id,
        "email": member.email,
        "name": member.name,
        "role": membership.role,
        "joined_at": membership.created_at,
    }


@router.delete("/{team_id}/members/{member_user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_team_member(team_id: str, member_user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = _require_team_admin(db, team_id, current_user)
    if member_user_id == team.created_by_user_id:
        raise HTTPException(status_code=409, detail="The team owner cannot be removed.")
    membership = _get_membership(db, team_id, member_user_id)
    if not membership:
        raise HTTPException(status_code=404, detail="Team member not found.")
    db.delete(membership)
    record_audit(db, actor=current_user, action="team.member_removed", resource_type="team", resource_id=team.id, details={"member_user_id": member_user_id})
    db.commit()


@router.patch("/{team_id}/members/{member_user_id}", response_model=TeamMemberResponse)
def update_team_member_role(
    team_id: str,
    member_user_id: str,
    data: TeamMemberRoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    team = _require_team_admin(db, team_id, current_user)
    membership = _get_membership(db, team_id, member_user_id)
    if not membership:
        raise HTTPException(status_code=404, detail="Team member not found.")
    if member_user_id == team.created_by_user_id:
        raise HTTPException(status_code=409, detail="The team owner's role cannot be changed.")
    previous_role = membership.role
    membership.role = data.role
    record_audit(
        db,
        actor=current_user,
        action="team.member_role_changed",
        resource_type="team",
        resource_id=team.id,
        details={"member_user_id": member_user_id, "from_role": previous_role, "to_role": data.role},
    )
    member = db.query(User).filter(User.id == member_user_id).first()
    db.commit()
    db.refresh(membership)
    return {
        "user_id": member.id,
        "email": member.email,
        "name": member.name,
        "role": membership.role,
        "joined_at": membership.created_at,
    }


@router.delete("/{team_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_team(team_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    team = _require_team_admin(db, team_id, current_user)
    if current_user.role != "super_admin" and team.created_by_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the team owner can delete this team.")
    if db.query(Monitor).filter(Monitor.team_id == team.id).first():
        raise HTTPException(status_code=409, detail="Unassign team monitors before deleting the team.")
    team.is_active = False
    team.updated_at = utc_now_naive()
    db.query(TeamMembership).filter(TeamMembership.team_id == team.id).delete(synchronize_session=False)
    record_audit(db, actor=current_user, action="team.deactivated", resource_type="team", resource_id=team.id)
    db.commit()
