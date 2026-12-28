import logging
import time
from pathlib import Path

from app.database import SessionLocal
from app.services.notification_service import send_due_notifications

# Register all SQLAlchemy models before database operations
from app.models.user1 import User
from app.models.monitor1 import Monitor
from app.models.monitoring_result1 import MonitoringResult
from app.models.incident1 import Incident
from app.models.alert_rule1 import AlertRule
from app.models.alert_event1 import AlertEvent
from app.models.notification1 import NotificationDelivery


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)

POLL_INTERVAL = 10
BATCH_SIZE = 10
HEARTBEAT_PATH = Path("/tmp/traceforge-notification-worker.heartbeat")


def run_worker():

    logger.info("TraceForge Notification Worker started.")

    while True:

        db = SessionLocal()

        try:
            processed = send_due_notifications(
                db,
                batch_size=BATCH_SIZE
            )

            HEARTBEAT_PATH.touch()

            if processed:
                logger.info(
                    "Processed %s notification(s).",
                    processed
                )

        except Exception:
            db.rollback()
            logger.exception("Notification worker error.")

        finally:
            db.close()

        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    try:
        run_worker()

    except KeyboardInterrupt:
        logger.info("TraceForge Notification Worker stopped.")