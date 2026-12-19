import hashlib
import uuid
from datetime import datetime, timezone
from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy import or_
from app.extensions import db, limiter
from app.forms.public import InquiryForm
from app.models import (
    Faq,
    FaqCategory,
    Inquiry,
    PageVisit,
    Product,
    ProductCategory,
    Project,
    ProjectCategory,
    Service,
    Testimonial,
)
from app.services.notifications import dispatch_inquiry_notifications
from app.services.i18n import SUPPORTED_LANGS
from app.services.seo import build_seo_context, organization_schema, product_schema
from app.services.settings import get_settings_dict

public_bp = Blueprint("public", __name__)


def _record_visit():
    """Lightweight privacy-friendly visit counter (hashes IP)."""
    try:
        ip_raw = request.headers.get("X-Forwarded-For", request.remote_addr or "")
        ip_hash = hashlib.sha256(ip_raw.encode("utf-8")).hexdigest()[:32]
        visit = PageVisit(
            path=request.path[:255],
            referrer=(request.referrer or "")[:400] or None,
            user_agent=(request.user_agent.string or "")[:300] or None,
            ip_hash=ip_hash,
        )
        db.session.add(visit)
        db.session.commit()
    except Exception:
        db.session.rollback()


def _create_inquiry_from_form(form: InquiryForm, default_type: str = "general", product_id: int | None = None):
    # Honeypot spam check: silently pretend success without saving spam
    if form.website.data and form.website.data.strip():
        return None, True

    ref_code = f"YC-{datetime.now(timezone.utc).strftime('%y%m')}-{uuid.uuid4().hex[:5].upper()}"
    ip_addr = request.headers.get("X-Forwarded-For", request.remote_addr or "")
    if "," in ip_addr:
        ip_addr = ip_addr.split(",")[0].strip()

    chosen_product_id = product_id
    if not chosen_product_id and form.product_id.data:
        try:
            chosen_product_id = int(form.product_id.data)
        except ValueError:
            chosen_product_id = None

    inquiry = Inquiry(
        reference_code=ref_code,
        full_name=form.full_name.data.strip(),
        phone=form.phone.data.strip(),
        email=form.email.data.strip().lower() if form.email.data else None,
        company_name=form.company_name.data.strip() if form.company_name.data else None,
        inquiry_type=form.inquiry_type.data or default_type,
        status="new",
        subject=form.subject.data.strip() if form.subject.data else None,
        budget_range=form.budget_range.data or None,
        timeline=form.timeline.data or None,
        message=form.message.data.strip(),
        product_id=chosen_product_id,
        source_page=request.path[:200],
        ip_address=ip_addr[:64] if ip_addr else None,
    )
    db.session.add(inquiry)
    db.session.commit()
    dispatch_inquiry_notifications(inquiry)
    return inquiry, False


@public_bp.route("/lang/<lang_code>")
def set_language(lang_code: str):
    if lang_code not in SUPPORTED_LANGS:
        lang_code = "ar"
    session["lang"] = lang_code
    next_url = request.referrer or url_for("public.index")
    # Only allow same-host redirects
    if not next_url.startswith("/") and not next_url.startswith(request.host_url):
        next_url = url_for("public.index")
    resp = redirect(next_url)
    resp.set_cookie("yc_lang", lang_code, max_age=365 * 24 * 3600, samesite="Lax", httponly=False)
    return resp


@public_bp.route("/")
def index():
    _record_visit()
    settings = get_settings_dict()
    featured_products = (
        Product.query.filter_by(is_deleted=False, is_published=True, is_featured=True)
        .order_by(Product.display_order.asc(), Product.created_at.desc())
        .limit(6)
        .all()
    )
    if not featured_products:
        featured_products = (
            Product.query.filter_by(is_deleted=False, is_published=True)
            .order_by(Product.created_at.desc())
            .limit(6)
            .all()
        )
    services = (
        Service.query.filter_by(is_deleted=False, is_active=True)
        .order_by(Service.display_order.asc(), Service.id.asc())
        .limit(6)
        .all()
    )
    projects = (
        Project.query.filter_by(is_deleted=False, is_published=True)
        .order_by(Project.is_featured.desc(), Project.display_order.asc(), Project.created_at.desc())
        .limit(4)
        .all()
    )
    testimonials = (
        Testimonial.query.filter_by(is_active=True)
        .order_by(Testimonial.display_order.asc(), Testimonial.id.asc())
        .limit(6)
        .all()
    )
    faqs = (
        Faq.query.filter_by(is_active=True, product_id=None)
        .order_by(Faq.is_featured.desc(), Faq.display_order.asc(), Faq.id.asc())
        .limit(6)
        .all()
    )
    seo = build_seo_context(
        title=f"{settings.get('site_name', 'Yemen Code')} | {settings.get('site_name_ar', 'يمن كود')} - {settings.get('site_tagline', '')}",
        description=settings.get("site_description"),
        schema_data=organization_schema(settings),
    )
    return render_template(
        "public/index.html",
        featured_products=featured_products,
        services=services,
        projects=projects,
        testimonials=testimonials,
        faqs=faqs,
        seo=seo,
    )


@public_bp.route("/products")
def products():
    _record_visit()
    settings = get_settings_dict()
    page = request.args.get("page", 1, type=int)
    q = (request.args.get("q") or "").strip()
    cat_slug = (request.args.get("category") or "").strip()
    sort = (request.args.get("sort") or "latest").strip()

    query = Product.query.filter_by(is_deleted=False, is_published=True)

    categories = (
        ProductCategory.query.filter_by(is_active=True)
        .order_by(ProductCategory.display_order.asc(), ProductCategory.name.asc())
        .all()
    )
    active_category = None
    if cat_slug:
        active_category = ProductCategory.query.filter_by(slug=cat_slug, is_active=True).first()
        if active_category:
            query = query.filter(Product.category_id == active_category.id)

    if q:
        like_term = f"%{q}%"
        query = query.filter(
            or_(
                Product.name.ilike(like_term),
                Product.short_description.ilike(like_term),
                Product.tagline.ilike(like_term),
            )
        )

    if sort == "featured":
        query = query.order_by(Product.is_featured.desc(), Product.display_order.asc(), Product.created_at.desc())
    elif sort == "price_asc":
        query = query.order_by(Product.price.asc().nullslast(), Product.created_at.desc())
    else:
        query = query.order_by(Product.created_at.desc(), Product.display_order.asc())

    pagination = query.paginate(page=page, per_page=9, error_out=False)
    seo = build_seo_context(
        title=f"المنتجات والأنظمة البرمجية | {settings.get('site_name', 'Yemen Code')}",
        description="تصفح كتالوج الأنظمة الإدارية والمحاسبية والتطبيقات الجاهزة من شركة يمن كود.",
    )
    return render_template(
        "public/products.html",
        pagination=pagination,
        products=pagination.items,
        categories=categories,
        active_category=active_category,
        q=q,
        sort=sort,
        seo=seo,
    )


@public_bp.route("/products/<path:slug>", methods=["GET", "POST"])
@limiter.limit("12 per minute", methods=["POST"])
def product_detail(slug: str):
    product = Product.query.filter_by(slug=slug, is_deleted=False, is_published=True).first()
    if not product:
        abort(404)

    settings = get_settings_dict()
    form = InquiryForm()
    if request.method == "GET":
        form.product_id.data = str(product.id)
        requested_type = request.args.get("type")
        if requested_type in ("purchase", "demo", "general"):
            form.inquiry_type.data = requested_type
        else:
            form.inquiry_type.data = "purchase"
        product.views_count = (product.views_count or 0) + 1
        db.session.commit()

    if form.validate_on_submit():
        inquiry, is_spam = _create_inquiry_from_form(form, default_type="purchase", product_id=product.id)
        if is_spam:
            flash("تم استلام طلبك بنجاح، سيتواصل معك فريقنا قريباً.", "success")
        else:
            flash(f"تم إرسال طلبك بنجاح! رقم المرجع: {inquiry.reference_code}", "success")
        return redirect(url_for("public.product_detail", slug=product.slug))

    related_products = (
        Product.query.filter(
            Product.is_deleted.is_(False),
            Product.is_published.is_(True),
            Product.id != product.id,
        )
        .order_by(
            (Product.category_id == product.category_id).desc(),
            Product.is_featured.desc(),
            Product.created_at.desc(),
        )
        .limit(3)
        .all()
    )
    product_faqs = (
        Faq.query.filter_by(product_id=product.id, is_active=True)
        .order_by(Faq.display_order.asc(), Faq.id.asc())
        .all()
    )
    seo = build_seo_context(
        title=product.meta_title or f"{product.name} | {settings.get('site_name', 'Yemen Code')}",
        description=product.meta_description or product.short_description,
        image=url_for("static", filename=product.cover_image, _external=True) if product.cover_image else None,
        og_type="product",
        schema_data=product_schema(product, settings),
    )
    return render_template(
        "public/product_detail.html",
        product=product,
        related_products=related_products,
        product_faqs=product_faqs,
        form=form,
        seo=seo,
    )


@public_bp.route("/projects")
def projects():
    _record_visit()
    settings = get_settings_dict()
    cat_slug = (request.args.get("category") or "").strip()
    page = request.args.get("page", 1, type=int)

    categories = (
        ProjectCategory.query.filter_by(is_active=True)
        .order_by(ProjectCategory.display_order.asc(), ProjectCategory.name.asc())
        .all()
    )
    query = Project.query.filter_by(is_deleted=False, is_published=True)
    active_category = None
    if cat_slug:
        active_category = ProjectCategory.query.filter_by(slug=cat_slug, is_active=True).first()
        if active_category:
            query = query.filter(Project.category_id == active_category.id)

    pagination = query.order_by(
        Project.is_featured.desc(), Project.display_order.asc(), Project.created_at.desc()
    ).paginate(page=page, per_page=9, error_out=False)

    seo = build_seo_context(
        title=f"أعمالنا ومشاريعنا | {settings.get('site_name', 'Yemen Code')}",
        description="معرض المشاريع والحلول البرمجية التي نفذتها شركة يمن كود لعملائها.",
    )
    return render_template(
        "public/projects.html",
        pagination=pagination,
        projects=pagination.items,
        categories=categories,
        active_category=active_category,
        seo=seo,
    )


@public_bp.route("/projects/<path:slug>")
def project_detail(slug: str):
    project = Project.query.filter_by(slug=slug, is_deleted=False, is_published=True).first()
    if not project:
        abort(404)
    settings = get_settings_dict()
    related = (
        Project.query.filter(
            Project.is_deleted.is_(False),
            Project.is_published.is_(True),
            Project.id != project.id,
        )
        .order_by(
            (Project.category_id == project.category_id).desc(),
            Project.is_featured.desc(),
            Project.created_at.desc(),
        )
        .limit(3)
        .all()
    )
    seo = build_seo_context(
        title=project.meta_title or f"{project.title} | أعمالنا - {settings.get('site_name', 'Yemen Code')}",
        description=project.meta_description or project.summary,
    )
    return render_template("public/project_detail.html", project=project, related=related, seo=seo)


@public_bp.route("/services")
def services():
    _record_visit()
    settings = get_settings_dict()
    items = (
        Service.query.filter_by(is_deleted=False, is_active=True)
        .order_by(Service.display_order.asc(), Service.id.asc())
        .all()
    )
    seo = build_seo_context(
        title=f"خدماتنا التقنية | {settings.get('site_name', 'Yemen Code')}",
        description="خدمات تطوير الأنظمة، تطبيقات الجوال، المواقع الإلكترونية، والاستشارات التقنية.",
    )
    return render_template("public/services.html", services=items, seo=seo)


@public_bp.route("/about")
def about():
    _record_visit()
    settings = get_settings_dict()
    seo = build_seo_context(
        title=f"من نحن | {settings.get('site_name', 'Yemen Code')}",
        description=settings.get("about_summary"),
        schema_data=organization_schema(settings),
    )
    return render_template("public/about.html", seo=seo)


@public_bp.route("/contact", methods=["GET", "POST"])
@limiter.limit("12 per minute", methods=["POST"])
def contact():
    settings = get_settings_dict()
    form = InquiryForm()
    if form.validate_on_submit():
        inquiry, is_spam = _create_inquiry_from_form(form, default_type="general")
        if is_spam:
            flash("شكراً لتواصلك معنا! سيتم الرد عليك قريباً.", "success")
        else:
            flash(f"تم إرسال رسالتك بنجاح! رقم المرجع لطلبك: {inquiry.reference_code}", "success")
        return redirect(url_for("public.contact"))

    seo = build_seo_context(
        title=f"تواصل معنا | {settings.get('site_name', 'Yemen Code')}",
        description="تواصل مع فريق يمن كود لطلب عرض سعر أو استشارة تقنية أو شراء أحد الأنظمة.",
    )
    return render_template("public/contact.html", form=form, seo=seo)


@public_bp.route("/request-project", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def custom_project():
    settings = get_settings_dict()
    form = InquiryForm()
    if request.method == "GET":
        form.inquiry_type.data = "custom_project"

    if form.validate_on_submit():
        form.inquiry_type.data = "custom_project"
        inquiry, is_spam = _create_inquiry_from_form(form, default_type="custom_project")
        if is_spam:
            flash("تم استلام طلب مشروعك بنجاح!", "success")
        else:
            flash(f"تم استلام طلب المشروع المخصص بنجاح! رقم المرجع: {inquiry.reference_code}", "success")
        return redirect(url_for("public.custom_project"))

    seo = build_seo_context(
        title=f"اطلب مشروعاً مخصصاً | {settings.get('site_name', 'Yemen Code')}",
        description="شاركنا فكرة مشروعك البرمجي للحصول على خطة تنفيذ وعرض فني ومالي.",
    )
    return render_template("public/custom_project.html", form=form, seo=seo)


@public_bp.route("/faq")
def faq():
    _record_visit()
    settings = get_settings_dict()
    categories = (
        FaqCategory.query.filter_by(is_active=True)
        .order_by(FaqCategory.display_order.asc(), FaqCategory.name.asc())
        .all()
    )
    faqs = (
        Faq.query.filter_by(is_active=True, product_id=None)
        .order_by(Faq.display_order.asc(), Faq.id.asc())
        .all()
    )
    seo = build_seo_context(
        title=f"الأسئلة الشائعة | {settings.get('site_name', 'Yemen Code')}",
        description="إجابات عن أبرز الأسئلة حول منتجات يمن كود، التراخيص، الدعم الفني، وتطوير المشاريع.",
    )
    return render_template("public/faq.html", categories=categories, faqs=faqs, seo=seo)


@public_bp.route("/privacy")
def privacy():
    settings = get_settings_dict()
    seo = build_seo_context(title=f"سياسة الخصوصية | {settings.get('site_name', 'Yemen Code')}")
    return render_template("public/privacy.html", seo=seo)


@public_bp.route("/terms")
def terms():
    settings = get_settings_dict()
    seo = build_seo_context(title=f"شروط الاستخدام | {settings.get('site_name', 'Yemen Code')}")
    return render_template("public/terms.html", seo=seo)


@public_bp.route("/sitemap.xml")
def sitemap():
    site_url = current_app.config.get("SITE_URL", "http://localhost:5000").rstrip("/")
    static_routes = [
        "/",
        "/products",
        "/projects",
        "/services",
        "/about",
        "/contact",
        "/request-project",
        "/faq",
        "/privacy",
        "/terms",
    ]
    urls = []
    for path in static_routes:
        urls.append({"loc": f"{site_url}{path}", "lastmod": None, "priority": "0.9" if path == "/" else "0.7"})

    for prod in Product.query.filter_by(is_deleted=False, is_published=True).all():
        urls.append({
            "loc": f"{site_url}/products/{prod.slug}",
            "lastmod": prod.updated_at.strftime("%Y-%m-%d") if prod.updated_at else None,
            "priority": "0.8",
        })
    for proj in Project.query.filter_by(is_deleted=False, is_published=True).all():
        urls.append({
            "loc": f"{site_url}/projects/{proj.slug}",
            "lastmod": proj.updated_at.strftime("%Y-%m-%d") if proj.updated_at else None,
            "priority": "0.7",
        })

    xml = render_template("public/sitemap.xml", urls=urls)
    return Response(xml, mimetype="application/xml")


@public_bp.route("/robots.txt")
def robots():
    site_url = current_app.config.get("SITE_URL", "http://localhost:5000").rstrip("/")
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin/\n"
        "Disallow: /auth/\n"
        f"Sitemap: {site_url}/sitemap.xml\n"
    )
    return Response(content, mimetype="text/plain")
