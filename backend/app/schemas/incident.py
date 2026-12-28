from pydantic import BaseModel, ConfigDict, Field
from datetime import datetime


# INCIDENT RESPONSE
class IncidentResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str

    monitor_id: str

    title: str

    description: str | None

    status: str

    failure_count: int

    severity: str

    error_type: str

    status_code: int | None

    response_time_ms: float | None

    started_at: datetime

    last_failure_at: datetime

    resolved_at: datetime | None


# PAGINATED INCIDENT RESPONSE
class IncidentPageResponse(BaseModel):

    incidents: list[IncidentResponse]

    total: int

    page: int

    page_size: int

    total_pages: int


# INCIDENT STATISTICS RESPONSE
class IncidentStatsResponse(BaseModel):

    total_incidents: int

    open_incidents: int

    resolved_incidents: int

    total_failures: int

    critical_incidents: int

    high_incidents: int

    medium_incidents: int

    low_incidents: int

    severity_breakdown: dict[str, int]

    error_type_breakdown: dict[str, int]


# RELIABILITY METRICS RESPONSE
class ReliabilityMetricsResponse(BaseModel):

    period_days: int

    total_incidents: int

    resolved_incidents: int

    open_incidents: int

    resolution_rate: float

    average_failures_per_incident: float

    mttr_minutes: float | None

    average_resolution_minutes: float | None

    recurring_monitors: int

    most_affected_monitors: list[dict]

    daily_trends: list[dict] = Field(default_factory=list)