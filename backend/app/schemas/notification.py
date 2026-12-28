from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str

    alert_event_id: str

    recipient_email: str

    notification_type: str

    subject: str

    status: str

    attempts: int

    max_attempts: int

    sent_at: datetime | None

    last_error: str | None

    created_at: datetime