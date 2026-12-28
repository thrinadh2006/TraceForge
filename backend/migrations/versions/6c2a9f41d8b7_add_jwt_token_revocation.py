"""Add persistent JWT token revocation.

Revision ID: 6c2a9f41d8b7
Revises: 445f2133528c
"""

from typing import Sequence, Union

from alembic import op

import sqlalchemy as sa


# Revision identifiers
revision: str = "6c2a9f41d8b7"

down_revision: Union[str, Sequence[str], None] = "445f2133528c"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    # Create revoked token records.
    op.create_table(
        "revoked_tokens",

        sa.Column(
            "jti",
            sa.String(length=36),
            nullable=False,
        ),

        sa.Column(
            "user_id",
            sa.String(length=36),
            nullable=False,
        ),

        sa.Column(
            "expires_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.Column(
            "revoked_at",
            sa.DateTime(),
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),

        sa.PrimaryKeyConstraint("jti"),
    )

    # Index user ownership.
    op.create_index(
        "ix_revoked_tokens_user_id",
        "revoked_tokens",
        ["user_id"],
        unique=False,
    )

    # Index expiration for cleanup operations.
    op.create_index(
        "ix_revoked_tokens_expires_at",
        "revoked_tokens",
        ["expires_at"],
        unique=False,
    )


def downgrade() -> None:

    op.drop_index(
        "ix_revoked_tokens_expires_at",
        table_name="revoked_tokens",
    )

    op.drop_index(
        "ix_revoked_tokens_user_id",
        table_name="revoked_tokens",
    )

    op.drop_table("revoked_tokens")