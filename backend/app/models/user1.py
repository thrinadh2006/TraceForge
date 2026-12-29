from sqlalchemy import Boolean, Column, String, DateTime, text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database import Base


class User(Base):

    __tablename__ = "users"

    id = Column(
        String(36),
        primary_key=True,
        index=True
    )

    name = Column(
        String(100),
        nullable=False
    )

    email = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    hashed_password = Column(
        String(255),
        nullable=False
    )

    role = Column(
        String(24),
        nullable=False,
        default="user",
        server_default="user",
        index=True,
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
        index=True,
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    # One user can have multiple monitors
    monitors = relationship(
        "Monitor",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True
    )