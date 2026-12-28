from pydantic import BaseModel, Field


# --------------------------------------------------
# INDIVIDUAL MONITOR AVAILABILITY
# --------------------------------------------------

class MonitorAvailabilityResponse(BaseModel):

    monitor_id: str

    monitor_name: str

    total_checks: int

    successful_checks: int

    failed_checks: int

    uptime_percentage: float | None

    failure_percentage: float | None

    average_response_time_ms: float | None


# --------------------------------------------------
# OVERALL AVAILABILITY RESPONSE
# --------------------------------------------------

class AvailabilityResponse(BaseModel):

    period_days: int

    total_monitors: int

    total_checks: int

    successful_checks: int

    failed_checks: int

    uptime_percentage: float | None

    failure_percentage: float | None

    average_response_time_ms: float | None

    daily_trends: list[dict] = Field(default_factory=list)

    monitors: list[MonitorAvailabilityResponse]