from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class TeamCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class TeamUpdate(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class TeamMemberAdd(BaseModel):
    email: EmailStr
    role: str = Field(default="member", pattern="^(admin|member)$")


class TeamMemberRoleUpdate(BaseModel):
    role: str = Field(pattern="^(admin|member)$")


class TeamMemberResponse(BaseModel):
    user_id: str
    email: EmailStr
    name: str
    role: str
    joined_at: datetime


class TeamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    created_by_user_id: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    role: str | None = None
    member_count: int = 0
