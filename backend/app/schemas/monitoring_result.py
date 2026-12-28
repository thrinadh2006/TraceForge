from pydantic import BaseModel, ConfigDict
from datetime import datetime


class MonitoringResultResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str
    monitor_id: str
    status_code: int | None
    response_time_ms: float | None
    is_success: bool
    error_message: str | None
    checked_at: datetime