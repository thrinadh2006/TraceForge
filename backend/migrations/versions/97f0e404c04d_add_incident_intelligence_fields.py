"""add incident intelligence fields

Revision ID: 97f0e404c04d
Revises: f501450c8e74
Create Date: 2026-12-26 17:16:36.053567
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision: str = "97f0e404c04d"

down_revision: Union[str, Sequence[str], None] = "f501450c8e74"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


# CHECK COLUMN
def column_exists(table_name, column_name):

    inspector = sa.inspect(op.get_bind())

    columns = inspector.get_columns(table_name)

    return any(
        column["name"] == column_name
        for column in columns
    )


# CHECK INDEX
def index_exists(table_name, index_name):

    inspector = sa.inspect(op.get_bind())

    indexes = inspector.get_indexes(table_name)

    return any(
        index["name"] == index_name
        for index in indexes
    )


# CREATE INDEX ONLY IF MISSING
def create_index_if_missing(
    index_name,
    table_name,
    columns,
    unique=False
):

    if not index_exists(table_name, index_name):

        op.create_index(
            index_name,
            table_name,
            columns,
            unique=unique
        )


# UPGRADE
def upgrade() -> None:

    # INCIDENT COLUMNS

    if not column_exists("incidents", "severity"):

        op.add_column(
            "incidents",
            sa.Column(
                "severity",
                sa.String(20),
                server_default=sa.text("'medium'"),
                nullable=False
            )
        )

    if not column_exists("incidents", "error_type"):

        op.add_column(
            "incidents",
            sa.Column(
                "error_type",
                sa.String(50),
                server_default=sa.text("'unknown'"),
                nullable=False
            )
        )

    if not column_exists("incidents", "status_code"):

        op.add_column(
            "incidents",
            sa.Column(
                "status_code",
                sa.Integer(),
                nullable=True
            )
        )

    if not column_exists("incidents", "response_time_ms"):

        op.add_column(
            "incidents",
            sa.Column(
                "response_time_ms",
                sa.Float(),
                nullable=True
            )
        )

    # INCIDENT INDEXES

    create_index_if_missing(
        "ix_incidents_id",
        "incidents",
        ["id"]
    )

    create_index_if_missing(
        "ix_incidents_error_type",
        "incidents",
        ["error_type"]
    )

    create_index_if_missing(
        "ix_incidents_severity",
        "incidents",
        ["severity"]
    )

    create_index_if_missing(
        "ix_incidents_status",
        "incidents",
        ["status"]
    )

    create_index_if_missing(
        "ix_incidents_monitor_status",
        "incidents",
        ["monitor_id", "status"]
    )

    # MONITORING RESULTS INDEX

    create_index_if_missing(
        "ix_monitoring_results_id",
        "monitoring_results",
        ["id"]
    )

    # MONITORS

    if column_exists("monitors", "interval_seconds"):

        inspector = sa.inspect(op.get_bind())

        columns = inspector.get_columns("monitors")

        interval_column = next(
            column
            for column in columns
            if column["name"] == "interval_seconds"
        )

        if interval_column["nullable"] and op.get_bind().dialect.name != "sqlite":

            # Handle existing NULL values first.

            op.execute(
                sa.text(
                    """
                    UPDATE monitors
                    SET interval_seconds = 60
                    WHERE interval_seconds IS NULL
                    """
                )
            )

            op.alter_column(
                "monitors",
                "interval_seconds",
                existing_type=sa.Integer(),
                nullable=False,
                existing_server_default=sa.text("60")
            )

    create_index_if_missing(
        "ix_monitors_id",
        "monitors",
        ["id"]
    )

    # USERS

    if column_exists("users", "created_at"):

        inspector = sa.inspect(op.get_bind())

        columns = inspector.get_columns("users")

        created_at_column = next(
            column
            for column in columns
            if column["name"] == "created_at"
        )

        if created_at_column["nullable"] and op.get_bind().dialect.name != "sqlite":

            op.execute(
                sa.text(
                    """
                    UPDATE users
                    SET created_at = CURRENT_TIMESTAMP
                    WHERE created_at IS NULL
                    """
                )
            )

            op.alter_column(
                "users",
                "created_at",
                existing_type=sa.DateTime(),
                nullable=False,
                existing_server_default=sa.text(
                    "CURRENT_TIMESTAMP"
                )
            )

    # HANDLE EMAIL INDEX

    if index_exists("users", "email"):

        if index_exists("users", "ix_users_email"):

            op.drop_index(
                "email",
                table_name="users"
            )

        else:

            op.drop_index(
                "email",
                table_name="users"
            )

    create_index_if_missing(
        "ix_users_email",
        "users",
        ["email"],
        unique=True
    )

    create_index_if_missing(
        "ix_users_id",
        "users",
        ["id"]
    )


# DOWNGRADE
def downgrade() -> None:

    # Remove indexes only when present.

    indexes_to_remove = [
        ("users", "ix_users_id"),
        ("users", "ix_users_email"),
        ("monitors", "ix_monitors_id"),
        ("monitoring_results", "ix_monitoring_results_id"),
        ("incidents", "ix_incidents_status"),
        ("incidents", "ix_incidents_severity"),
        ("incidents", "ix_incidents_monitor_status"),
        ("incidents", "ix_incidents_error_type"),
        ("incidents", "ix_incidents_id"),
    ]

    for table_name, index_name in indexes_to_remove:

        if index_exists(table_name, index_name):

            op.drop_index(
                index_name,
                table_name=table_name
            )

    # Remove incident columns.

    columns_to_remove = [
        "response_time_ms",
        "status_code",
        "error_type",
        "severity",
    ]

    for column_name in columns_to_remove:

        if column_exists("incidents", column_name):

            op.drop_column(
                "incidents",
                column_name
            )