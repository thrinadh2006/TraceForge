from logging.config import fileConfig

from alembic import context

from app.database import Base, engine


# ALEMBIC CONFIGURATION
config = context.config


# CONFIGURE LOGGING
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# IMPORT ALL MODELS
from app.models.user1 import User
from app.models.monitor1 import Monitor
from app.models.monitoring_result1 import MonitoringResult
from app.models.incident1 import Incident

from app.models.alert_rule1 import AlertRule
from app.models.alert_event1 import AlertEvent
from app.models.notification1 import NotificationDelivery

from app.models.team1 import Team, TeamMembership
from app.models.audit_log1 import AuditLog

from app.models.revoked_token import RevokedToken
from app.models.password_reset_token import PasswordResetToken


# DATABASE METADATA
target_metadata = Base.metadata


# OFFLINE MIGRATIONS
def run_migrations_offline():

    url = engine.url.render_as_string(
        hide_password=False
    )

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True
    )

    with context.begin_transaction():
        context.run_migrations()


# ONLINE MIGRATIONS
def run_migrations_online():

    with engine.connect() as connection:

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True
        )

        with context.begin_transaction():
            context.run_migrations()


# EXECUTE MIGRATIONS
if context.is_offline_mode():

    run_migrations_offline()

else:

    run_migrations_online()