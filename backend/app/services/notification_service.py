from typing import Optional
from sqlalchemy.orm import Session
from app.models import Notification, User
from app.services.email_service import send_email_notification


def create_notification(
    db: Session,
    university_id: int,
    user_id: int,
    title: str,
    message: str,
    notification_type: str = "INFO",
    related_entity_type: Optional[str] = None,
    related_entity_id: Optional[int] = None,
    send_email: bool = True,
) -> Notification:
    email_sent = False
    if send_email:
        recipient = db.query(User).filter(User.id == user_id).first()
        if recipient and recipient.email:
            email_sent = send_email_notification(
                recipient.email,
                f"[MindBridge] {title}",
                message,
            )

    notif = Notification(
        university_id=university_id,
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        related_entity_type=related_entity_type,
        related_entity_id=related_entity_id,
        email_dispatched=email_sent,
    )
    db.add(notif)
    db.flush()
    return notif
