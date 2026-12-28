import json
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit_log1 import AuditLog
from app.models.user1 import User


SENSITIVE_DETAIL_KEYS = {
    "password",
    "hashed_password",
    "token",
    "access_token",
    "secret",
    "smtp_password",
    "authorization",
}


def _safe_details(details: dict[str, Any] | None) -> str | None:
    if not details:
        return None
    filtered = {
        key: value
        for key, value in details.items()
        if key.lower() not in SENSITIVE_DETAIL_KEYS
    }
    return json.dumps(filtered, default=str, sort_keys=True)


def record_audit(
    db: Session,
    *,
    actor: User | None,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> AuditLog:
    """Append an application audit record; no update/delete API is exposed."""
    entry = AuditLog(
        actor_user_id=actor.id if actor else None,
        actor_email=actor.email if actor else None,
        action=action[:80],
        resource_type=resource_type[:80],
        resource_id=resource_id,
        metadata_json=_safe_details(details),
        request_id=request_id,
    )
    db.add(entry)
    return entry
