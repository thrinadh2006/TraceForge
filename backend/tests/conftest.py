import os

# Configure test dependencies before importing the application.
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault(
    "JWT_SECRET_KEY",
    "traceforge-test-secret-key-do-not-use-in-production"
)

os.environ.setdefault("JWT_ALGORITHM", "HS256")

os.environ.setdefault(
    "ACCESS_TOKEN_EXPIRE_MINUTES",
    "30"
)


import pytest

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from fastapi.testclient import TestClient

from app.main import app

from app.database import Base, get_db

from app.services import scheduler_service


# Import all models before creating test tables.
from app.models.user1 import User
from app.models.monitor1 import Monitor
from app.models.monitoring_result1 import MonitoringResult
from app.models.incident1 import Incident
from app.models.team1 import Team, TeamMembership
from app.models.audit_log1 import AuditLog
from app.models.revoked_token import RevokedToken
from app.models.password_reset_token import PasswordResetToken


@pytest.fixture
def test_engine():

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    # Enable foreign key constraints in SQLite.
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):

        cursor = dbapi_connection.cursor()

        cursor.execute("PRAGMA foreign_keys=ON")

        cursor.close()

    Base.metadata.create_all(bind=engine)

    yield engine

    Base.metadata.drop_all(bind=engine)

    engine.dispose()


@pytest.fixture
def db_session(test_engine):

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    db = TestingSessionLocal()

    try:

        yield db

    finally:

        db.close()


@pytest.fixture
def client(test_engine, monkeypatch):

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    def override_get_db():

        db = TestingSessionLocal()

        try:

            yield db

        finally:

            db.close()

    # Replace production database dependency.
    app.dependency_overrides[get_db] = override_get_db

    # Prevent background scheduler jobs during tests.
    monkeypatch.setattr(
        scheduler_service,
        "start_scheduler",
        lambda: None
    )

    monkeypatch.setattr(
        scheduler_service,
        "stop_scheduler",
        lambda: None
    )

    monkeypatch.setattr(
        scheduler_service,
        "schedule_monitor",
        lambda monitor_id, interval_seconds: None
    )

    monkeypatch.setattr(
        scheduler_service,
        "remove_monitor_schedule",
        lambda monitor_id: None
    )

    with TestClient(app) as test_client:

        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def create_user_token(client):

    def _create_user_token(
        email,
        password="TestPassword123",
        name="Test User"
    ):

        register_response = client.post(
            "/api/v1/auth/register",
            json={
                "name": name,
                "email": email,
                "password": password
            }
        )

        assert register_response.status_code == 201

        login_response = client.post(
            "/api/v1/auth/login",
            data={
                "username": email,
                "password": password
            }
        )

        assert login_response.status_code == 200

        token = login_response.json()["access_token"]

        return {
            "Authorization": f"Bearer {token}"
        }

    return _create_user_token