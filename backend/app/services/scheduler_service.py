import logging

from apscheduler.schedulers.background import BackgroundScheduler

from apscheduler.executors.pool import ThreadPoolExecutor

from apscheduler.events import (
    EVENT_JOB_ERROR,
    EVENT_JOB_EXECUTED,
    EVENT_JOB_MISSED
)

from apscheduler.jobstores.base import JobLookupError

from app.database import SessionLocal

from app.models.monitor1 import Monitor

from app.services.monitoring_engine import run_monitor_check


logger = logging.getLogger(__name__)


MAX_CONCURRENT_WORKERS = 10

DEFAULT_MISFIRE_GRACE_TIME = 30


executors = {
    "default": ThreadPoolExecutor(
        max_workers=MAX_CONCURRENT_WORKERS
    )
}


job_defaults = {
    "coalesce": True,
    "max_instances": 1,
    "misfire_grace_time": DEFAULT_MISFIRE_GRACE_TIME
}


scheduler = BackgroundScheduler(
    executors=executors,
    job_defaults=job_defaults,
    timezone="UTC"
)


# SCHEDULER EVENT HANDLER
def handle_scheduler_event(event):

    if event.code == EVENT_JOB_EXECUTED:

        logger.info(
            "Monitoring job completed: %s",
            event.job_id
        )

    elif event.code == EVENT_JOB_ERROR:

        logger.error(
            "Monitoring job failed: %s",
            event.job_id,
            exc_info=(
                type(event.exception),
                event.exception,
                event.exception.__traceback__
            )
        )

    elif event.code == EVENT_JOB_MISSED:

        logger.warning(
            "Monitoring job missed: %s",
            event.job_id
        )


scheduler.add_listener(
    handle_scheduler_event,
    EVENT_JOB_EXECUTED
    | EVENT_JOB_ERROR
    | EVENT_JOB_MISSED
)


# EXECUTE MONITOR CHECK
def execute_monitor_check(monitor_id: str):

    db = SessionLocal()

    try:

        monitor = (
            db.query(Monitor)
            .filter(Monitor.id == monitor_id)
            .first()
        )

        if not monitor:

            logger.warning(
                "Monitor not found: %s",
                monitor_id
            )

            return

        # DO NOT RUN PAUSED MONITORS
        if not monitor.enabled:

            logger.info(
                "Monitor %s is paused. Skipping check.",
                monitor_id
            )

            return

        logger.info(
            "Executing scheduled check: %s",
            monitor_id
        )

        result = run_monitor_check(
            db,
            monitor_id
        )

        if result is None:

            logger.warning(
                "Monitoring returned no result: %s",
                monitor_id
            )

            return

        logger.info(
            "Monitoring completed: %s",
            monitor_id
        )

    except Exception:

        logger.exception(
            "Scheduled monitoring failed: %s",
            monitor_id
        )

        raise

    finally:

        db.close()


# SCHEDULE MONITOR
def schedule_monitor(
    monitor_id: str,
    interval_seconds: int
):

    job_id = f"monitor_{monitor_id}"

    db = SessionLocal()

    try:

        monitor = (
            db.query(Monitor)
            .filter(Monitor.id == monitor_id)
            .first()
        )

        if not monitor:

            logger.warning(
                "Cannot schedule missing monitor: %s",
                monitor_id
            )

            return

        # REMOVE JOB IF MONITOR IS PAUSED
        if not monitor.enabled:

            remove_monitor_schedule(monitor_id)

            logger.info(
                "Monitor %s is paused. Scheduling disabled.",
                monitor_id
            )

            return

        interval_seconds = monitor.interval_seconds

        scheduler.add_job(
            func=execute_monitor_check,
            trigger="interval",
            seconds=interval_seconds,
            args=[monitor_id],
            id=job_id,
            replace_existing=True,
            max_instances=1,
            coalesce=True,
            misfire_grace_time=DEFAULT_MISFIRE_GRACE_TIME
        )

        logger.info(
            "Scheduled monitor %s every %s seconds",
            monitor_id,
            interval_seconds
        )

    except Exception:

        logger.exception(
            "Failed to schedule monitor %s",
            monitor_id
        )

        raise

    finally:

        db.close()


# REMOVE MONITOR SCHEDULE
def remove_monitor_schedule(monitor_id: str):

    job_id = f"monitor_{monitor_id}"

    try:

        scheduler.remove_job(job_id)

        logger.info(
            "Removed monitoring job: %s",
            job_id
        )

    except JobLookupError:

        logger.info("Monitoring job does not exist: %s", job_id)
    except Exception:

        logger.exception("Failed to remove monitoring job: %s", job_id)
        raise


# LOAD EXISTING MONITORS
def load_existing_monitors():

    db = SessionLocal()

    try:

        monitors = (
            db.query(Monitor)
            .filter(Monitor.enabled.is_(True))
            .all()
        )

        for monitor in monitors:

            schedule_monitor(
                monitor.id,
                monitor.interval_seconds
            )

        logger.info(
            "Loaded %s active monitoring jobs",
            len(monitors)
        )

    except Exception:

        logger.exception(
            "Failed to load existing monitors"
        )

        raise

    finally:

        db.close()


# START SCHEDULER
def start_scheduler():

    if scheduler.running:

        logger.warning(
            "Scheduler is already running"
        )

        return

    scheduler.start()

    logger.info(
        "TraceForge scheduler started with %s workers",
        MAX_CONCURRENT_WORKERS
    )

    try:

        load_existing_monitors()

    except Exception:

        logger.exception(
            "Scheduler initialization failed"
        )

        scheduler.shutdown(wait=False)

        raise


# STOP SCHEDULER
def stop_scheduler():

    if not scheduler.running:
        return

    logger.info(
        "Stopping TraceForge scheduler"
    )

    scheduler.shutdown(wait=True)

    logger.info(
        "TraceForge scheduler stopped"
    )