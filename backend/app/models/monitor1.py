from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    text
)

from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class Monitor(Base):

    __tablename__ = "monitors"

    id = Column(
        String(36),
        primary_key=True,
        index=True
    )

    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    team_id = Column(
        String(36),
        ForeignKey("teams.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    name = Column(
        String(100),
        nullable=False
    )

    url = Column(
        String(2048),
        nullable=False
    )

    interval_seconds = Column(
        Integer,
        default=60,
        nullable=False
    )

    # ENABLE / PAUSE MONITORING
    enabled = Column(
        Boolean,
        default=True,
        server_default=text("true"),
        nullable=False
    )

    # HTTP REQUEST TIMEOUT
    timeout_seconds = Column(
        Integer,
        default=10,
        server_default=text("10"),
        nullable=False
    )

    # TOTAL HTTP ATTEMPTS
    max_retries = Column(
        Integer,
        default=3,
        server_default=text("3"),
        nullable=False
    )

    status = Column(
        String(30),
        default="pending"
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

    # USER RELATIONSHIP
    user = relationship(
        "User",
        back_populates="monitors"
    )

    # MONITORING HISTORY
    monitoring_results = relationship(
        "MonitoringResult",
        back_populates="monitor",
        cascade="all, delete-orphan",
        passive_deletes=True
    )

    # INCIDENTS
    incidents = relationship(
        "Incident",
        back_populates="monitor",
        cascade="all, delete-orphan",
        passive_deletes=True
    )