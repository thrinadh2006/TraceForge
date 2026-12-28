from datetime import date, timedelta

from sqlalchemy.orm import Session

from sqlalchemy import (
    and_,
    case,
    func
)

from app.models.monitor1 import Monitor

from app.models.monitoring_result1 import MonitoringResult
from app.core.time_utils import utc_now_naive
from app.services.access_service import accessible_monitor_ids


# --------------------------------------------------
# CALCULATE AVAILABILITY METRICS
# --------------------------------------------------

def calculate_availability(
    db: Session,
    user_id: str,
    period_days: int = 30
):

    # START DATE
    start_date = (
        utc_now_naive()
        - timedelta(days=period_days)
    )

    # --------------------------------------------------
    # FETCH USER MONITORS AND THEIR MONITORING RESULTS
    # --------------------------------------------------

    successful_count = func.coalesce(
        func.sum(
            case(
                (
                    MonitoringResult.is_success.is_(True),
                    1
                ),
                else_=0
            )
        ),
        0
    )

    failed_count = func.coalesce(
        func.sum(
            case(
                (
                    MonitoringResult.is_success.is_(False),
                    1
                ),
                else_=0
            )
        ),
        0
    )

    query = (
        db.query(

            Monitor.id.label("monitor_id"),

            Monitor.name.label("monitor_name"),

            func.count(
                MonitoringResult.id
            ).label("total_checks"),

            successful_count.label(
                "successful_checks"
            ),

            failed_count.label(
                "failed_checks"
            ),

            func.avg(
                MonitoringResult.response_time_ms
            ).label(
                "average_response_time_ms"
            )

        )

        .outerjoin(

            MonitoringResult,

            and_(

                MonitoringResult.monitor_id == Monitor.id,

                MonitoringResult.checked_at >= start_date

            )

        )

        .filter(Monitor.id.in_(accessible_monitor_ids(db, user_id)))

        .group_by(
            Monitor.id,
            Monitor.name
        )

        .order_by(
            Monitor.name.asc()
        )
    )

    results = query.all()

    response_counts = dict(
        db.query(
            Monitor.id,
            func.count(MonitoringResult.response_time_ms),
        )
        .outerjoin(
            MonitoringResult,
            and_(
                MonitoringResult.monitor_id == Monitor.id,
                MonitoringResult.checked_at >= start_date,
                MonitoringResult.response_time_ms.is_not(None),
            ),
        )
        .filter(Monitor.id.in_(accessible_monitor_ids(db, user_id)))
        .group_by(Monitor.id)
        .all()
    )

    daily_rows = (
        db.query(
            func.date(MonitoringResult.checked_at).label("day"),
            func.count(MonitoringResult.id).label("total_checks"),
            successful_count.label("successful_checks"),
            failed_count.label("failed_checks"),
            func.avg(MonitoringResult.response_time_ms).label(
                "average_response_time_ms"
            ),
        )
        .join(Monitor, MonitoringResult.monitor_id == Monitor.id)
        .filter(
            Monitor.id.in_(accessible_monitor_ids(db, user_id)),
            MonitoringResult.checked_at >= start_date,
        )
        .group_by(func.date(MonitoringResult.checked_at))
        .order_by(func.date(MonitoringResult.checked_at))
        .all()
    )

    # --------------------------------------------------
    # INITIALIZE OVERALL METRICS
    # --------------------------------------------------

    monitors = []

    total_checks = 0

    total_successful = 0

    total_failed = 0

    total_response_time = 0.0

    response_time_count = 0

    # --------------------------------------------------
    # PROCESS EACH MONITOR
    # --------------------------------------------------

    for row in results:

        checks = int(row.total_checks or 0)

        successful = int(
            row.successful_checks or 0
        )

        failed = int(
            row.failed_checks or 0
        )

        average_response = (
            float(row.average_response_time_ms)
            if row.average_response_time_ms is not None
            else None
        )

        # UPTIME
        uptime = None

        failure_percentage = None

        if checks > 0:

            uptime = round(
                (successful / checks) * 100,
                2
            )

            failure_percentage = round(
                (failed / checks) * 100,
                2
            )

        # ADD MONITOR METRICS
        monitors.append({

            "monitor_id": row.monitor_id,

            "monitor_name": row.monitor_name,

            "total_checks": checks,

            "successful_checks": successful,

            "failed_checks": failed,

            "uptime_percentage": uptime,

            "failure_percentage": failure_percentage,

            "average_response_time_ms": (
                round(average_response, 2)
                if average_response is not None
                else None
            )

        })

        # OVERALL TOTALS
        total_checks += checks

        total_successful += successful

        total_failed += failed

        valid_response_count = int(response_counts.get(row.monitor_id, 0))
        if average_response is not None and valid_response_count > 0:

            total_response_time += (
                average_response * valid_response_count
            )

            response_time_count += valid_response_count

    daily_trends = [
        {
            "date": (
                row.day.isoformat()
                if isinstance(row.day, date)
                else str(row.day)
            ),
            "total_checks": int(row.total_checks or 0),
            "successful_checks": int(row.successful_checks or 0),
            "failed_checks": int(row.failed_checks or 0),
            "uptime_percentage": round(
                int(row.successful_checks or 0)
                / int(row.total_checks or 1)
                * 100,
                2,
            ),
            "average_response_time_ms": (
                round(float(row.average_response_time_ms), 2)
                if row.average_response_time_ms is not None
                else None
            ),
        }
        for row in daily_rows
    ]

    # --------------------------------------------------
    # OVERALL UPTIME
    # --------------------------------------------------

    overall_uptime = None

    overall_failure_percentage = None

    if total_checks > 0:

        overall_uptime = round(
            (total_successful / total_checks) * 100,
            2
        )

        overall_failure_percentage = round(
            (total_failed / total_checks) * 100,
            2
        )

    # --------------------------------------------------
    # OVERALL RESPONSE TIME
    # --------------------------------------------------

    average_response_time = None

    if response_time_count > 0:

        average_response_time = round(
            total_response_time / response_time_count,
            2
        )

    # --------------------------------------------------
    # RETURN RESULT
    # --------------------------------------------------

    return {

        "period_days": period_days,

        "total_monitors": len(results),

        "total_checks": total_checks,

        "successful_checks": total_successful,

        "failed_checks": total_failed,

        "uptime_percentage": overall_uptime,

        "failure_percentage": overall_failure_percentage,

        "average_response_time_ms": average_response_time,

        "daily_trends": daily_trends,

        "monitors": monitors

    }