"""Bilingual AR/EN internationalization helper with RTL/LTR direction support."""
from flask import has_request_context, request, session

SUPPORTED_LANGS = ("ar", "en")
DEFAULT_LANG = "ar"

TRANSLATIONS: dict[str, dict[str, str]] = {
    # Navigation
    "nav_home": {"ar": "الرئيسية", "en": "Home"},
    "nav_products": {"ar": "المنتجات البرمجية", "en": "Products"},
    "nav_services": {"ar": "خدماتنا", "en": "Services"},
    "nav_projects": {"ar": "أعمالنا", "en": "Projects"},
    "nav_about": {"ar": "من نحن", "en": "About"},
    "nav_faq": {"ar": "الأسئلة الشائعة", "en": "FAQ"},
    "nav_contact": {"ar": "تواصل معنا", "en": "Contact"},
    "nav_admin_login": {"ar": "دخول الإدارة", "en": "Admin Login"},
    "nav_custom_project": {"ar": "اطلب مشروعاً مخصصاً", "en": "Request Custom Project"},
    "nav_privacy": {"ar": "سياسة الخصوصية", "en": "Privacy Policy"},
    "nav_terms": {"ar": "شروط الاستخدام", "en": "Terms of Use"},

    # Hero
    "hero_badge": {"ar": "حلول برمجية وتقنية متكاملة", "en": "Integrated Software & Tech Solutions"},
    "hero_title_pre": {"ar": "نحوّل أفكارك إلى", "en": "Transforming ideas into"},
    "hero_title_accent": {"ar": "حلول برمجية", "en": "software solutions"},
    "hero_title_post": {"ar": "تصنع الفرق", "en": "that make a difference"},
    "hero_subtitle": {
        "ar": "نطور أنظمة ذكية وحلولاً رقمية متكاملة تساعد الشركات والأعمال على النمو والتطور.",
        "en": "We engineer smart systems and end-to-end digital platforms that help ambitious businesses scale.",
    },
    "hero_cta_products": {"ar": "استكشف منتجاتنا", "en": "Explore Products"},
    "hero_cta_start": {"ar": "ابدأ مشروعك معنا", "en": "Start Your Project"},

    # Floating Metric Deck
    "deck_systems": {"ar": "الأنظمة البرمجية", "en": "Software Systems"},
    "deck_systems_sub": {"ar": "منتجات معروضة جاهزة للتخصيص", "en": "Ready-to-customize products"},
    "deck_services": {"ar": "الخدمات التقنية", "en": "Tech Services"},
    "deck_services_sub": {"ar": "تخصصات تطوير واستشارات", "en": "Engineering & consulting tracks"},
    "deck_projects": {"ar": "المشاريع المعروضة", "en": "Portfolio Projects"},
    "deck_projects_sub": {"ar": "نماذج وأعمال في المعرض", "en": "Featured builds & case studies"},
    "deck_satisfaction": {"ar": "مؤشر الخبرة", "en": "Satisfaction Target"},
    "deck_satisfaction_sub": {"ar": "معدل رضا العملاء المستهدف", "en": "Target client satisfaction rate"},

    # Sections
    "sec_products_eyebrow": {"ar": "المنتجات البرمجية", "en": "Software Products"},
    "sec_products_title": {"ar": "أنظمة ذكية مصممة لتسريع نمو مؤسستك", "en": "Smart systems built to accelerate growth"},
    "sec_products_sub": {
        "ar": "كتالوج متكامل من الأنظمة الإدارية والمحاسبية والمنصات الرقمية الجاهزة للتخصيص والتوسع.",
        "en": "A complete catalog of ERP, management, and digital platforms ready to customize and scale.",
    },
    "sec_products_all": {"ar": "عرض الكتالوج الكامل", "en": "View Full Catalog"},
    "btn_discover_system": {"ar": "اكتشف النظام", "en": "Discover System"},
    "btn_discover_project": {"ar": "اكتشف المشروع", "en": "Explore Project"},

    "sec_services_eyebrow": {"ar": "خدماتنا التقنية", "en": "Our Services"},
    "sec_services_title": {"ar": "هندسة رقمية متكاملة من الفكرة حتى الإطلاق", "en": "End-to-end engineering from concept to launch"},
    "sec_services_all": {"ar": "جميع الخدمات", "en": "All Services"},

    "sec_projects_eyebrow": {"ar": "أعمالنا", "en": "Our Portfolio"},
    "sec_projects_title": {"ar": "مشاريع رقمية بُنيت بدقة وأداء عالٍ", "en": "Digital products crafted for performance"},
    "sec_projects_all": {"ar": "استعراض كافة الأعمال", "en": "View All Projects"},

    "sec_why_eyebrow": {"ar": "لماذا يمن كود؟", "en": "Why Yemen Code?"},
    "sec_why_title": {"ar": "معايير هندسية حديثة تمنحك الثقة والاستمرارية", "en": "Modern engineering standards built for reliability"},
    "sec_tech_eyebrow": {"ar": "التقنيات المستخدمة", "en": "Tech Stack"},
    "sec_tech_title": {"ar": "بيئة تقنية حديثة تضمن الأداء والأمان", "en": "A modern stack built for speed and security"},
    "sec_testimonials_eyebrow": {"ar": "آراء العملاء", "en": "Testimonials"},
    "sec_testimonials_title": {"ar": "شهادات نعتز بها", "en": "Trusted by ambitious teams"},
    "sec_faq_eyebrow": {"ar": "الأسئلة الشائعة", "en": "FAQ"},
    "sec_faq_title": {"ar": "إجابات سريعة قبل أن تبدأ", "en": "Quick answers before you start"},

    # CTA Banner
    "cta_eyebrow": {"ar": "لنبدأ معاً", "en": "Let's Build Together"},
    "cta_title": {"ar": "هل أنت مستعد لإطلاق نظامك القادم؟", "en": "Ready to launch your next system?"},
    "cta_sub": {
        "ar": "تواصل مع فريق يمن كود للحصول على استشارة تقنية وعرض فني ومالي واضح ومناسب لأهداف شركتك.",
        "en": "Connect with the Yemen Code team for a clear technical consultation and tailored proposal.",
    },
    "cta_start": {"ar": "ابدأ مشروعك الآن", "en": "Start Your Project"},

    # Footer
    "footer_quick_links": {"ar": "روابط سريعة", "en": "Quick Links"},
    "footer_support": {"ar": "الدعم والسياسات", "en": "Support & Legal"},
    "footer_contact": {"ar": "معلومات التواصل", "en": "Contact Info"},
    "footer_stack": {"ar": "منصة مبنية بهندسة معيارية • Flask + PostgreSQL", "en": "Modular Platform • Flask + PostgreSQL"},

    # Theme & Lang
    "theme_light": {"ar": "الوضع الفاتح", "en": "Light Mode"},
    "theme_dark": {"ar": "الوضع الداكن", "en": "Dark Mode"},
    "theme_system": {"ar": "وضع النظام", "en": "System Mode"},
    "switch_lang_label": {"ar": "EN", "en": "عربي"},
    "switch_lang_code": {"ar": "en", "en": "ar"},

    # Project detail
    "proj_similar_cta": {"ar": "هل تحتاج إلى نظام مشابه لمشروعك؟", "en": "Need a similar system for your business?"},
    "proj_request_custom": {"ar": "اطلب تطوير نظام مخصص", "en": "Request Custom Build"},
    "proj_whatsapp": {"ar": "تواصل عبر واتساب", "en": "Chat on WhatsApp"},
}


def get_current_lang() -> str:
    if not has_request_context():
        return DEFAULT_LANG
    lang = session.get("lang")
    if lang in SUPPORTED_LANGS:
        return lang
    cookie_lang = request.cookies.get("yc_lang")
    if cookie_lang in SUPPORTED_LANGS:
        return cookie_lang
    return DEFAULT_LANG


def get_dir(lang: str | None = None) -> str:
    active = lang or get_current_lang()
    return "rtl" if active == "ar" else "ltr"


def translate(key: str, default: str | None = None) -> str:
    lang = get_current_lang()
    entry = TRANSLATIONS.get(key)
    if entry:
        return entry.get(lang) or entry.get(DEFAULT_LANG) or key
    return default if default is not None else key
