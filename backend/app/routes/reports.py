
import csv
from datetime import timedelta
from io import StringIO

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.time_utils import utc_now_naive
from app.database import get_db
from app.dependencies.auth import get_current_user
from app.models.incident1 import Incident
from app.models.monitor1 import Monitor
from app.models.user1 import User
from app.services.access_service import accessible_monitor_ids, accessible_monitor_query
from app.services.availability_service import calculate_availability


router = APIRouter()


def _spreadsheet_safe(value):
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def build_health_report(db: Session, user: User, period_days: int) -> dict:
    generated_at = utc_now_naive()
    start_date = generated_at - timedelta(days=period_days)

    availability = calculate_availability(db, user.id, period_days)

    monitor_rows = (
        accessible_monitor_query(db, user.id)
        .order_by(Monitor.name.asc())
        .all()
    )

    incident_rows = (
        db.query(
            Incident.monitor_id,
            Incident.status,
            Incident.started_at,
            Incident.resolved_at,
        )
        .filter(
            Incident.monitor_id.in_(accessible_monitor_ids(db, user.id)),
            Incident.started_at >= start_date,
        )
        .all()
    )

    incident_by_monitor = {}

    for row in incident_rows:
        summary = incident_by_monitor.setdefault(
            row.monitor_id,
            {
                "total": 0,
                "resolved": 0,
                "resolution_minutes": [],
            },
        )

        summary["total"] += 1

        if row.status == "resolved":
            summary["resolved"] += 1

        if row.resolved_at is not None:
            summary["resolution_minutes"].append(
                (row.resolved_at - row.started_at).total_seconds() / 60
            )

    availability_by_monitor = {
        item["monitor_id"]: item
        for item in availability["monitors"]
    }

    reports = []

    for monitor in monitor_rows:
        metrics = availability_by_monitor.get(monitor.id, {})

        incidents = incident_by_monitor.get(
            monitor.id,
            {
                "total": 0,
                "resolved": 0,
                "resolution_minutes": [],
            },
        )

        resolution_times = incidents["resolution_minutes"]

        total_checks = int(metrics.get("total_checks", 0))
        failed_checks = int(metrics.get("failed_checks", 0))

        uptime = metrics.get("uptime_percentage")

        if not total_checks:
            health = "no_data"
        elif monitor.status == "down":
            health = "down"
        elif uptime is not None and uptime < 99:
            health = "degraded"
        else:
            health = "healthy"

        reports.append({
            "monitor_id": monitor.id,
            "monitor_name": monitor.name,
            "endpoint": monitor.url,
            "monitoring_period_days": period_days,
            "period_start": start_date,
            "period_end": generated_at,
            "total_checks": total_checks,
            "successful_checks": int(metrics.get("successful_checks", 0)),
            "failed_checks": failed_checks,
            "uptime_percentage": uptime,
            "estimated_downtime_minutes": round(
                failed_checks * monitor.interval_seconds / 60,
                2,
            ),
            "average_response_time_ms": metrics.get(
                "average_response_time_ms"
            ),
            "incident_count": incidents["total"],
            "resolved_incident_count": incidents["resolved"],
            "average_resolution_minutes": (
                round(sum(resolution_times) / len(resolution_times), 2)
                if resolution_times
                else None
            ),
            "health_status": health,
        })

    return {
        "generated_at": generated_at,
        "period_days": period_days,
        "period_start": start_date,
        "period_end": generated_at,
        "total_monitors": len(reports),
        "total_incidents": sum(
            item["incident_count"] for item in reports
        ),
        "monitors": reports,
    }


@router.get("/health")
def get_health_report(
    period_days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return build_health_report(db, current_user, period_days)


@router.get("/health.csv")
def download_health_report_csv(
    period_days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    report = build_health_report(db, current_user, period_days)

    output = StringIO()

    fields = [
        "monitor_name",
        "endpoint",
        "monitoring_period_days",
        "total_checks",
        "successful_checks",
        "failed_checks",
        "uptime_percentage",
        "estimated_downtime_minutes",
        "average_response_time_ms",
        "incident_count",
        "resolved_incident_count",
        "average_resolution_minutes",
        "health_status",
    ]

    writer = csv.DictWriter(
        output,
        fieldnames=fields,
        extrasaction="ignore",
    )

    writer.writeheader()

    writer.writerows(
        {
            **item,
            "monitor_name": _spreadsheet_safe(item["monitor_name"]),
            "endpoint": _spreadsheet_safe(item["endpoint"]),
        }
        for item in report["monitors"]
    )

    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f"attachment; filename=traceforge-health-{period_days}d.csv"
            )
        },
    )
