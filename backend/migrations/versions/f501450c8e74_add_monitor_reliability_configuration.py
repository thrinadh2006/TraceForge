"""add monitor reliability configuration

Revision ID: f501450c8e74
Revises: a8faf482b97b
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f501450c8e74"

down_revision: Union[str, Sequence[str], None] = "a8faf482b97b"

branch_labels = None

depends_on = None


def upgrade() -> None:

    op.add_column(
        "monitors",
        sa.Column(
            "enabled",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False
        )
    )

    op.add_column(
        "monitors",
        sa.Column(
            "timeout_seconds",
            sa.Integer(),
            server_default=sa.text("10"),
            nullable=False
        )
    )

    op.add_column(
        "monitors",
        sa.Column(
            "max_retries",
            sa.Integer(),
            server_default=sa.text("3"),
            nullable=False
        )
    )


def downgrade() -> None:

    op.drop_column("monitors", "max_retries")

    op.drop_column("monitors", "timeout_seconds")

    op.drop_column("monitors", "enabled")