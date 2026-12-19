import re
import uuid
from datetime import datetime, timezone
from app.extensions import db


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def make_slug(text: str, fallback_prefix: str = "item") -> str:
    """Create a clean, URL-safe slug preserving Arabic letters or ASCII."""
    if not text:
        return f"{fallback_prefix}-{uuid.uuid4().hex[:6]}"
    cleaned = text.strip().lower()
    # Keep word chars (including Arabic Unicode range), digits, spaces, and hyphens
    cleaned = re.sub(r"[^\w\s\u0600-\u06FF-]", "", cleaned)
    cleaned = re.sub(r"[\s_]+", "-", cleaned)
    cleaned = re.sub(r"-+", "-", cleaned).strip("-")
    if not cleaned:
        return f"{fallback_prefix}-{uuid.uuid4().hex[:6]}"
    return cleaned[:160]


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )


class SoftDeleteMixin:
    is_deleted = db.Column(db.Boolean, default=False, nullable=False, index=True)
    deleted_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = utcnow()


class OrderVisibilityMixin:
    display_order = db.Column(db.Integer, default=0, nullable=False, index=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False, index=True)
