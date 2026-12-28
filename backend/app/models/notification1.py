from uuid import uuid4

from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    ForeignKey,
    Text,
    Index,
    UniqueConstraint,
)

from app.database import Base
from app.core.time_utils import utc_now_naive


class NotificationDelivery(Base):

    __tablename__ = "notification_deliveries"

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
        index=True
    )

    alert_event_id = Column(
        String(36),
        ForeignKey("alert_events.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    recipient_email = Column(
        String(255),
        nullable=False
    )

    notification_type = Column(
        String(50),
        nullable=False
    )

    subject = Column(
        String(255),
        nullable=False
    )

    message = Column(
        Text,
        nullable=False
    )

    status = Column(
        String(30),
        default="pending",
        nullable=False,
        index=True
    )

    attempts = Column(
        Integer,
        default=0,
        nullable=False
    )

    max_attempts = Column(
        Integer,
        default=5,
        nullable=False
    )

    next_attempt_at = Column(
        DateTime,
        default=utc_now_naive,
        nullable=False
    )

    sent_at = Column(
        DateTime,
        nullable=True
    )

    last_error = Column(
        Text,
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=utc_now_naive,
        nullable=False
    )

    updated_at = Column(
        DateTime,
        default=utc_now_naive,
        onupdate=utc_now_naive,
        nullable=False
    )

    __table_args__ = (
        Index(
            "ix_notification_status_next_attempt",
            "status",
            "next_attempt_at"
        ),
        UniqueConstraint(
            "alert_event_id",
            "notification_type",
            name="uq_notification_event_type"
        ),
    )