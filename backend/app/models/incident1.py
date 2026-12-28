from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    Text,
    Float,
    ForeignKey,
    text,
    Index
)

from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class Incident(Base):

    __tablename__ = "incidents"

    id = Column(
        String(36),
        primary_key=True,
        index=True
    )

    monitor_id = Column(
        String(36),
        ForeignKey("monitors.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    title = Column(
        String(200),
        nullable=False
    )

    description = Column(
        Text,
        nullable=True
    )

    status = Column(
        String(30),
        default="open",
        nullable=False,
        index=True
    )

    # INCIDENT INTELLIGENCE

    severity = Column(
        String(20),
        default="medium",
        server_default=text("'medium'"),
        nullable=False,
        index=True
    )

    error_type = Column(
        String(50),
        default="unknown",
        server_default=text("'unknown'"),
        nullable=False,
        index=True
    )

    status_code = Column(
        Integer,
        nullable=True
    )

    response_time_ms = Column(
        Float,
        nullable=True
    )

    # FAILURE TRACKING

    failure_count = Column(
        Integer,
        default=1,
        nullable=False
    )

    started_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    last_failure_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    resolved_at = Column(
        DateTime,
        nullable=True
    )

    created_at = Column(
        DateTime,
        server_default=func.now()
    )

    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )

    monitor = relationship(
        "Monitor",
        back_populates="incidents"
    )

    __table_args__ = (
        Index(
            "ix_incidents_monitor_status",
            "monitor_id",
            "status"
        ),
    )