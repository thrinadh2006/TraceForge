import os

from app.services.notification_service import send_email

recipient = os.getenv("TEST_EMAIL_RECIPIENT")
if not recipient:
    raise RuntimeError("Set TEST_EMAIL_RECIPIENT before running this SMTP test")

send_email(
    recipient_email=recipient,
    subject="TraceForge SMTP Test",
    body="This is a test email from TraceForge.",
)