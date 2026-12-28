
from uuid import uuid4
from sqlalchemy import (
    Column,
    String,
    Float,
    DateTime,
    ForeignKey,
    Text,
    Index,
)

from app.database import Base
from app.core.time_utils import utc_now_naive

class AlertEvent(Base):

    __tablename__ = "alert_events"

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
        index=True
    )

    rule_id = Column(
        String(36),
        ForeignKey("alert_rules.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    monitor_id = Column(
        String(36),
        ForeignKey("monitors.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    event_type = Column(
        String(50),
        nullable=False
    )

    severity = Column(
        String(30),
        default="warning",
        nullable=False
    )

    status = Column(
        String(30),
        default="active",
        nullable=False
    )

    message = Column(
        Text,
        nullable=False
    )

    triggered_value = Column(
        Float,
        nullable=True
    )

    triggered_at = Column(
        DateTime,
        default=utc_now_naive,
        nullable=False
    )

    acknowledged_at = Column(
        DateTime,
        nullable=True
    )

    resolved_at = Column(
        DateTime,
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=utc_now_naive,
        nullable=False
    )

    __table_args__ = (
        Index(
            "ix_alert_events_monitor_status",
            "monitor_id",
            "status"
        ),
        Index(
            "ix_alert_events_rule_status",
            "rule_id",
            "status"
        ),
    )