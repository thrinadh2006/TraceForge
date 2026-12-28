from sqlalchemy.orm import Session
from sqlalchemy import func, case

from app.models.monitoring_result1 import MonitoringResult


def get_monitor_analytics(db: Session, monitor_id: str):

    stats = (
        db.query(

            func.count(
                MonitoringResult.id
            ).label("total_checks"),

            func.sum(
                case(
                    (MonitoringResult.is_success.is_(True), 1),
                    else_=0
                )
            ).label("successful_checks"),

            func.avg(
                case(
                    (
                        MonitoringResult.is_success.is_(True),
                        MonitoringResult.response_time_ms
                    ),
                    else_=None
                )
            ).label("avg_response_time"),

            func.min(
                case(
                    (
                        MonitoringResult.is_success.is_(True),
                        MonitoringResult.response_time_ms
                    ),
                    else_=None
                )
            ).label("min_response_time"),

            func.max(
                case(
                    (
                        MonitoringResult.is_success.is_(True),
                        MonitoringResult.response_time_ms
                    ),
                    else_=None
                )
            ).label("max_response_time")

        )
        .filter(MonitoringResult.monitor_id == monitor_id)
        .one()
    )

    total_checks = stats.total_checks or 0

    successful_checks = stats.successful_checks or 0

    failed_checks = total_checks - successful_checks

    if total_checks > 0:

        uptime = (successful_checks / total_checks) * 100

    else:

        uptime = 0.0

    return {

        "monitor_id": monitor_id,

        "total_checks": total_checks,

        "successful_checks": successful_checks,

        "failed_checks": failed_checks,

        "uptime_percentage": round(uptime, 2),

        "avg_response_time_ms": (
            round(float(stats.avg_response_time), 2)
            if stats.avg_response_time is not None
            else None
        ),

        "min_response_time_ms": (
            float(stats.min_response_time)
            if stats.min_response_time is not None
            else None
        ),

        "max_response_time_ms": (
            float(stats.max_response_time)
            if stats.max_response_time is not None
            else None
        )

    }