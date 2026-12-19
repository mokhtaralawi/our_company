from app.extensions import db
from app.models.mixins import OrderVisibilityMixin, TimestampMixin, utcnow


class Testimonial(TimestampMixin, OrderVisibilityMixin, db.Model):
    __tablename__ = "testimonials"

    id = db.Column(db.Integer, primary_key=True)
    client_name = db.Column(db.String(140), nullable=False)
    client_role = db.Column(db.String(140), nullable=True)
    company_name = db.Column(db.String(160), nullable=True)
    content = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, default=5, nullable=False)
    avatar_path = db.Column(db.String(300), nullable=True)
    is_demo = db.Column(db.Boolean, default=False, nullable=False)

    __table_args__ = (
        db.CheckConstraint("rating >= 1 AND rating <= 5", name="ck_testimonial_rating_range"),
    )

    def __repr__(self) -> str:
        return f"<Testimonial {self.client_name}>"


class FaqCategory(TimestampMixin, OrderVisibilityMixin, db.Model):
    __tablename__ = "faq_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(140), unique=True, nullable=False, index=True)

    faqs = db.relationship("Faq", back_populates="category", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<FaqCategory {self.slug}>"


class Faq(TimestampMixin, OrderVisibilityMixin, db.Model):
    __tablename__ = "faqs"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("faq_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    question = db.Column(db.String(300), nullable=False)
    answer = db.Column(db.Text, nullable=False)
    is_featured = db.Column(db.Boolean, default=False, nullable=False)
    is_demo = db.Column(db.Boolean, default=False, nullable=False)

    category = db.relationship("FaqCategory", back_populates="faqs")
    product = db.relationship("Product", backref=db.backref("faqs", lazy="dynamic"))

    def __repr__(self) -> str:
        return f"<Faq {self.id}>"


class SiteSetting(TimestampMixin, db.Model):
    __tablename__ = "site_settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(120), unique=True, nullable=False, index=True)
    value = db.Column(db.Text, nullable=True)
    group_name = db.Column(db.String(60), default="general", nullable=False, index=True)
    label = db.Column(db.String(160), nullable=True)
    value_type = db.Column(db.String(30), default="text", nullable=False)  # text | textarea | url | bool | image

    def __repr__(self) -> str:
        return f"<SiteSetting {self.key}>"


class SocialLink(TimestampMixin, OrderVisibilityMixin, db.Model):
    __tablename__ = "social_links"

    id = db.Column(db.Integer, primary_key=True)
    platform = db.Column(db.String(60), nullable=False)
    label = db.Column(db.String(100), nullable=False)
    url = db.Column(db.String(400), nullable=False)
    icon = db.Column(db.String(60), default="globe", nullable=False)

    def __repr__(self) -> str:
        return f"<SocialLink {self.platform}>"


class Media(TimestampMixin, db.Model):
    __tablename__ = "media"

    id = db.Column(db.Integer, primary_key=True)
    original_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(255), unique=True, nullable=False)
    file_path = db.Column(db.String(350), nullable=False)
    thumb_path = db.Column(db.String(350), nullable=True)
    folder = db.Column(db.String(60), default="general", nullable=False, index=True)
    mime_type = db.Column(db.String(100), nullable=True)
    file_size = db.Column(db.Integer, nullable=False, default=0)
    width = db.Column(db.Integer, nullable=True)
    height = db.Column(db.Integer, nullable=True)
    alt_text = db.Column(db.String(255), nullable=True)
    uploaded_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    uploaded_by = db.relationship("User")

    def __repr__(self) -> str:
        return f"<Media {self.stored_name}>"


class PageVisit(db.Model):
    __tablename__ = "page_visits"

    id = db.Column(db.Integer, primary_key=True)
    path = db.Column(db.String(255), nullable=False, index=True)
    referrer = db.Column(db.String(400), nullable=True)
    user_agent = db.Column(db.String(300), nullable=True)
    ip_hash = db.Column(db.String(64), nullable=True)
    visited_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False, index=True)
