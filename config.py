import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _normalize_pg_url(url: str | None) -> str | None:
    if not url:
        return None
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    if url.startswith("postgresql://") and "+psycopg" not in url and "+psycopg2" not in url:
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def _require_postgres(url: str | None, env_name: str) -> str:
    normalized = _normalize_pg_url(url)
    if not normalized:
        raise RuntimeError(
            f"{env_name} must be configured with a PostgreSQL connection URL. "
            "SQLite is not supported."
        )
    if not normalized.startswith("postgresql"):
        raise RuntimeError(
            f"Unsupported database scheme in {env_name}. PostgreSQL is required."
        )
    return normalized


class BaseConfig:
    SECRET_KEY = os.environ.get("SECRET_KEY") or ""
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    # Security / Sessions / Cookies
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    WTF_CSRF_TIME_LIMIT = 3600

    # Site & SEO
    SITE_URL = os.environ.get("SITE_URL", "http://localhost:5000").rstrip("/")
    GOOGLE_SITE_VERIFICATION = os.environ.get("GOOGLE_SITE_VERIFICATION", "")
    PREFERRED_URL_SCHEME = os.environ.get("PREFERRED_URL_SCHEME", "http")

    # Uploads
    MAX_CONTENT_LENGTH_MB = int(os.environ.get("MAX_CONTENT_LENGTH_MB", "10"))
    MAX_CONTENT_LENGTH = MAX_CONTENT_LENGTH_MB * 1024 * 1024
    UPLOAD_FOLDER = str(BASE_DIR / "app" / "static" / "uploads")
    ALLOWED_IMAGE_EXTENSIONS = {"jpg", "jpeg", "png", "webp", "gif"}
    ALLOWED_DOC_EXTENSIONS = {"pdf"}

    # Rate Limiting
    RATELIMIT_STORAGE_URI = os.environ.get("RATELIMIT_STORAGE_URI", "memory://")
    RATELIMIT_HEADERS_ENABLED = True
    RATELIMIT_DEFAULT = "200 per hour"

    # Mail (optional)
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587"))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "true").lower() == "true"
    MAIL_USE_SSL = os.environ.get("MAIL_USE_SSL", "false").lower() == "true"
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "noreply@yemencode.example")
    MAIL_NOTIFY_ADMIN_EMAIL = os.environ.get("MAIL_NOTIFY_ADMIN_EMAIL", "")

    # Optional Instant Notifications (Telegram Bot)
    TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = _normalize_pg_url(
        os.environ.get("DATABASE_URL")
        or "postgresql+psycopg://postgres@localhost:5432/yemen_code_db"
    )


class TestingConfig(BaseConfig):
    TESTING = True
    DEBUG = False
    WTF_CSRF_ENABLED = True
    RATELIMIT_ENABLED = False
    SECRET_KEY = os.environ.get("SECRET_KEY") or "test-secret-key-for-pytest-only"
    SQLALCHEMY_DATABASE_URI = _normalize_pg_url(
        os.environ.get("TEST_DATABASE_URL")
        or "postgresql+psycopg://postgres@localhost:5432/yemen_code_test_db"
    )


class ProductionConfig(BaseConfig):
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True
    REMEMBER_COOKIE_SECURE = True
    PREFERRED_URL_SCHEME = "https"

    @classmethod
    def init_app(cls, app):
        if not app.config.get("SECRET_KEY") or len(app.config["SECRET_KEY"]) < 24:
            raise RuntimeError("SECRET_KEY must be set to a strong random value in production.")
        app.config["SQLALCHEMY_DATABASE_URI"] = _require_postgres(
            os.environ.get("DATABASE_URL"), "DATABASE_URL"
        )


config_by_name = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
