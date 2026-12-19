from flask import has_request_context, request
from flask_login import current_user
from app.extensions import db
from app.models.user import ActivityLog


def log_activity(
    action: str,
    description: str,
    entity_type: str | None = None,
    entity_id: int | None = None,
    user_id: int | None = None,
    commit: bool = False,
) -> ActivityLog:
    """Record an administrative or security event in activity_logs."""
    ip_addr = None
    ua = None
    if has_request_context():
        ip_addr = request.headers.get("X-Forwarded-For", request.remote_addr or "")
        if "," in ip_addr:
            ip_addr = ip_addr.split(",")[0].strip()
        ua = (request.user_agent.string or "")[:300]
        if user_id is None and current_user and current_user.is_authenticated:
            user_id = current_user.id

    entry = ActivityLog(
        user_id=user_id,
        action=action[:80],
        entity_type=entity_type[:60] if entity_type else None,
        entity_id=entity_id,
        description=description[:500],
        ip_address=ip_addr[:64] if ip_addr else None,
        user_agent=ua,
    )
    db.session.add(entry)
    if commit:
        db.session.commit()
    return entry
