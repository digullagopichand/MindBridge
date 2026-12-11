from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from app.models import AuditLog


def record_audit_log(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    university_id: Optional[int] = None,
    actor_user_id: Optional[int] = None,
    actor_role: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    ip_address: Optional[str] = None,
) -> AuditLog:
    """
    Record an audit event. Never store private chat or confidential counselling note text in metadata.
    """
    entry = AuditLog(
        university_id=university_id,
        actor_user_id=actor_user_id,
        actor_role=actor_role,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        metadata_json=metadata,
        ip_address=ip_address,
    )
    db.add(entry)
    db.flush()
    return entry
