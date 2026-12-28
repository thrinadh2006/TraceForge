from uuid import uuid4

from sqlalchemy import (
    Column,
    String,
    DateTime,
    ForeignKey,
    Index,
)

from app.database import Base
from app.core.time_utils import utc_now_naive


class RevokedToken(Base):

    __tablename__ = "revoked_tokens"

    jti = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    expires_at = Column(
        DateTime,
        nullable=False,
    )

    revoked_at = Column(
        DateTime,
        default=utc_now_naive,
        nullable=False,
    )

    __table_args__ = (
        Index(
            "ix_revoked_tokens_expires_at",
            "expires_at",
        ),
    )