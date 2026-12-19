import uuid
from datetime import datetime, timedelta, timezone
from flask import Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
from flask_login import current_user, login_required
from sqlalchemy import func, or_
from app.auth.decorators import admin_access_required, permission_required
from app.extensions import db
from app.forms.admin import (
    CategoryForm,
    FaqForm,
    InquiryNoteForm,
    InquiryStatusForm,
    ProductForm,
    ProjectForm,
    RoleForm,
    ServiceForm,
    SocialLinkForm,
    TestimonialForm,
    UserForm,
)
from app.models import (
    INQUIRY_STATUSES,
    INQUIRY_TYPES,
    ActivityLog,
    Faq,
    FaqCategory,
    Inquiry,
    InquiryNote,
    Media,
    PageVisit,
    Permission,
    Product,
    ProductCategory,
    ProductFeature,
    ProductImage,
    ProductTechnology,
    Project,
    ProjectCategory,
    ProjectFeature,
    ProjectImage,
    ProjectTechnology,
    Role,
    Service,
    ServiceFeature,
    SiteSetting,
    SocialLink,
    Testimonial,
    User,
    make_slug,
)
from app.services.audit import log_activity
from app.services.media import MediaUploadError, delete_media_files, save_uploaded_image
from app.services.pdf_quote import build_inquiry_quote_pdf
from app.services.settings import DEFAULT_SETTINGS, get_settings_dict, set_setting

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _unique_slug(model, base_text: str, current_id: int | None = None, prefix: str = "item") -> str:
    base = make_slug(base_text, fallback_prefix=prefix)
    slug = base
    counter = 1
    while True:
        q = model.query.filter_by(slug=slug)
        if current_id is not None:
            q = q.filter(model.id != current_id)
        if not q.first():
            return slug
        slug = f"{base}-{counter}"
        counter += 1


def _sync_product_features_and_techs(product: Product, features_text: str, techs_text: str):
    product.features.clear()
    for idx, line in enumerate((features_text or "").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if "|" in line:
            title, desc = line.split("|", 1)
        else:
            title, desc = line, ""
        product.features.append(
            ProductFeature(title=title.strip()[:160], description=desc.strip()[:500] or None, display_order=idx)
        )

    product.technologies.clear()
    for idx, item in enumerate((techs_text or "").split(","), 1):
        name = item.strip()
        if name:
            product.technologies.append(ProductTechnology(name=name[:80], display_order=idx))


def _sync_service_features(service: Service, features_text: str):
    service.features.clear()
    for idx, line in enumerate((features_text or "").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if "|" in line:
            title, desc = line.split("|", 1)
        else:
            title, desc = line, ""
        service.features.append(
            ServiceFeature(title=title.strip()[:160], description=desc.strip()[:400] or None, display_order=idx)
        )


def _sync_project_items(project: Project, solutions_text: str, features_text: str, techs_text: str):
    project.feature_items.clear()
    for item_type, raw_text, default_icon in (
        ("solution", solutions_text, "lightbulb"),
        ("feature", features_text, "check-circle-2"),
    ):
        for idx, line in enumerate((raw_text or "").splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            parts = [p.strip() for p in line.split("|")]
            title = parts[0][:160]
            desc = parts[1][:500] if len(parts) > 1 and parts[1] else None
            icon = parts[2][:60] if len(parts) > 2 and parts[2] else default_icon
            project.feature_items.append(
                ProjectFeature(
                    item_type=item_type,
                    title=title,
                    description=desc,
                    icon=icon,
                    display_order=idx,
                )
            )

    project.technology_items.clear()
    cleaned_techs = []
    for idx, item in enumerate((techs_text or "").split(","), 1):
        name = item.strip()
        if name:
            cleaned_techs.append(name[:80])
            project.technology_items.append(ProjectTechnology(name=name[:80], display_order=idx))
    project.technologies = ", ".join(cleaned_techs) or None


# ------------------------------------------------------------------
# Dashboard Overview
# ------------------------------------------------------------------
@admin_bp.route("/")
@login_required
@admin_access_required
@permission_required("dashboard.view")
def dashboard():
    stats = {
        "products": Product.query.filter_by(is_deleted=False).count(),
        "projects": Project.query.filter_by(is_deleted=False).count(),
        "services": Service.query.filter_by(is_deleted=False).count(),
        "inquiries_total": Inquiry.query.count(),
        "inquiries_new": Inquiry.query.filter_by(status="new").count(),
        "inquiries_unread": Inquiry.query.filter_by(is_read=False).count(),
        "visits_30d": PageVisit.query.filter(
            PageVisit.visited_at >= datetime.now(timezone.utc) - timedelta(days=30)
        ).count(),
    }
    recent_inquiries = Inquiry.query.order_by(Inquiry.created_at.desc()).limit(6).all()
    recent_logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(6).all()

    # Chart.js: Inquiries by status
    status_rows = (
        db.session.query(Inquiry.status, func.count(Inquiry.id))
        .group_by(Inquiry.status)
        .all()
    )
    status_map = dict(status_rows)
    chart_status_labels = [INQUIRY_STATUSES[k] for k in INQUIRY_STATUSES]
    chart_status_values = [status_map.get(k, 0) for k in INQUIRY_STATUSES]

    # Chart.js: Inquiries by type
    type_rows = (
        db.session.query(Inquiry.inquiry_type, func.count(Inquiry.id))
        .group_by(Inquiry.inquiry_type)
        .all()
    )
    type_map = dict(type_rows)
    chart_type_labels = [INQUIRY_TYPES[k] for k in INQUIRY_TYPES]
    chart_type_values = [type_map.get(k, 0) for k in INQUIRY_TYPES]

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_inquiries=recent_inquiries,
        recent_logs=recent_logs,
        chart_status_labels=chart_status_labels,
        chart_status_values=chart_status_values,
        chart_type_labels=chart_type_labels,
        chart_type_values=chart_type_values,
    )


# ------------------------------------------------------------------
# Products Management
# ------------------------------------------------------------------
@admin_bp.route("/products")
@login_required
@permission_required("products.manage")
def products_list():
    q = (request.args.get("q") or "").strip()
    query = Product.query.filter_by(is_deleted=False)
    if q:
        query = query.filter(Product.name.ilike(f"%{q}%"))
    items = query.order_by(Product.display_order.asc(), Product.created_at.desc()).all()
    return render_template("admin/products_list.html", products=items, q=q)


@admin_bp.route("/products/new", methods=["GET", "POST"])
@login_required
@permission_required("products.manage")
def product_create():
    form = ProductForm()
    cats = ProductCategory.query.order_by(ProductCategory.display_order.asc(), ProductCategory.name.asc()).all()
    form.category_id.choices = [(0, "— بدون تصنيف —")] + [(c.id, c.name) for c in cats]

    if form.validate_on_submit():
        slug = _unique_slug(Product, form.slug.data or form.name.data, prefix="product")
        cover_path = None
        if form.cover_file.data and form.cover_file.data.filename:
            try:
                media = save_uploaded_image(form.cover_file.data, folder="products", alt_text=form.name.data, uploaded_by_id=current_user.id)
                cover_path = media.file_path
            except MediaUploadError as exc:
                flash(str(exc), "danger")
                return render_template("admin/product_form.html", form=form, product=None)

        product = Product(
            category_id=form.category_id.data or None,
            name=form.name.data.strip(),
            slug=slug,
            tagline=(form.tagline.data or "").strip() or None,
            short_description=form.short_description.data.strip(),
            full_description=(form.full_description.data or "").strip() or None,
            requirements=(form.requirements.data or "").strip() or None,
            license_type=(form.license_type.data or "").strip() or None,
            price=form.price.data,
            currency=form.currency.data,
            price_label=(form.price_label.data or "").strip() or None,
            availability=form.availability.data,
            version=(form.version.data or "").strip() or None,
            video_url=(form.video_url.data or "").strip() or None,
            demo_url=(form.demo_url.data or "").strip() or None,
            cover_image=cover_path,
            display_order=form.display_order.data or 0,
            is_featured=form.is_featured.data,
            is_published=form.is_published.data,
            has_trial=form.has_trial.data,
            is_demo=form.is_demo.data,
            meta_title=(form.meta_title.data or "").strip() or None,
            meta_description=(form.meta_description.data or "").strip() or None,
        )
        _sync_product_features_and_techs(product, form.features_text.data, form.technologies_text.data)
        db.session.add(product)
        db.session.flush()
        log_activity("product.create", f"إضافة المنتج: {product.name}", "product", product.id)
        db.session.commit()
        flash("تم إضافة المنتج بنجاح.", "success")
        return redirect(url_for("admin.products_list"))

    return render_template("admin/product_form.html", form=form, product=None)


@admin_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
@permission_required("products.manage")
def product_edit(product_id: int):
    product = Product.query.filter_by(id=product_id, is_deleted=False).first_or_404()
    form = ProductForm(obj=product)
    cats = ProductCategory.query.order_by(ProductCategory.display_order.asc(), ProductCategory.name.asc()).all()
    form.category_id.choices = [(0, "— بدون تصنيف —")] + [(c.id, c.name) for c in cats]

    if request.method == "GET":
        form.category_id.data = product.category_id or 0
        form.features_text.data = "\n".join(
            f"{f.title} | {f.description or ''}".rstrip(" |") for f in product.features
        )
        form.technologies_text.data = ", ".join(t.name for t in product.technologies)

    if form.validate_on_submit():
        product.slug = _unique_slug(Product, form.slug.data or form.name.data, current_id=product.id, prefix="product")
        if form.cover_file.data and form.cover_file.data.filename:
            try:
                media = save_uploaded_image(form.cover_file.data, folder="products", alt_text=form.name.data, uploaded_by_id=current_user.id)
                product.cover_image = media.file_path
            except MediaUploadError as exc:
                flash(str(exc), "danger")
                return render_template("admin/product_form.html", form=form, product=product)

        product.category_id = form.category_id.data or None
        product.name = form.name.data.strip()
        product.tagline = (form.tagline.data or "").strip() or None
        product.short_description = form.short_description.data.strip()
        product.full_description = (form.full_description.data or "").strip() or None
        product.requirements = (form.requirements.data or "").strip() or None
        product.license_type = (form.license_type.data or "").strip() or None
        product.price = form.price.data
        product.currency = form.currency.data
        product.price_label = (form.price_label.data or "").strip() or None
        product.availability = form.availability.data
        product.version = (form.version.data or "").strip() or None
        product.video_url = (form.video_url.data or "").strip() or None
        product.demo_url = (form.demo_url.data or "").strip() or None
        product.display_order = form.display_order.data or 0
        product.is_featured = form.is_featured.data
        product.is_published = form.is_published.data
        product.has_trial = form.has_trial.data
        product.is_demo = form.is_demo.data
        product.meta_title = (form.meta_title.data or "").strip() or None
        product.meta_description = (form.meta_description.data or "").strip() or None
        _sync_product_features_and_techs(product, form.features_text.data, form.technologies_text.data)

        log_activity("product.update", f"تعديل المنتج: {product.name}", "product", product.id)
        db.session.commit()
        flash("تم تحديث المنتج بنجاح.", "success")
        return redirect(url_for("admin.products_list"))

    return render_template("admin/product_form.html", form=form, product=product)


@admin_bp.route("/products/<int:product_id>/gallery", methods=["POST"])
@login_required
@permission_required("products.manage")
def product_gallery_upload(product_id: int):
    product = Product.query.filter_by(id=product_id, is_deleted=False).first_or_404()
    file_obj = request.files.get("image")
    caption = (request.form.get("caption") or "").strip()[:220]
    try:
        media = save_uploaded_image(file_obj, folder="products", alt_text=caption or product.name, uploaded_by_id=current_user.id)
        db.session.add(
            ProductImage(
                product_id=product.id,
                image_path=media.file_path,
                thumb_path=media.thumb_path,
                caption=caption or None,
                display_order=len(product.images) + 1,
            )
        )
        log_activity("product.image_add", f"إضافة صورة لمعرض المنتج: {product.name}", "product", product.id)
        db.session.commit()
        flash("تم رفع الصورة إلى معرض المنتج.", "success")
    except MediaUploadError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("admin.product_edit", product_id=product.id))


@admin_bp.route("/products/<int:product_id>/toggle-publish", methods=["POST"])
@login_required
@permission_required("products.manage")
def product_toggle_publish(product_id: int):
    product = Product.query.filter_by(id=product_id, is_deleted=False).first_or_404()
    product.is_published = not product.is_published
    log_activity("product.toggle_publish", f"تغيير حالة نشر المنتج {product.name} إلى {product.is_published}", "product", product.id)
    db.session.commit()
    flash("تم تحديث حالة النشر.", "success")
    return redirect(url_for("admin.products_list"))


@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
@login_required
@permission_required("products.manage")
def product_delete(product_id: int):
    product = Product.query.filter_by(id=product_id, is_deleted=False).first_or_404()
    product.soft_delete()
    product.is_published = False
    log_activity("product.delete", f"حذف المنتج (منطقي): {product.name}", "product", product.id)
    db.session.commit()
    flash("تم حذف المنتج بنجاح.", "success")
    return redirect(url_for("admin.products_list"))


@admin_bp.route("/product-categories", methods=["GET", "POST"])
@login_required
@permission_required("products.manage")
def product_categories():
    form = CategoryForm()
    if form.validate_on_submit():
        slug = _unique_slug(ProductCategory, form.slug.data or form.name.data, prefix="pcat")
        cat = ProductCategory(
            name=form.name.data.strip(),
            slug=slug,
            description=(form.description.data or "").strip() or None,
            icon=(form.icon.data or "box").strip(),
            display_order=form.display_order.data or 0,
            is_active=form.is_active.data,
        )
        db.session.add(cat)
        db.session.flush()
        log_activity("product_category.create", f"إضافة تصنيف منتج: {cat.name}", "product_category", cat.id)
        db.session.commit()
        flash("تم إضافة التصنيف بنجاح.", "success")
        return redirect(url_for("admin.product_categories"))
    cats = ProductCategory.query.order_by(ProductCategory.display_order.asc(), ProductCategory.id.asc()).all()
    return render_template("admin/categories.html", categories=cats, form=form, kind="products", title="تصنيفات المنتجات")


@admin_bp.route("/product-categories/<int:cat_id>/delete", methods=["POST"])
@login_required
@permission_required("products.manage")
def product_category_delete(cat_id: int):
    cat = ProductCategory.query.get_or_404(cat_id)
    name = cat.name
    db.session.delete(cat)
    log_activity("product_category.delete", f"حذف تصنيف منتج: {name}", "product_category", cat_id)
    db.session.commit()
    flash("تم حذف التصنيف.", "success")
    return redirect(url_for("admin.product_categories"))


# ------------------------------------------------------------------
# Projects Management
# ------------------------------------------------------------------
@admin_bp.route("/projects")
@login_required
@permission_required("projects.manage")
def projects_list():
    items = Project.query.filter_by(is_deleted=False).order_by(Project.display_order.asc(), Project.created_at.desc()).all()
    return render_template("admin/projects_list.html", projects=items)


@admin_bp.route("/projects/new", methods=["GET", "POST"])
@login_required
@permission_required("projects.manage")
def project_create():
    form = ProjectForm()
    cats = ProjectCategory.query.order_by(ProjectCategory.display_order.asc(), ProjectCategory.name.asc()).all()
    form.category_id.choices = [(0, "— بدون تصنيف —")] + [(c.id, c.name) for c in cats]

    if form.validate_on_submit():
        slug = _unique_slug(Project, form.slug.data or form.title.data, prefix="project")
        cover_path = None
        thumb_path = None
        try:
            if form.cover_file.data and form.cover_file.data.filename:
                media = save_uploaded_image(form.cover_file.data, folder="projects", alt_text=form.title.data, uploaded_by_id=current_user.id)
                cover_path = media.file_path
            if form.thumbnail_file.data and form.thumbnail_file.data.filename:
                tmedia = save_uploaded_image(form.thumbnail_file.data, folder="projects", alt_text=form.title.data, uploaded_by_id=current_user.id)
                thumb_path = tmedia.file_path
        except MediaUploadError as exc:
            flash(str(exc), "danger")
            return render_template("admin/project_form.html", form=form, project=None)

        project = Project(
            category_id=form.category_id.data or None,
            title=form.title.data.strip(),
            slug=slug,
            project_type=(form.project_type.data or "").strip() or None,
            client_name=(form.client_name.data or "").strip() or None,
            show_client_name=form.show_client_name.data,
            completion_date=form.completion_date.data,
            development_duration=(form.development_duration.data or "").strip() or None,
            supported_platforms=(form.supported_platforms.data or "").strip() or None,
            summary=form.summary.data.strip(),
            overview=(form.overview.data or "").strip() or None,
            problem=(form.problem.data or "").strip() or None,
            solution=(form.solution.data or "").strip() or None,
            project_url=(form.project_url.data or "").strip() or None,
            status=form.status.data,
            thumbnail_image=thumb_path,
            cover_image=cover_path,
            display_order=form.display_order.data or 0,
            is_featured=form.is_featured.data,
            is_published=form.is_published.data,
            is_demo=form.is_demo.data,
            meta_title=(form.meta_title.data or "").strip() or None,
            meta_description=(form.meta_description.data or "").strip() or None,
        )
        _sync_project_items(project, form.solutions_text.data, form.features_text.data, form.technologies.data)
        db.session.add(project)
        db.session.flush()
        log_activity("project.create", f"إضافة المشروع: {project.title}", "project", project.id)
        db.session.commit()
        flash("تم إضافة المشروع بنجاح.", "success")
        return redirect(url_for("admin.project_edit", project_id=project.id))

    return render_template("admin/project_form.html", form=form, project=None)


@admin_bp.route("/projects/<int:project_id>/edit", methods=["GET", "POST"])
@login_required
@permission_required("projects.manage")
def project_edit(project_id: int):
    project = Project.query.filter_by(id=project_id, is_deleted=False).first_or_404()
    form = ProjectForm(obj=project)
    cats = ProjectCategory.query.order_by(ProjectCategory.display_order.asc(), ProjectCategory.name.asc()).all()
    form.category_id.choices = [(0, "— بدون تصنيف —")] + [(c.id, c.name) for c in cats]
    if request.method == "GET":
        form.category_id.data = project.category_id or 0
        form.solutions_text.data = "\n".join(
            f"{s.title} | {s.description or ''} | {s.icon or 'lightbulb'}" for s in project.solutions
        )
        form.features_text.data = "\n".join(
            f"{f.title} | {f.description or ''} | {f.icon or 'check-circle-2'}" for f in project.features
        )
        form.technologies.data = ", ".join(project.tech_list)

    if form.validate_on_submit():
        project.slug = _unique_slug(Project, form.slug.data or form.title.data, current_id=project.id, prefix="project")
        try:
            if form.cover_file.data and form.cover_file.data.filename:
                media = save_uploaded_image(form.cover_file.data, folder="projects", alt_text=form.title.data, uploaded_by_id=current_user.id)
                project.cover_image = media.file_path
            if form.thumbnail_file.data and form.thumbnail_file.data.filename:
                tmedia = save_uploaded_image(form.thumbnail_file.data, folder="projects", alt_text=form.title.data, uploaded_by_id=current_user.id)
                project.thumbnail_image = tmedia.file_path
        except MediaUploadError as exc:
            flash(str(exc), "danger")
            return render_template("admin/project_form.html", form=form, project=project)

        project.category_id = form.category_id.data or None
        project.title = form.title.data.strip()
        project.project_type = (form.project_type.data or "").strip() or None
        project.client_name = (form.client_name.data or "").strip() or None
        project.show_client_name = form.show_client_name.data
        project.completion_date = form.completion_date.data
        project.development_duration = (form.development_duration.data or "").strip() or None
        project.supported_platforms = (form.supported_platforms.data or "").strip() or None
        project.summary = form.summary.data.strip()
        project.overview = (form.overview.data or "").strip() or None
        project.problem = (form.problem.data or "").strip() or None
        project.solution = (form.solution.data or "").strip() or None
        project.project_url = (form.project_url.data or "").strip() or None
        project.status = form.status.data
        project.display_order = form.display_order.data or 0
        project.is_featured = form.is_featured.data
        project.is_published = form.is_published.data
        project.is_demo = form.is_demo.data
        project.meta_title = (form.meta_title.data or "").strip() or None
        project.meta_description = (form.meta_description.data or "").strip() or None
        _sync_project_items(project, form.solutions_text.data, form.features_text.data, form.technologies.data)

        log_activity("project.update", f"تعديل المشروع: {project.title}", "project", project.id)
        db.session.commit()
        flash("تم تحديث المشروع بنجاح.", "success")
        return redirect(url_for("admin.project_edit", project_id=project.id))

    return render_template("admin/project_form.html", form=form, project=project)


@admin_bp.route("/projects/<int:project_id>/gallery", methods=["POST"])
@login_required
@permission_required("projects.manage")
def project_gallery_upload(project_id: int):
    project = Project.query.filter_by(id=project_id, is_deleted=False).first_or_404()
    files = request.files.getlist("images") or []
    single = request.files.get("image")
    if single and single.filename:
        files.append(single)

    title = (request.form.get("title") or "").strip()[:160]
    caption = (request.form.get("caption") or "").strip()[:220]
    device_type = request.form.get("device_type", "desktop")
    if device_type not in ("desktop", "mobile", "tablet"):
        device_type = "desktop"

    if not files:
        flash("يرجى اختيار صورة واحدة على الأقل للرفع.", "warning")
        return redirect(url_for("admin.project_edit", project_id=project.id))

    uploaded = 0
    base_order = len(project.images)
    for file_obj in files:
        if not file_obj or not file_obj.filename:
            continue
        try:
            media = save_uploaded_image(file_obj, folder="projects", alt_text=title or caption or project.title, uploaded_by_id=current_user.id)
            uploaded += 1
            db.session.add(
                ProjectImage(
                    project_id=project.id,
                    image_path=media.file_path,
                    thumb_path=media.thumb_path,
                    title=title or None,
                    caption=caption or None,
                    device_type=device_type,
                    display_order=base_order + uploaded,
                )
            )
        except MediaUploadError as exc:
            flash(f"تعذر رفع {file_obj.filename}: {exc}", "danger")

    if uploaded:
        log_activity("project.image_add", f"رفع {uploaded} صورة لمعرض المشروع: {project.title}", "project", project.id)
        db.session.commit()
        flash(f"تم رفع {uploaded} صورة إلى معرض المشروع بنجاح.", "success")
    return redirect(url_for("admin.project_edit", project_id=project.id))


@admin_bp.route("/projects/<int:project_id>/gallery/<int:image_id>/order", methods=["POST"])
@login_required
@permission_required("projects.manage")
def project_gallery_order(project_id: int, image_id: int):
    img = ProjectImage.query.filter_by(id=image_id, project_id=project_id).first_or_404()
    try:
        img.display_order = int(request.form.get("display_order", img.display_order))
    except ValueError:
        pass
    if "title" in request.form:
        img.title = (request.form.get("title") or "").strip()[:160] or None
    if "caption" in request.form:
        img.caption = (request.form.get("caption") or "").strip()[:220] or None
    db.session.commit()
    flash("تم تحديث بيانات وترتيب الصورة.", "success")
    return redirect(url_for("admin.project_edit", project_id=project_id))


@admin_bp.route("/projects/<int:project_id>/gallery/<int:image_id>/delete", methods=["POST"])
@login_required
@permission_required("projects.manage")
def project_gallery_delete(project_id: int, image_id: int):
    img = ProjectImage.query.filter_by(id=image_id, project_id=project_id).first_or_404()
    delete_media_files(img.image_path, img.thumb_path)
    db.session.delete(img)
    log_activity("project.image_delete", f"حذف صورة من معرض المشروع رقم {project_id}", "project", project_id)
    db.session.commit()
    flash("تم حذف الصورة من المعرض.", "success")
    return redirect(url_for("admin.project_edit", project_id=project_id))


@admin_bp.route("/projects/<int:project_id>/delete", methods=["POST"])
@login_required
@permission_required("projects.manage")
def project_delete(project_id: int):
    project = Project.query.filter_by(id=project_id, is_deleted=False).first_or_404()
    project.soft_delete()
    project.is_published = False
    log_activity("project.delete", f"حذف المشروع (منطقي): {project.title}", "project", project.id)
    db.session.commit()
    flash("تم حذف المشروع بنجاح.", "success")
    return redirect(url_for("admin.projects_list"))


@admin_bp.route("/project-categories", methods=["GET", "POST"])
@login_required
@permission_required("projects.manage")
def project_categories():
    form = CategoryForm()
    if form.validate_on_submit():
        slug = _unique_slug(ProjectCategory, form.slug.data or form.name.data, prefix="jcat")
        cat = ProjectCategory(
            name=form.name.data.strip(),
            slug=slug,
            description=(form.description.data or "").strip() or None,
            display_order=form.display_order.data or 0,
            is_active=form.is_active.data,
        )
        db.session.add(cat)
        db.session.commit()
        flash("تم إضافة تصنيف المشروع.", "success")
        return redirect(url_for("admin.project_categories"))
    cats = ProjectCategory.query.order_by(ProjectCategory.display_order.asc(), ProjectCategory.id.asc()).all()
    return render_template("admin/categories.html", categories=cats, form=form, kind="projects", title="تصنيفات المشاريع")


@admin_bp.route("/project-categories/<int:cat_id>/delete", methods=["POST"])
@login_required
@permission_required("projects.manage")
def project_category_delete(cat_id: int):
    cat = ProjectCategory.query.get_or_404(cat_id)
    db.session.delete(cat)
    db.session.commit()
    flash("تم حذف التصنيف.", "success")
    return redirect(url_for("admin.project_categories"))


# ------------------------------------------------------------------
# Services Management
# ------------------------------------------------------------------
@admin_bp.route("/services")
@login_required
@permission_required("services.manage")
def services_list():
    items = Service.query.filter_by(is_deleted=False).order_by(Service.display_order.asc(), Service.id.asc()).all()
    return render_template("admin/services_list.html", services=items)


@admin_bp.route("/services/new", methods=["GET", "POST"])
@login_required
@permission_required("services.manage")
def service_create():
    form = ServiceForm()
    if form.validate_on_submit():
        slug = _unique_slug(Service, form.slug.data or form.title.data, prefix="service")
        cover_path = None
        if form.cover_file.data and form.cover_file.data.filename:
            try:
                media = save_uploaded_image(form.cover_file.data, folder="services", alt_text=form.title.data, uploaded_by_id=current_user.id)
                cover_path = media.file_path
            except MediaUploadError as exc:
                flash(str(exc), "danger")
                return render_template("admin/service_form.html", form=form, service=None)

        svc = Service(
            title=form.title.data.strip(),
            slug=slug,
            short_description=form.short_description.data.strip(),
            full_description=(form.full_description.data or "").strip() or None,
            icon=(form.icon.data or "code-2").strip(),
            cover_image=cover_path,
            display_order=form.display_order.data or 0,
            is_featured=form.is_featured.data,
            is_active=form.is_active.data,
            meta_title=(form.meta_title.data or "").strip() or None,
            meta_description=(form.meta_description.data or "").strip() or None,
        )
        _sync_service_features(svc, form.features_text.data)
        db.session.add(svc)
        db.session.flush()
        log_activity("service.create", f"إضافة الخدمة: {svc.title}", "service", svc.id)
        db.session.commit()
        flash("تم إضافة الخدمة بنجاح.", "success")
        return redirect(url_for("admin.services_list"))

    return render_template("admin/service_form.html", form=form, service=None)


@admin_bp.route("/services/<int:service_id>/edit", methods=["GET", "POST"])
@login_required
@permission_required("services.manage")
def service_edit(service_id: int):
    svc = Service.query.filter_by(id=service_id, is_deleted=False).first_or_404()
    form = ServiceForm(obj=svc)
    if request.method == "GET":
        form.features_text.data = "\n".join(
            f"{f.title} | {f.description or ''}".rstrip(" |") for f in svc.features
        )
    if form.validate_on_submit():
        svc.slug = _unique_slug(Service, form.slug.data or form.title.data, current_id=svc.id, prefix="service")
        if form.cover_file.data and form.cover_file.data.filename:
            try:
                media = save_uploaded_image(form.cover_file.data, folder="services", alt_text=form.title.data, uploaded_by_id=current_user.id)
                svc.cover_image = media.file_path
            except MediaUploadError as exc:
                flash(str(exc), "danger")
                return render_template("admin/service_form.html", form=form, service=svc)
        svc.title = form.title.data.strip()
        svc.short_description = form.short_description.data.strip()
        svc.full_description = (form.full_description.data or "").strip() or None
        svc.icon = (form.icon.data or "code-2").strip()
        svc.display_order = form.display_order.data or 0
        svc.is_featured = form.is_featured.data
        svc.is_active = form.is_active.data
        svc.meta_title = (form.meta_title.data or "").strip() or None
        svc.meta_description = (form.meta_description.data or "").strip() or None
        _sync_service_features(svc, form.features_text.data)
        log_activity("service.update", f"تعديل الخدمة: {svc.title}", "service", svc.id)
        db.session.commit()
        flash("تم تحديث الخدمة بنجاح.", "success")
        return redirect(url_for("admin.services_list"))

    return render_template("admin/service_form.html", form=form, service=svc)


@admin_bp.route("/services/<int:service_id>/delete", methods=["POST"])
@login_required
@permission_required("services.manage")
def service_delete(service_id: int):
    svc = Service.query.filter_by(id=service_id, is_deleted=False).first_or_404()
    svc.soft_delete()
    svc.is_active = False
    log_activity("service.delete", f"حذف الخدمة: {svc.title}", "service", svc.id)
    db.session.commit()
    flash("تم حذف الخدمة بنجاح.", "success")
    return redirect(url_for("admin.services_list"))


# ------------------------------------------------------------------
# Inquiries CRM
# ------------------------------------------------------------------
@admin_bp.route("/inquiries")
@login_required
@permission_required("inquiries.manage")
def inquiries_list():
    status = (request.args.get("status") or "").strip()
    inq_type = (request.args.get("type") or "").strip()
    q = (request.args.get("q") or "").strip()

    query = Inquiry.query
    if status in INQUIRY_STATUSES:
        query = query.filter_by(status=status)
    if inq_type in INQUIRY_TYPES:
        query = query.filter_by(inquiry_type=inq_type)
    if q:
        like_term = f"%{q}%"
        query = query.filter(
            or_(
                Inquiry.full_name.ilike(like_term),
                Inquiry.phone.ilike(like_term),
                Inquiry.email.ilike(like_term),
                Inquiry.reference_code.ilike(like_term),
            )
        )

    items = query.order_by(Inquiry.created_at.desc()).all()
    return render_template(
        "admin/inquiries_list.html",
        inquiries=items,
        statuses=INQUIRY_STATUSES,
        types=INQUIRY_TYPES,
        selected_status=status,
        selected_type=inq_type,
        q=q,
    )


@admin_bp.route("/inquiries/<int:inquiry_id>", methods=["GET", "POST"])
@login_required
@permission_required("inquiries.manage")
def inquiry_detail(inquiry_id: int):
    inquiry = Inquiry.query.get_or_404(inquiry_id)
    if not inquiry.is_read:
        inquiry.is_read = True
        db.session.commit()

    status_form = InquiryStatusForm(obj=inquiry)
    note_form = InquiryNoteForm()

    if "update_status" in request.form and status_form.validate_on_submit():
        old_status = inquiry.status
        inquiry.status = status_form.status.data
        log_activity(
            "inquiry.status",
            f"تغيير حالة الطلب {inquiry.reference_code} من {old_status} إلى {inquiry.status}",
            "inquiry",
            inquiry.id,
        )
        db.session.commit()
        flash("تم تحديث حالة الطلب.", "success")
        return redirect(url_for("admin.inquiry_detail", inquiry_id=inquiry.id))

    if "add_note" in request.form and note_form.validate_on_submit():
        db.session.add(
            InquiryNote(
                inquiry_id=inquiry.id,
                author_id=current_user.id,
                content=note_form.content.data.strip(),
            )
        )
        log_activity("inquiry.note", f"إضافة ملاحظة على الطلب {inquiry.reference_code}", "inquiry", inquiry.id)
        db.session.commit()
        flash("تمت إضافة الملاحظة الداخلية.", "success")
        return redirect(url_for("admin.inquiry_detail", inquiry_id=inquiry.id))

    return render_template(
        "admin/inquiry_detail.html",
        inquiry=inquiry,
        status_form=status_form,
        note_form=note_form,
    )


@admin_bp.route("/inquiries/<int:inquiry_id>/quote.pdf")
@login_required
@permission_required("inquiries.manage")
def inquiry_quote_pdf(inquiry_id: int):
    inquiry = Inquiry.query.get_or_404(inquiry_id)
    pdf_buffer = build_inquiry_quote_pdf(inquiry, get_settings_dict())
    log_activity("inquiry.quote_pdf", f"تصدير عرض سعر PDF للطلب {inquiry.reference_code}", "inquiry", inquiry.id, commit=True)
    return send_file(
        pdf_buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"quote_{inquiry.reference_code}.pdf",
    )


@admin_bp.route("/inquiries/<int:inquiry_id>/delete", methods=["POST"])
@login_required
@permission_required("inquiries.manage")
def inquiry_delete(inquiry_id: int):
    inquiry = Inquiry.query.get_or_404(inquiry_id)
    ref = inquiry.reference_code
    db.session.delete(inquiry)
    log_activity("inquiry.delete", f"حذف الطلب: {ref}", "inquiry", inquiry_id)
    db.session.commit()
    flash("تم حذف الطلب.", "success")
    return redirect(url_for("admin.inquiries_list"))


# ------------------------------------------------------------------
# Content & Settings
# ------------------------------------------------------------------
@admin_bp.route("/settings", methods=["GET", "POST"])
@login_required
@permission_required("content.manage")
def settings_view():
    if request.method == "POST":
        for key in DEFAULT_SETTINGS:
            if key in request.form:
                set_setting(key, request.form.get(key, "").strip())
        log_activity("settings.update", "تحديث إعدادات الموقع ومحتوى الصفحة الرئيسية", "site_settings")
        db.session.commit()
        flash("تم حفظ إعدادات الموقع بنجاح.", "success")
        return redirect(url_for("admin.settings_view"))

    existing = {s.key: s for s in SiteSetting.query.all()}
    groups: dict[str, list[dict]] = {}
    for key, (default_val, group, label, vtype) in DEFAULT_SETTINGS.items():
        row = existing.get(key)
        groups.setdefault(group, []).append({
            "key": key,
            "value": row.value if row and row.value is not None else default_val,
            "label": label,
            "type": vtype,
        })
    return render_template("admin/settings.html", groups=groups)


@admin_bp.route("/social-links", methods=["GET", "POST"])
@login_required
@permission_required("content.manage")
def social_links():
    form = SocialLinkForm()
    if form.validate_on_submit():
        db.session.add(
            SocialLink(
                platform=form.platform.data.strip(),
                label=form.label.data.strip(),
                url=form.url.data.strip(),
                icon=form.icon.data.strip(),
                display_order=form.display_order.data or 0,
                is_active=form.is_active.data,
            )
        )
        log_activity("social.create", f"إضافة رابط تواصل: {form.label.data}", "social_link")
        db.session.commit()
        flash("تم إضافة الرابط بنجاح.", "success")
        return redirect(url_for("admin.social_links"))
    items = SocialLink.query.order_by(SocialLink.display_order.asc(), SocialLink.id.asc()).all()
    return render_template("admin/social_links.html", links=items, form=form)


@admin_bp.route("/social-links/<int:link_id>/delete", methods=["POST"])
@login_required
@permission_required("content.manage")
def social_link_delete(link_id: int):
    link = SocialLink.query.get_or_404(link_id)
    db.session.delete(link)
    db.session.commit()
    flash("تم حذف الرابط.", "success")
    return redirect(url_for("admin.social_links"))


@admin_bp.route("/faqs", methods=["GET", "POST"])
@login_required
@permission_required("content.manage")
def faqs_list():
    form = FaqForm()
    cats = FaqCategory.query.order_by(FaqCategory.display_order.asc()).all()
    prods = Product.query.filter_by(is_deleted=False).order_by(Product.name.asc()).all()
    form.category_id.choices = [(0, "— عام —")] + [(c.id, c.name) for c in cats]
    form.product_id.choices = [(0, "— غير مرتبط بمنتج —")] + [(p.id, p.name) for p in prods]

    if form.validate_on_submit():
        faq = Faq(
            category_id=form.category_id.data or None,
            product_id=form.product_id.data or None,
            question=form.question.data.strip(),
            answer=form.answer.data.strip(),
            display_order=form.display_order.data or 0,
            is_featured=form.is_featured.data,
            is_active=form.is_active.data,
        )
        db.session.add(faq)
        db.session.commit()
        flash("تم إضافة السؤال الشائع.", "success")
        return redirect(url_for("admin.faqs_list"))

    items = Faq.query.order_by(Faq.display_order.asc(), Faq.id.desc()).all()
    return render_template("admin/faqs.html", faqs=items, form=form)


@admin_bp.route("/faqs/<int:faq_id>/delete", methods=["POST"])
@login_required
@permission_required("content.manage")
def faq_delete(faq_id: int):
    faq = Faq.query.get_or_404(faq_id)
    db.session.delete(faq)
    db.session.commit()
    flash("تم حذف السؤال.", "success")
    return redirect(url_for("admin.faqs_list"))


@admin_bp.route("/testimonials", methods=["GET", "POST"])
@login_required
@permission_required("content.manage")
def testimonials_list():
    form = TestimonialForm()
    if form.validate_on_submit():
        t = Testimonial(
            client_name=form.client_name.data.strip(),
            client_role=(form.client_role.data or "").strip() or None,
            company_name=(form.company_name.data or "").strip() or None,
            content=form.content.data.strip(),
            rating=form.rating.data,
            display_order=form.display_order.data or 0,
            is_active=form.is_active.data,
            is_demo=form.is_demo.data,
        )
        db.session.add(t)
        db.session.commit()
        flash("تم إضافة رأي العميل.", "success")
        return redirect(url_for("admin.testimonials_list"))

    items = Testimonial.query.order_by(Testimonial.display_order.asc(), Testimonial.id.desc()).all()
    return render_template("admin/testimonials.html", testimonials=items, form=form)


@admin_bp.route("/testimonials/<int:item_id>/delete", methods=["POST"])
@login_required
@permission_required("content.manage")
def testimonial_delete(item_id: int):
    t = Testimonial.query.get_or_404(item_id)
    db.session.delete(t)
    db.session.commit()
    flash("تم حذف التقييم.", "success")
    return redirect(url_for("admin.testimonials_list"))


# ------------------------------------------------------------------
# Media Library
# ------------------------------------------------------------------
@admin_bp.route("/media", methods=["GET", "POST"])
@login_required
@permission_required("media.manage")
def media_library():
    if request.method == "POST":
        file_obj = request.files.get("file")
        folder = request.form.get("folder", "general")
        alt_text = request.form.get("alt_text", "")
        try:
            media = save_uploaded_image(file_obj, folder=folder, alt_text=alt_text, uploaded_by_id=current_user.id)
            log_activity("media.upload", f"رفع ملف: {media.original_name}", "media", media.id)
            db.session.commit()
            flash("تم رفع الصورة وتحسينها بصيغة WebP بنجاح.", "success")
        except MediaUploadError as exc:
            flash(str(exc), "danger")
        return redirect(url_for("admin.media_library"))

    items = Media.query.order_by(Media.created_at.desc()).all()
    return render_template("admin/media.html", items=items)


@admin_bp.route("/media/<int:media_id>/delete", methods=["POST"])
@login_required
@permission_required("media.manage")
def media_delete(media_id: int):
    media = Media.query.get_or_404(media_id)
    delete_media_files(media.file_path, media.thumb_path)
    name = media.original_name
    db.session.delete(media)
    log_activity("media.delete", f"حذف ملف وسائط: {name}", "media", media_id)
    db.session.commit()
    flash("تم حذف الملف بنجاح.", "success")
    return redirect(url_for("admin.media_library"))


# ------------------------------------------------------------------
# Users, Roles & Activity Logs
# ------------------------------------------------------------------
@admin_bp.route("/users", methods=["GET", "POST"])
@login_required
@permission_required("users.manage")
def users_list():
    form = UserForm()
    roles = Role.query.order_by(Role.name.asc()).all()
    form.role_id.choices = [(0, "— بدون دور —")] + [(r.id, r.name) for r in roles]

    if form.validate_on_submit():
        if not form.password.data:
            flash("يرجى إدخال كلمة مرور للمستخدم الجديد (8 أحرف على الأقل).", "danger")
        elif User.query.filter((User.username == form.username.data.strip()) | (User.email == form.email.data.strip().lower())).first():
            flash("اسم المستخدم أو البريد الإلكتروني مستخدم مسبقاً.", "danger")
        else:
            user = User(
                full_name=form.full_name.data.strip(),
                username=form.username.data.strip(),
                email=form.email.data.strip().lower(),
                phone=(form.phone.data or "").strip() or None,
                role_id=form.role_id.data or None,
                is_active=form.is_active.data,
                is_superadmin=form.is_superadmin.data if current_user.is_superadmin else False,
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.flush()
            log_activity("user.create", f"إنشاء حساب مستخدم: {user.username}", "user", user.id)
            db.session.commit()
            flash("تم إنشاء المستخدم بنجاح.", "success")
            return redirect(url_for("admin.users_list"))

    users = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=users, roles=roles, form=form)


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@login_required
@permission_required("users.manage")
def user_toggle(user_id: int):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("لا يمكنك تعطيل حسابك الحالي.", "warning")
        return redirect(url_for("admin.users_list"))
    if user.is_superadmin and not current_user.is_superadmin:
        abort(403)
    user.is_active = not user.is_active
    log_activity("user.toggle", f"تغيير حالة المستخدم {user.username} إلى {user.is_active}", "user", user.id)
    db.session.commit()
    flash("تم تحديث حالة المستخدم.", "success")
    return redirect(url_for("admin.users_list"))


@admin_bp.route("/roles", methods=["GET", "POST"])
@login_required
@permission_required("users.manage")
def roles_list():
    form = RoleForm()
    perms = Permission.query.order_by(Permission.module.asc(), Permission.code.asc()).all()
    form.permission_ids.choices = [(p.id, f"{p.name} ({p.code})") for p in perms]

    if form.validate_on_submit():
        slug = _unique_slug(Role, form.slug.data or form.name.data, prefix="role")
        role = Role(
            name=form.name.data.strip(),
            slug=slug,
            description=(form.description.data or "").strip() or None,
        )
        selected_perms = Permission.query.filter(Permission.id.in_(form.permission_ids.data or [])).all()
        role.permissions = selected_perms
        db.session.add(role)
        db.session.flush()
        log_activity("role.create", f"إضافة دور وظيفي: {role.name}", "role", role.id)
        db.session.commit()
        flash("تم إضافة الدور بنجاح.", "success")
        return redirect(url_for("admin.roles_list"))

    roles = Role.query.order_by(Role.id.asc()).all()
    return render_template("admin/roles.html", roles=roles, form=form)


@admin_bp.route("/logs")
@login_required
@permission_required("logs.view")
def activity_logs():
    page = request.args.get("page", 1, type=int)
    pagination = ActivityLog.query.order_by(ActivityLog.created_at.desc()).paginate(page=page, per_page=30, error_out=False)
    return render_template("admin/logs.html", pagination=pagination, logs=pagination.items)
