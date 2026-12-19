from app.extensions import db
from app.models.mixins import OrderVisibilityMixin, SoftDeleteMixin, TimestampMixin


class ProductCategory(TimestampMixin, OrderVisibilityMixin, db.Model):
    __tablename__ = "product_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(140), unique=True, nullable=False, index=True)
    description = db.Column(db.String(400), nullable=True)
    icon = db.Column(db.String(60), default="box", nullable=True)

    products = db.relationship("Product", back_populates="category", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<ProductCategory {self.slug}>"


class Product(TimestampMixin, SoftDeleteMixin, OrderVisibilityMixin, db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("product_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    name = db.Column(db.String(180), nullable=False, index=True)
    slug = db.Column(db.String(200), unique=True, nullable=False, index=True)
    tagline = db.Column(db.String(220), nullable=True)
    short_description = db.Column(db.String(500), nullable=False)
    full_description = db.Column(db.Text, nullable=True)
    requirements = db.Column(db.Text, nullable=True)
    cover_image = db.Column(db.String(300), nullable=True)
    video_url = db.Column(db.String(400), nullable=True)
    demo_url = db.Column(db.String(400), nullable=True)
    license_type = db.Column(db.String(100), default="ترخيص تجاري سنوي / مدى الحياة", nullable=True)
    price = db.Column(db.Numeric(12, 2), nullable=True)
    currency = db.Column(db.String(10), default="USD", nullable=False)
    price_label = db.Column(db.String(100), nullable=True)
    availability = db.Column(db.String(30), default="available", nullable=False, index=True)
    # available | coming_soon | custom_order | discontinued
    version = db.Column(db.String(40), nullable=True)
    is_featured = db.Column(db.Boolean, default=False, nullable=False, index=True)
    is_published = db.Column(db.Boolean, default=True, nullable=False, index=True)
    is_demo = db.Column(db.Boolean, default=False, nullable=False)
    has_trial = db.Column(db.Boolean, default=True, nullable=False)
    views_count = db.Column(db.Integer, default=0, nullable=False)

    # SEO
    meta_title = db.Column(db.String(180), nullable=True)
    meta_description = db.Column(db.String(320), nullable=True)

    category = db.relationship("ProductCategory", back_populates="products")
    images = db.relationship(
        "ProductImage",
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductImage.display_order",
    )
    features = db.relationship(
        "ProductFeature",
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductFeature.display_order",
    )
    technologies = db.relationship(
        "ProductTechnology",
        back_populates="product",
        cascade="all, delete-orphan",
        order_by="ProductTechnology.display_order",
    )
    inquiries = db.relationship("Inquiry", back_populates="product", lazy="dynamic")

    @property
    def availability_label(self) -> str:
        labels = {
            "available": "متوفر الآن",
            "coming_soon": "قريباً",
            "custom_order": "حسب الطلب",
            "discontinued": "غير متاح",
        }
        return labels.get(self.availability, self.availability)

    @property
    def formatted_price(self) -> str:
        if self.price_label:
            return self.price_label
        if self.price is not None:
            return f"{self.price:,.0f} {self.currency}"
        return "حسب المواصفات"

    def __repr__(self) -> str:
        return f"<Product {self.slug}>"


class ProductImage(TimestampMixin, db.Model):
    __tablename__ = "product_images"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_path = db.Column(db.String(300), nullable=False)
    thumb_path = db.Column(db.String(300), nullable=True)
    caption = db.Column(db.String(220), nullable=True)
    display_order = db.Column(db.Integer, default=0, nullable=False)

    product = db.relationship("Product", back_populates="images")


class ProductFeature(db.Model):
    __tablename__ = "product_features"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.String(500), nullable=True)
    icon = db.Column(db.String(60), default="check-circle", nullable=True)
    display_order = db.Column(db.Integer, default=0, nullable=False)

    product = db.relationship("Product", back_populates="features")


class ProductTechnology(db.Model):
    __tablename__ = "product_technologies"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(60), nullable=True)
    display_order = db.Column(db.Integer, default=0, nullable=False)

    product = db.relationship("Product", back_populates="technologies")
