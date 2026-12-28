from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AdminUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class UserStatusUpdate(BaseModel):
    is_active: bool


class UserRoleUpdate(BaseModel):
    role: str = Field(pattern="^(user|admin|super_admin)$")


class AdminPlatformStats(BaseModel):
    users: int
    active_users: int
    monitors: int
    enabled_monitors: int
    incidents: int
    open_incidents: int
    alert_events: int
    pending_notifications: int


class AuditLogResponse(BaseModel):
    id: str
    actor_user_id: str | None
    actor_email: str | None
    action: str
    resource_type: str
    resource_id: str | None
    metadata_json: str | None
    request_id: str | None
    created_at: datetime
