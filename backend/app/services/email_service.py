from email.message import EmailMessage
import logging
import smtplib
from app.config import get_settings

logger = logging.getLogger("mindbridge.email")


def send_email_notification(to_email: str, subject: str, body: str) -> bool:
    """
    Send SMTP email if configured via environment variables.
    Never fails the main API transaction if SMTP is disabled or unavailable.
    """
    settings = get_settings()
    if not settings.SMTP_ENABLED or not settings.SMTP_HOST or not to_email:
        return False

    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.SMTP_FROM_EMAIL
        msg["To"] = to_email
        msg.set_content(body)

        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=8) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception as exc:
        logger.warning("SMTP dispatch skipped/failed: %s", exc)
        return False
