
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict

class AlertRuleCreate(BaseModel):

    monitor_id: str = Field(min_length=36, max_length=36)

    name: str = Field(
        min_length=2,
        max_length=150
    )

    enabled: bool = True

    failure_threshold: int = Field(
        default=3,
        ge=1,
        le=100
    )

    response_time_threshold_ms: float | None = Field(
        default=None,
        gt=0
    )

    cooldown_minutes: int = Field(
        default=15,
        ge=1,
        le=1440
    )

    notify_on_recovery: bool = True

class AlertRuleUpdate(BaseModel):

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150
    )

    enabled: bool | None = None

    failure_threshold: int | None = Field(
        default=None,
        ge=1,
        le=100
    )

    response_time_threshold_ms: float | None = Field(
        default=None,
        gt=0
    )

    cooldown_minutes: int | None = Field(
        default=None,
        ge=1,
        le=1440
    )

    notify_on_recovery: bool | None = None

class AlertRuleResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str
    monitor_id: str
    name: str
    enabled: bool
    failure_threshold: int
    response_time_threshold_ms: float | None
    cooldown_minutes: int
    notify_on_recovery: bool
    last_triggered_at: datetime | None
    created_at: datetime
    updated_at: datetime

class AlertEventResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str
    rule_id: str
    monitor_id: str
    event_type: str
    severity: str
    status: str
    message: str
    triggered_value: float | None
    triggered_at: datetime
    acknowledged_at: datetime | None
    resolved_at: datetime | None
    created_at: datetime