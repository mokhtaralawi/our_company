from app.extensions import db
from app.models.mixins import TimestampMixin, utcnow


INQUIRY_TYPES = {
    "purchase": "طلب شراء منتج",
    "demo": "طلب عرض تجريبي",
    "custom_project": "طلب مشروع مخصص",
    "general": "استفسار عام",
}

INQUIRY_STATUSES = {
    "new": "جديد",
    "reviewing": "قيد المراجعة",
    "contacted": "تم التواصل",
    "in_progress": "قيد التنفيذ",
    "completed": "مكتمل",
    "rejected": "مرفوض",
}


class Inquiry(TimestampMixin, db.Model):
    __tablename__ = "inquiries"

    id = db.Column(db.Integer, primary_key=True)
    reference_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(140), nullable=False, index=True)
    phone = db.Column(db.String(40), nullable=False)
    email = db.Column(db.String(180), nullable=True, index=True)
    company_name = db.Column(db.String(160), nullable=True)
    inquiry_type = db.Column(db.String(30), default="general", nullable=False, index=True)
    status = db.Column(db.String(30), default="new", nullable=False, index=True)
    subject = db.Column(db.String(200), nullable=True)
    message = db.Column(db.Text, nullable=False)
    budget_range = db.Column(db.String(100), nullable=True)
    timeline = db.Column(db.String(100), nullable=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_page = db.Column(db.String(200), nullable=True)
    ip_address = db.Column(db.String(64), nullable=True)
    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)

    product = db.relationship("Product", back_populates="inquiries")
    notes = db.relationship(
        "InquiryNote",
        back_populates="inquiry",
        cascade="all, delete-orphan",
        order_by="InquiryNote.created_at.desc()",
    )

    @property
    def type_label(self) -> str:
        return INQUIRY_TYPES.get(self.inquiry_type, self.inquiry_type)

    @property
    def status_label(self) -> str:
        return INQUIRY_STATUSES.get(self.status, self.status)

    def __repr__(self) -> str:
        return f"<Inquiry {self.reference_code} {self.status}>"


class InquiryNote(db.Model):
    __tablename__ = "inquiry_notes"

    id = db.Column(db.Integer, primary_key=True)
    inquiry_id = db.Column(
        db.Integer,
        db.ForeignKey("inquiries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    inquiry = db.relationship("Inquiry", back_populates="notes")
    author = db.relationship("User")
