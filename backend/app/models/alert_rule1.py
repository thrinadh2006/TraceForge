
from uuid import uuid4
from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
)

from app.database import Base
from app.core.time_utils import utc_now_naive

class AlertRule(Base):

    __tablename__ = "alert_rules"

    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
        index=True
    )

    monitor_id = Column(
        String(36),
        ForeignKey("monitors.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    name = Column(
        String(150),
        nullable=False
    )

    enabled = Column(
        Boolean,
        default=True,
        nullable=False
    )

    failure_threshold = Column(
        Integer,
        default=3,
        nullable=False
    )

    response_time_threshold_ms = Column(
        Float,
        nullable=True
    )

    cooldown_minutes = Column(
        Integer,
        default=15,
        nullable=False
    )

    notify_on_recovery = Column(
        Boolean,
        default=True,
        nullable=False
    )

    last_triggered_at = Column(
        DateTime,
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
            "ix_alert_rules_monitor_enabled",
            "monitor_id",
            "enabled"
        ),
    )