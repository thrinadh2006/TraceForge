"""Block Supabase public API access to TraceForge tables.

Revision ID: b7c1d2e3f4a5
Revises: 6c2a9f41d8b7
"""
from alembic import op
import sqlalchemy as sa

revision = "b7c1d2e3f4a5"
down_revision = "6c2a9f41d8b7"
branch_labels = None
depends_on = None


def _set_rls(action):
    bind = op.get_bind()

    if bind.dialect.name != "postgresql":
        return

    for table in sa.inspect(bind).get_table_names():
        op.execute(f'ALTER TABLE "{table}" {action} ROW LEVEL SECURITY')


def upgrade():
    _set_rls("ENABLE")


def downgrade():
    _set_rls("DISABLE")
