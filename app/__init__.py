from flask import Flask, render_template
from config import config_by_name
from app.extensions import csrf, db, limiter, login_manager, mail, migrate
from app.models import Inquiry, User
from app.services.settings import get_active_social_links, get_settings_dict


def create_app(config_name: str = "development") -> Flask:
    app = Flask(__name__, instance_relative_config=False)
    cfg_class = config_by_name.get(config_name, config_by_name["development"])
    app.config.from_object(cfg_class)
    if hasattr(cfg_class, "init_app"):
        cfg_class.init_app(app)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)
    limiter.init_app(app)

    # User loader
    @login_manager.user_loader
    def load_user(user_id: str):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    # Register Blueprints
    from app.public import public_bp
    from app.auth import auth_bp
    from app.admin import admin_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    # Safe Rich Text filter (strips scripts/event handlers while allowing basic formatting)
    import re
    from markupsafe import Markup

    @app.template_filter("safe_rich_html")
    def safe_rich_html(value: str | None) -> Markup:
        if not value:
            return Markup("")
        text = str(value)
        text = re.sub(r"<\s*(script|style|iframe|object|embed)[^>]*>.*?<\s*/\s*\1\s*>", "", text, flags=re.I | re.S)
        text = re.sub(r"\s+on\w+\s*=\s*(['\"]).*?\1", "", text, flags=re.I)
        text = re.sub(r"javascript\s*:", "", text, flags=re.I)
        if "<p" not in text.lower() and "<ul" not in text.lower() and "<ol" not in text.lower() and "<h" not in text.lower():
            text = text.replace("\n", "<br>")
        return Markup(text)

    # Context processor for global site settings, social links, unread inquiries count, i18n
    from app.services.i18n import get_current_lang, get_dir, translate

    @app.context_processor
    def inject_globals():
        settings = get_settings_dict()
        social_links = get_active_social_links()
        unread_inquiries_count = 0
        try:
            unread_inquiries_count = Inquiry.query.filter_by(is_read=False).count()
        except Exception:
            pass
        lang = get_current_lang()
        return {
            "site_settings": settings,
            "social_links": social_links,
            "unread_inquiries_count": unread_inquiries_count,
            "lang": lang,
            "text_dir": get_dir(lang),
            "t": translate,
        }

    # Security response headers
    @app.after_request
    def set_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        if not app.debug:
            response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
        return response

    # Error handlers
    @app.errorhandler(403)
    def forbidden(_err):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("errors/404.html"), 404

    @app.errorhandler(429)
    def too_many_requests(_err):
        return render_template("errors/429.html"), 429

    @app.errorhandler(500)
    def internal_error(_err):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    # CLI commands
    from app.cli import register_cli_commands
    register_cli_commands(app)

    return app
