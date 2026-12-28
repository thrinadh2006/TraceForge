"""add notification delivery uniqueness

Revision ID: 445f2133528c
Revises: a6b80e4d192f
Create Date: 2026-12-27
"""

from typing import Sequence, Union

from alembic import op


# Revision identifiers
revision: str = "445f2133528c"
down_revision: Union[str, Sequence[str], None] = "a6b80e4d192f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Prevent duplicate notification types for the same alert event."""

    op.create_unique_constraint(
        "uq_notification_event_type",
        "notification_deliveries",
        ["alert_event_id", "notification_type"],
    )


def downgrade() -> None:
    """Remove notification uniqueness constraint."""

    op.drop_constraint(
        "uq_notification_event_type",
        "notification_deliveries",
        type_="unique",
    )