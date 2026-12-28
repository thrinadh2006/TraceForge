from pydantic import (
    BaseModel,
    Field,
    HttpUrl,
    ConfigDict
)


# CREATE MONITOR
class MonitorCreate(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=100
    )

    url: HttpUrl

    interval_seconds: int = Field(
        default=60,
        ge=30,
        le=3600
    )

    enabled: bool = True

    timeout_seconds: int = Field(
        default=10,
        ge=3,
        le=60
    )

    max_retries: int = Field(
        default=3,
        ge=1,
        le=5
    )

    team_id: str | None = Field(default=None, min_length=36, max_length=36)


# UPDATE MONITOR
class MonitorUpdate(BaseModel):

    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    url: HttpUrl | None = None

    interval_seconds: int | None = Field(
        default=None,
        ge=30,
        le=3600
    )

    enabled: bool | None = None

    timeout_seconds: int | None = Field(
        default=None,
        ge=3,
        le=60
    )

    max_retries: int | None = Field(
        default=None,
        ge=1,
        le=5
    )

    team_id: str | None = Field(default=None, min_length=36, max_length=36)


# MONITOR RESPONSE
class MonitorResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: str
    user_id: str
    team_id: str | None = None

    name: str
    url: HttpUrl

    interval_seconds: int

    enabled: bool

    timeout_seconds: int

    max_retries: int

    status: str