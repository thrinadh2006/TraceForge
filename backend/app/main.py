import logging
import os

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy.exc import SQLAlchemyError, IntegrityError

from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.exceptions import RequestValidationError

# Routes
from app.routes import (
    system,
    monitors,
    incidents,
    auth1,
    availability,
    alerts,
    notifications
)
from app.routes import admin, teams, reports

# Models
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

# Services
from app.services import scheduler_service

# Logging and middleware
from app.core.logging_config import setup_logging
from app.middleware.request_logging import RequestLoggingMiddleware

# Exception handlers
from app.handlers.exception_handlers import (
    http_exception_handler,
    validation_exception_handler,
    integrity_exception_handler,
    database_exception_handler,
    general_exception_handler
)


# Configure logging
setup_logging()

logger = logging.getLogger(__name__)


# Application lifespan
@asynccontextmanager
async def lifespan(app: FastAPI):

    # JWT secret validation
    jwt_secret = os.getenv("JWT_SECRET_KEY", "")

    if not jwt_secret or len(jwt_secret) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must be set and contain at least 32 characters"
        )

    # JWT algorithm validation
    jwt_algorithm = os.getenv("JWT_ALGORITHM", "HS256").strip()

    if jwt_algorithm != "HS256":
        raise RuntimeError(
            "Unsupported JWT algorithm. Only HS256 is allowed."
        )

    logger.info("JWT configuration validated successfully")

    logger.info("TraceForge application starting")

    try:

        if os.getenv("SCHEDULER_ENABLED", "true").lower() == "true":
            scheduler_service.start_scheduler()
            logger.info("TraceForge scheduler started")
        else:
            logger.info("TraceForge scheduler disabled for this replica")

    except Exception:

        logger.exception("Scheduler startup failed")

        raise

    yield

    if os.getenv("SCHEDULER_ENABLED", "true").lower() == "true":
        scheduler_service.stop_scheduler()

    logger.info("TraceForge application stopped")


# Create FastAPI application
app = FastAPI(
    title="TraceForge",
    description="API Monitoring and Incident Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan
)


# Request logging middleware
app.add_middleware(RequestLoggingMiddleware)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


# Register exception handlers
app.add_exception_handler(
    StarletteHTTPException,
    http_exception_handler
)

app.add_exception_handler(
    RequestValidationError,
    validation_exception_handler
)

app.add_exception_handler(
    IntegrityError,
    integrity_exception_handler
)

app.add_exception_handler(
    SQLAlchemyError,
    database_exception_handler
)

app.add_exception_handler(
    Exception,
    general_exception_handler
)


# Register API routers

app.include_router(
    system.router,
    prefix="/api/v1/system",
    tags=["System"]
)

app.include_router(
    monitors.router,
    prefix="/api/v1/monitors",
    tags=["Monitors"]
)

app.include_router(
    incidents.router,
    prefix="/api/v1/incidents",
    tags=["Incidents"]
)

app.include_router(
    auth1.router,
    prefix="/api/v1/auth",
    tags=["Authentication"]
)

app.include_router(
    availability.router,
    prefix="/api/v1/availability",
    tags=["Availability"]
)

app.include_router(
    alerts.router,
    prefix="/api/v1/alerts",
    tags=["Alert Management"]
)

app.include_router(
    notifications.router,
    prefix="/api/v1/notifications",
    tags=["Notifications"]
)

app.include_router(
    admin.router,
    prefix="/api/v1/admin",
    tags=["Platform Administration"]
)

app.include_router(
    teams.router,
    prefix="/api/v1/teams",
    tags=["Teams"]
)

app.include_router(
    reports.router,
    prefix="/api/v1/reports",
    tags=["Health Reports"]
)


# Root endpoint
@app.get("/")
def home():

    return {
        "name": "TraceForge",
        "message": "API Monitoring and Incident Intelligence Platform",
        "status": "running",
        "version": "1.0.0"
    }