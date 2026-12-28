import logging
import os
import smtplib
from datetime import timedelta
from email.message import EmailMessage

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.core.time_utils import utc_now_naive
from app.models.notification1 import NotificationDelivery


logger = logging.getLogger(__name__)

RETRY_DELAYS = [30, 120, 300, 900]
PROCESSING_LEASE_SECONDS = 600


def smtp_configuration_error() -> str | None:
    """Return a safe configuration error without exposing any SMTP values."""
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    sender_email = os.getenv("SMTP_FROM_EMAIL", "").strip()
    smtp_mode = os.getenv("SMTP_MODE", "starttls").strip().lower()
    smtp_username = os.getenv("SMTP_USERNAME", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "")

    if not smtp_host or not sender_email:
        return "SMTP host and sender address must be configured."
    if smtp_mode not in ("starttls", "ssl"):
        return "SMTP_MODE must be either 'starttls' or 'ssl'."
    if bool(smtp_username) != bool(smtp_password):
        return "SMTP username and password must be configured together."
    try:
        port = int(os.getenv("SMTP_PORT", "587"))
    except ValueError:
        return "SMTP_PORT must be a valid TCP port."
    if not 1 <= port <= 65535:
        return "SMTP_PORT must be a valid TCP port."
    return None


def queue_notification(
    db: Session,
    user_id: str,
    alert_event_id: str,
    recipient_email: str,
    notification_type: str,
    subject: str,
    message: str,
):
    """Store one notification per event/type for asynchronous delivery."""
    if not recipient_email:
        return None

    existing = (
        db.query(NotificationDelivery)
        .filter(
            NotificationDelivery.alert_event_id == alert_event_id,
            NotificationDelivery.notification_type == notification_type,
        )
        .first()
    )
    if existing:
        return existing

    notification = NotificationDelivery(
        user_id=user_id,
        alert_event_id=alert_event_id,
        recipient_email=recipient_email,
        notification_type=notification_type,
        subject=subject,
        message=message,
        status="pending",
        attempts=0,
        max_attempts=5,
        next_attempt_at=utc_now_naive(),
    )
    db.add(notification)
    db.flush()
    return notification


def send_email(recipient_email: str, subject: str, body: str) -> None:
    """Send email through the configured TLS-protected SMTP transport."""
    configuration_error = smtp_configuration_error()
    if configuration_error:
        raise RuntimeError(configuration_error)

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_username = os.getenv("SMTP_USERNAME", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "")
    sender_email = os.getenv("SMTP_FROM_EMAIL", "").strip()
    smtp_mode = os.getenv("SMTP_MODE", "starttls").strip().lower()

    email = EmailMessage()
    email["Subject"] = subject
    email["From"] = sender_email
    email["To"] = recipient_email
    email.set_content(body)

    smtp_class = smtplib.SMTP_SSL if smtp_mode == "ssl" else smtplib.SMTP
    with smtp_class(smtp_host, smtp_port, timeout=20) as server:
        server.ehlo()
        if smtp_mode == "starttls":
            server.starttls()
            server.ehlo()
        if smtp_username and smtp_password:
            server.login(smtp_username, smtp_password)
        server.send_message(email)


def _safe_smtp_error(error: Exception) -> str:
    if isinstance(error, smtplib.SMTPAuthenticationError):
        return "SMTP authentication failed."
    if isinstance(error, smtplib.SMTPResponseException):
        return f"SMTP server rejected the message (code {error.smtp_code})."
    if isinstance(error, (smtplib.SMTPException, OSError, TimeoutError)):
        return "SMTP connection or delivery failed."
    return "Email delivery failed."


def send_due_notifications(db: Session, batch_size: int = 10) -> int:
    """Claim due rows, deliver outside the selection transaction, and record outcomes.

    Delivery is at-least-once: a process crash after SMTP accepts a message but
    before its sent status commits can cause a later lease recovery to retry it.
    """
    configuration_error = smtp_configuration_error()
    if configuration_error:
        logger.warning("Notification delivery paused: %s", configuration_error)
        return 0

    now = utc_now_naive()
    notifications = (
        db.query(NotificationDelivery)
        .filter(
            or_(
                and_(
                    NotificationDelivery.status == "pending",
                    NotificationDelivery.next_attempt_at <= now,
                ),
                and_(
                    NotificationDelivery.status == "processing",
                    NotificationDelivery.next_attempt_at <= now,
                ),
            )
        )
        .order_by(NotificationDelivery.created_at.asc())
        .limit(batch_size)
        .with_for_update(skip_locked=True)
        .all()
    )
    if not notifications:
        return 0

    lease_until = now + timedelta(seconds=PROCESSING_LEASE_SECONDS)
    for notification in notifications:
        notification.status = "processing"
        notification.next_attempt_at = lease_until
        notification.attempts += 1
    db.commit()

    processed = 0
    for notification in notifications:
        try:
            send_email(
                recipient_email=notification.recipient_email,
                subject=notification.subject,
                body=notification.message,
            )
            notification.status = "sent"
            notification.sent_at = utc_now_naive()
            notification.last_error = None
            logger.info("Notification delivered: %s", notification.id)
        except Exception as error:
            notification.last_error = _safe_smtp_error(error)
            logger.warning(
                "Notification delivery failed for %s (%s)",
                notification.id,
                type(error).__name__,
            )
            if notification.attempts >= notification.max_attempts:
                notification.status = "failed"
            else:
                delay = RETRY_DELAYS[
                    min(notification.attempts - 1, len(RETRY_DELAYS) - 1)
                ]
                notification.status = "pending"
                notification.next_attempt_at = utc_now_naive() + timedelta(
                    seconds=delay
                )

        processed += 1
        try:
            db.commit()
        except Exception:
            db.rollback()
            logger.exception("Unable to persist notification delivery state.")

    return processed
