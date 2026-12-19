from app.extensions import db
from app.models.content import SiteSetting, SocialLink

DEFAULT_SETTINGS = {
    "site_name": ("Yemen Code", "general", "اسم الموقع (إنجليزي)", "text"),
    "site_name_ar": ("يمن كود", "general", "اسم الموقع (عربي)", "text"),
    "site_tagline": ("نبني الأنظمة الرقمية التي تقود نمو أعمالك", "general", "الشعار اللفظي", "text"),
    "site_description": (
        "شركة يمن كود متخصصة في تطوير الأنظمة الإدارية والمحاسبية، التطبيقات، والمواقع الإلكترونية والحلول التقنية المتكاملة للشركات والمؤسسات.",
        "seo",
        "الوصف الافتراضي لمحركات البحث",
        "textarea",
    ),
    "hero_badge": ("حلول برمجية وتقنية متكاملة", "home", "شارة القسم الرئيسي", "text"),
    "hero_title": ("نصمم ونطور أنظمة برمجية ترتقي بأعمالك إلى المستقبل", "home", "عنوان القسم الرئيسي", "text"),
    "hero_subtitle": (
        "في يمن كود نحوّل أفكارك وتحدياتك التشغيلية إلى منتجات رقمية، أنظمة ERP، وتطبيقات ويب وموبايل سريعة وآمنة وقابلة للتوسع.",
        "home",
        "النص التعريفي في القسم الرئيسي",
        "textarea",
    ),
    "about_summary": (
        "تأسست يمن كود برؤية واضحة تهدف إلى تمكين المؤسسات والشركات العربية من خلال برمجيات عالية الجودة، تجمع بين التصميم العصري والهندسة الدقيقة والأمان الصارم.",
        "about",
        "نبذة عن الشركة",
        "textarea",
    ),
    "about_vision": (
        "أن نكون الشريك التقني الأول في اليمن والمنطقة لتطوير الأنظمة السحابية والمؤسسية والمنتجات البرمجية الموثوقة.",
        "about",
        "رؤيتنا",
        "textarea",
    ),
    "about_mission": (
        "تقديم حلول برمجية مبتكرة وعملية تقلل التكاليف التشغيلية وتضاعف الإنتاجية مع التزام كامل بالجودة والدعم المستمر.",
        "about",
        "رسالتنا",
        "textarea",
    ),
    "contact_email": ("info@yemencode.example", "contact", "البريد الإلكتروني الرسمي", "text"),
    "contact_phone": ("+967 770 000 000", "contact", "رقم الهاتف / واتساب", "text"),
    "contact_address": ("صنعاء، الجمهورية اليمنية", "contact", "العنوان", "text"),
    "working_hours": ("السبت - الخميس | 9:00 صباحاً - 6:00 مساءً", "contact", "ساعات العمل", "text"),
    "footer_copyright": ("جميع الحقوق محفوظة لشركة Yemen Code | يمن كود.", "footer", "نص حقوق النشر", "text"),
    "google_verification": ("", "seo", "رمز التحقق Google Search Console", "text"),
    "stats_projects": ("+45", "home", "إحصائية المشاريع المنجزة", "text"),
    "stats_clients": ("+30", "home", "إحصائية العملاء والشركاء", "text"),
    "stats_years": ("+7", "home", "إحصائية سنوات الخبرة", "text"),
    "stats_satisfaction": ("98%", "home", "نسبة رضا العملاء", "text"),
}


def get_settings_dict() -> dict[str, str]:
    """Return all site settings merged with defaults."""
    data = {k: v[0] for k, v in DEFAULT_SETTINGS.items()}
    try:
        rows = SiteSetting.query.all()
        for row in rows:
            data[row.key] = row.value if row.value is not None else data.get(row.key, "")
    except Exception:
        pass
    return data


def get_setting(key: str, default: str = "") -> str:
    row = SiteSetting.query.filter_by(key=key).first()
    if row and row.value is not None:
        return row.value
    if key in DEFAULT_SETTINGS:
        return DEFAULT_SETTINGS[key][0]
    return default


def set_setting(key: str, value: str, group_name: str = "general", label: str | None = None, value_type: str = "text") -> SiteSetting:
    row = SiteSetting.query.filter_by(key=key).first()
    if row:
        row.value = value
    else:
        meta = DEFAULT_SETTINGS.get(key)
        row = SiteSetting(
            key=key,
            value=value,
            group_name=meta[1] if meta else group_name,
            label=label or (meta[2] if meta else key),
            value_type=meta[3] if meta else value_type,
        )
        db.session.add(row)
    return row


def get_active_social_links() -> list[SocialLink]:
    try:
        return (
            SocialLink.query.filter_by(is_active=True)
            .order_by(SocialLink.display_order.asc(), SocialLink.id.asc())
            .all()
        )
    except Exception:
        return []
