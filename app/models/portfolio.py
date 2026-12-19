from app.extensions import db
from app.models.mixins import OrderVisibilityMixin, SoftDeleteMixin, TimestampMixin


class ProjectCategory(TimestampMixin, OrderVisibilityMixin, db.Model):
    __tablename__ = "project_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    slug = db.Column(db.String(140), unique=True, nullable=False, index=True)
    description = db.Column(db.String(400), nullable=True)

    projects = db.relationship("Project", back_populates="category", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<ProjectCategory {self.slug}>"


class Project(TimestampMixin, SoftDeleteMixin, OrderVisibilityMixin, db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(
        db.Integer,
        db.ForeignKey("project_categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    title = db.Column(db.String(180), nullable=False, index=True)
    slug = db.Column(db.String(200), unique=True, nullable=False, index=True)
    client_name = db.Column(db.String(150), nullable=True)
    show_client_name = db.Column(db.Boolean, default=True, server_default="true", nullable=False)
    summary = db.Column(db.String(500), nullable=False)
    overview = db.Column(db.Text, nullable=True)
    problem = db.Column(db.Text, nullable=True)
    solution = db.Column(db.Text, nullable=True)
    technologies = db.Column(db.String(400), nullable=True)  # legacy comma-separated fallback
    project_type = db.Column(db.String(100), nullable=True)
    development_duration = db.Column(db.String(100), nullable=True)
    supported_platforms = db.Column(db.String(200), nullable=True)
    project_url = db.Column(db.String(400), nullable=True)
    thumbnail_image = db.Column(db.String(300), nullable=True)
    cover_image = db.Column(db.String(300), nullable=True)
    status = db.Column(db.String(40), default="completed", nullable=False, index=True)
    # completed | in_progress | maintenance
    completion_date = db.Column(db.Date, nullable=True)
    is_featured = db.Column(db.Boolean, default=False, nullable=False, index=True)
    is_published = db.Column(db.Boolean, default=True, nullable=False, index=True)
    is_demo = db.Column(db.Boolean, default=False, nullable=False)

    meta_title = db.Column(db.String(180), nullable=True)
    meta_description = db.Column(db.String(320), nullable=True)

    category = db.relationship("ProjectCategory", back_populates="projects")
    images = db.relationship(
        "ProjectImage",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="ProjectImage.display_order, ProjectImage.id",
    )
    feature_items = db.relationship(
        "ProjectFeature",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="ProjectFeature.display_order, ProjectFeature.id",
    )
    technology_items = db.relationship(
        "ProjectTechnology",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="ProjectTechnology.display_order, ProjectTechnology.id",
    )

    @property
    def display_thumbnail(self) -> str:
        return self.thumbnail_image or self.cover_image or "images/demo-project-1.svg"

    @property
    def display_cover(self) -> str:
        return self.cover_image or self.thumbnail_image or "images/demo-project-1.svg"

    @property
    def solutions(self) -> list["ProjectFeature"]:
        return [item for item in self.feature_items if item.item_type == "solution"]

    @property
    def features(self) -> list["ProjectFeature"]:
        return [item for item in self.feature_items if item.item_type == "feature"]

    @property
    def tech_list(self) -> list[str]:
        if self.technology_items:
            return [t.name for t in self.technology_items]
        if not self.technologies:
            return []
        return [t.strip() for t in self.technologies.split(",") if t.strip()]

    @property
    def status_label(self) -> str:
        return {
            "completed": "مكتمل",
            "in_progress": "قيد التنفيذ",
            "maintenance": "صيانة وتطوير",
        }.get(self.status, self.status)

    def __repr__(self) -> str:
        return f"<Project {self.slug}>"


class ProjectImage(TimestampMixin, db.Model):
    __tablename__ = "project_images"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(
        db.Integer,
        db.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_path = db.Column(db.String(300), nullable=False)
    thumb_path = db.Column(db.String(300), nullable=True)
    title = db.Column(db.String(160), nullable=True)
    caption = db.Column(db.String(220), nullable=True)
    device_type = db.Column(db.String(20), default="desktop", server_default="desktop", nullable=False)
    # desktop | mobile | tablet
    display_order = db.Column(db.Integer, default=0, nullable=False)

    project = db.relationship("Project", back_populates="images")


class ProjectFeature(db.Model):
    __tablename__ = "project_features"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(
        db.Integer,
        db.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    item_type = db.Column(db.String(20), default="feature", server_default="feature", nullable=False, index=True)
    # feature | solution
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.String(500), nullable=True)
    icon = db.Column(db.String(60), default="check-circle-2", server_default="check-circle-2", nullable=True)
    display_order = db.Column(db.Integer, default=0, nullable=False)

    project = db.relationship("Project", back_populates="feature_items")


class ProjectTechnology(db.Model):
    __tablename__ = "project_technologies"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(
        db.Integer,
        db.ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(60), nullable=True)
    display_order = db.Column(db.Integer, default=0, nullable=False)

    project = db.relationship("Project", back_populates="technology_items")


class Service(TimestampMixin, SoftDeleteMixin, OrderVisibilityMixin, db.Model):
    __tablename__ = "services"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    slug = db.Column(db.String(180), unique=True, nullable=False, index=True)
    short_description = db.Column(db.String(400), nullable=False)
    full_description = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(60), default="code-2", nullable=True)
    cover_image = db.Column(db.String(300), nullable=True)
    is_featured = db.Column(db.Boolean, default=False, nullable=False, index=True)
    is_demo = db.Column(db.Boolean, default=False, nullable=False)

    meta_title = db.Column(db.String(180), nullable=True)
    meta_description = db.Column(db.String(320), nullable=True)

    features = db.relationship(
        "ServiceFeature",
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceFeature.display_order",
    )

    def __repr__(self) -> str:
        return f"<Service {self.slug}>"


class ServiceFeature(db.Model):
    __tablename__ = "service_features"

    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(
        db.Integer,
        db.ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.String(400), nullable=True)
    display_order = db.Column(db.Integer, default=0, nullable=False)

    service = db.relationship("Service", back_populates="features")
