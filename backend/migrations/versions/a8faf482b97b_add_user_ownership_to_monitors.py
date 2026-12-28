"""Create initial TraceForge database schema.

Revision ID: a8faf482b97b
Revises:
Create Date: 2026-12-24
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a8faf482b97b"
down_revision: Union[str, Sequence[str], None] = None
branch_labels = None
depends_on = None


def upgrade():

    # -------------------------------------------------
    # 1. USERS TABLE
    # -------------------------------------------------

    op.create_table(
        "users",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
            nullable=False
        ),

        sa.Column(
            "name",
            sa.String(100),
            nullable=False
        ),

        sa.Column(
            "email",
            sa.String(255),
            nullable=False
        ),

        sa.Column(
            "hashed_password",
            sa.String(255),
            nullable=False
        ),

        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False
        )
    )

    op.create_index(
        "ix_users_id",
        "users",
        ["id"],
        unique=False
    )

    op.create_index(
        "ix_users_email",
        "users",
        ["email"],
        unique=True
    )


    # -------------------------------------------------
    # 2. MONITORS TABLE
    # -------------------------------------------------

    op.create_table(
        "monitors",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
            nullable=False
        ),

        sa.Column(
            "user_id",
            sa.String(36),
            nullable=False
        ),

        sa.Column(
            "name",
            sa.String(100),
            nullable=False
        ),

        sa.Column(
            "url",
            sa.String(2048),
            nullable=False
        ),

        sa.Column(
            "interval_seconds",
            sa.Integer(),
            server_default="60"
        ),

        sa.Column(
            "status",
            sa.String(30),
            server_default="pending"
        ),

        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP")
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP")
        ),

        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_monitors_user_id_users",
            ondelete="CASCADE"
        )
    )

    op.create_index(
        "ix_monitors_id",
        "monitors",
        ["id"],
        unique=False
    )

    op.create_index(
        "ix_monitors_user_id",
        "monitors",
        ["user_id"],
        unique=False
    )


    # -------------------------------------------------
    # 3. MONITORING RESULTS TABLE
    # -------------------------------------------------

    op.create_table(
        "monitoring_results",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
            nullable=False
        ),

        sa.Column(
            "monitor_id",
            sa.String(36),
            nullable=False
        ),

        sa.Column(
            "status_code",
            sa.Integer(),
            nullable=True
        ),

        sa.Column(
            "response_time_ms",
            sa.Float(),
            nullable=True
        ),

        sa.Column(
            "is_success",
            sa.Boolean(),
            nullable=False
        ),

        sa.Column(
            "error_message",
            sa.Text(),
            nullable=True
        ),

        sa.Column(
            "checked_at",
            sa.DateTime(),
            nullable=False
        ),

        sa.ForeignKeyConstraint(
            ["monitor_id"],
            ["monitors.id"],
            name="fk_monitoring_results_monitor_id",
            ondelete="CASCADE"
        )
    )

    op.create_index(
        "ix_monitoring_results_id",
        "monitoring_results",
        ["id"],
        unique=False
    )

    op.create_index(
        "ix_monitoring_results_monitor_id",
        "monitoring_results",
        ["monitor_id"],
        unique=False
    )


    # -------------------------------------------------
    # 4. INCIDENTS TABLE
    # -------------------------------------------------

    op.create_table(
        "incidents",

        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
            nullable=False
        ),

        sa.Column(
            "monitor_id",
            sa.String(36),
            nullable=False
        ),

        sa.Column(
            "title",
            sa.String(200),
            nullable=False
        ),

        sa.Column(
            "description",
            sa.Text(),
            nullable=True
        ),

        sa.Column(
            "status",
            sa.String(30),
            server_default="open",
            nullable=False
        ),

        sa.Column(
            "failure_count",
            sa.Integer(),
            server_default="1",
            nullable=False
        ),

        sa.Column(
            "started_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False
        ),

        sa.Column(
            "last_failure_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False
        ),

        sa.Column(
            "resolved_at",
            sa.DateTime(),
            nullable=True
        ),

        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP")
        ),

        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("CURRENT_TIMESTAMP")
        ),

        sa.ForeignKeyConstraint(
            ["monitor_id"],
            ["monitors.id"],
            name="fk_incidents_monitor_id",
            ondelete="CASCADE"
        )
    )

    op.create_index(
        "ix_incidents_id",
        "incidents",
        ["id"],
        unique=False
    )

    op.create_index(
        "ix_incidents_monitor_id",
        "incidents",
        ["monitor_id"],
        unique=False
    )


def downgrade():

    # Drop tables in reverse dependency order.

    op.drop_table("incidents")

    op.drop_table("monitoring_results")

    op.drop_table("monitors")

    op.drop_table("users")