from pydantic import BaseModel


class MonitorAnalyticsResponse(BaseModel):

    monitor_id: str

    total_checks: int

    successful_checks: int

    failed_checks: int

    uptime_percentage: float

    avg_response_time_ms: float | None

    min_response_time_ms: float | None

    max_response_time_ms: float | None