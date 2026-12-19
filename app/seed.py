from app.extensions import db
from app.models import (
    Faq,
    FaqCategory,
    Inquiry,
    Permission,
    Product,
    ProductCategory,
    ProductFeature,
    ProductTechnology,
    Project,
    ProjectCategory,
    Role,
    Service,
    ServiceFeature,
    SocialLink,
    Testimonial,
)
from app.services.settings import DEFAULT_SETTINGS, set_setting

PERMISSIONS_SEED = [
    ("dashboard.view", "عرض لوحة التحكم", "dashboard"),
    ("products.manage", "إدارة المنتجات والتصنيفات", "products"),
    ("projects.manage", "إدارة المشاريع", "projects"),
    ("services.manage", "إدارة الخدمات", "services"),
    ("inquiries.manage", "إدارة طلبات العملاء (CRM)", "inquiries"),
    ("content.manage", "إدارة المحتوى والإعدادات", "content"),
    ("media.manage", "إدارة الوسائط والملفات", "media"),
    ("users.manage", "إدارة المستخدمين والأدوار", "users"),
    ("logs.view", "عرض سجل النشاطات", "logs"),
]


def init_rbac():
    """Idempotently seed permissions and core roles."""
    perms_map = {}
    for code, name, module in PERMISSIONS_SEED:
        perm = Permission.query.filter_by(code=code).first()
        if not perm:
            perm = Permission(code=code, name=name, module=module)
            db.session.add(perm)
            db.session.flush()
        perms_map[code] = perm

    roles_spec = [
        ("مدير النظام", "admin", "صلاحيات كاملة لإدارة المنصة", list(perms_map.keys())),
        (
            "محرر محتوى",
            "editor",
            "إدارة المنتجات والمشاريع والخدمات والمحتوى والوسائط",
            ["dashboard.view", "products.manage", "projects.manage", "services.manage", "content.manage", "media.manage"],
        ),
        (
            "مسؤول مبيعات",
            "sales",
            "متابعة طلبات العملاء والاستفسارات",
            ["dashboard.view", "inquiries.manage"],
        ),
    ]

    for name, slug, desc, perm_codes in roles_spec:
        role = Role.query.filter_by(slug=slug).first()
        if not role:
            role = Role(name=name, slug=slug, description=desc, is_system=True)
            db.session.add(role)
            db.session.flush()
        for code in perm_codes:
            p = perms_map[code]
            if p not in role.permissions:
                role.permissions.append(p)

    db.session.commit()


def seed_demo_data():
    """Idempotently populate realistic Arabic demo data clearly flagged with is_demo=True."""
    init_rbac()

    # Settings
    for key, (val, group, label, vtype) in DEFAULT_SETTINGS.items():
        set_setting(key, val, group, label, vtype)

    # Social links
    if SocialLink.query.count() == 0:
        db.session.add_all([
            SocialLink(platform="github", label="GitHub", url="https://github.com/yemen-code", icon="github", display_order=1),
            SocialLink(platform="linkedin", label="LinkedIn", url="https://linkedin.com/company/yemen-code", icon="linkedin", display_order=2),
            SocialLink(platform="x", label="X (Twitter)", url="https://x.com/yemencode", icon="twitter", display_order=3),
            SocialLink(platform="whatsapp", label="WhatsApp", url="https://wa.me/967770000000", icon="message-circle", display_order=4),
        ])

    # Product Categories
    prod_cats_data = [
        ("أنظمة ERP والمحاسبة", "erp-accounting", "أنظمة إدارة الموارد والمحاسبة والمستودعات", "layers"),
        ("أنظمة العيادات والصحة", "healthcare-systems", "حلول متكاملة للمراكز الطبية والعيادات", "heart-pulse"),
        ("المنصات التجارية والمتاجر", "ecommerce-platforms", "متاجر إلكترونية ومنصات بيع متعددة البائعين", "shopping-bag"),
        ("أنظمة التعليم والإدارة", "education-management", "منصات المدارس والجامعات ومعاهد التدريب", "graduation-cap"),
    ]
    prod_cats = {}
    for idx, (name, slug, desc, icon) in enumerate(prod_cats_data, 1):
        cat = ProductCategory.query.filter_by(slug=slug).first()
        if not cat:
            cat = ProductCategory(name=name, slug=slug, description=desc, icon=icon, display_order=idx)
            db.session.add(cat)
            db.session.flush()
        prod_cats[slug] = cat

    # Demo Products (clearly marked is_demo=True)
    demo_products = [
        {
            "name": "يمن كود ERP Pro",
            "slug": "yemen-code-erp-pro",
            "cat": "erp-accounting",
            "tagline": "نظام متكامل لإدارة المحاسبة والمخزون والمبيعات والموارد البشرية",
            "short_description": "منظومة سحابية ومحلية لإدارة الشركات المتوسطة والكبيرة مع تقارير مالية فورية وصلاحيات دقيقة متعددة الفروع.",
            "full_description": "صُمم نظام يمن كود ERP Pro ليغطي الدورة التشغيلية الكاملة للشركات التجارية والخدمية. يضم وحدات المحاسبة المالية، المبيعات والفوترة، المشتريات، المستودعات المتعددة، إدارة العملاء، والموارد البشرية ضمن واجهة عربية عصرية تدعم العمل على الويب والشبكات المحلية.",
            "requirements": "خادم Linux أو Windows، قاعدة بيانات PostgreSQL 14+، ذاكرة 4GB على الأقل، أو استضافة سحابية مُدارة من يمن كود.",
            "license_type": "ترخيص سنوي أو دائم للمؤسسة",
            "price": 1800,
            "price_label": "يبدأ من 1,800$",
            "availability": "available",
            "version": "v3.2",
            "is_featured": True,
            "cover_image": "images/demo-erp.svg",
            "features": [
                ("محاسبة مالية متقدمة", "شجرة حسابات مرنة، قيود يومية تلقائية، وميزانيات فورية."),
                ("إدارة الفروع والمستودعات", "تتبع المخزون بين الفروع مع تنبيهات نفاد الكميات."),
                ("فوترة وضرائب", "إصدار فواتير احترافية وتصدير PDF وExcel بضغطة زر."),
                ("صلاحيات وتدقيق", "نظام أدوار دقيق مع سجل كامل لكل عملية داخل النظام."),
            ],
            "techs": ["Python", "Flask", "PostgreSQL", "Bootstrap 5", "Chart.js"],
        },
        {
            "name": "ميديكير كلينك | MediCare",
            "slug": "medicare-clinic-system",
            "cat": "healthcare-systems",
            "tagline": "إدارة ذكية للعيادات والمراكز الطبية والملفات الإلكترونية",
            "short_description": "نظام طبي شامل لتنظيم المواعيد، الملفات الصحية للمرضى، الوصفات الطبية، والفوترة مع لوحة متابعة للأطباء.",
            "full_description": "يوفر ميديكير كلينك تجربة سلسة لموظفي الاستقبال والأطباء والإدارة. يقلل أوقات الانتظار، يحفظ تاريخ المريض الطبي بأمان، ويوفر تقارير يومية للإيرادات وحركة العيادات.",
            "requirements": "متصفح حديث، اتصال شبكة محلية أو سحابية، دعم طابعات الإيصالات.",
            "license_type": "ترخيص سنوي للعيادة / المركز",
            "price": 950,
            "price_label": "950$ / سنة",
            "availability": "available",
            "version": "v2.4",
            "is_featured": True,
            "cover_image": "images/demo-clinic.svg",
            "features": [
                ("جدولة المواعيد الذكية", "إدارة حجوزات الأطباء مع تذكيرات فورية."),
                ("الملف الطبي الإلكتروني", "سجل الزيارات، التشخيصات، التحاليل، والوصفات."),
                ("المختبر والصيدلية", "ربط مباشر بين العيادة والمختبر وصرف الأدوية."),
            ],
            "techs": ["Python", "PostgreSQL", "REST API", "Alpine.js"],
        },
        {
            "name": "تجارة بلس | Tijara Plus",
            "slug": "tijara-plus-ecommerce",
            "cat": "ecommerce-platforms",
            "tagline": "منصة متاجر إلكترونية سريعة تدعم الدفع المحلي وتطبيقات الجوال",
            "short_description": "أطلق متجرك الإلكتروني بتجربة مستخدم فاخرة ولوحة تحكم لإدارة المنتجات والطلبات والشحن والتقارير.",
            "full_description": "منصة تجارة إلكترونية قابلة للتخصيص الكامل باللغة العربية مع دعم RTL، كوبونات الخصم، إدارة المخزون، ربط بوابات الدفع، وتحسين كامل لمحركات البحث SEO.",
            "requirements": "استضافة سحابية، شهادة SSL، نطاق خاص بالمتجر.",
            "license_type": "ترخيص تجاري مع تخصيص الهوية",
            "price": 1200,
            "price_label": "يبدأ من 1,200$",
            "availability": "available",
            "version": "v2.0",
            "is_featured": True,
            "cover_image": "images/demo-store.svg",
            "features": [
                ("تصميم سريع متجاوب", "أولوية لتجربة الهاتف لتحقيق أعلى معدل تحويل."),
                ("إدارة الطلبات والشحن", "متابعة حالة كل طلب من الاستلام حتى التسليم."),
                ("جاهز لمحركات البحث", "روابط نظيفة وبيانات مهيكلة للمنتجات."),
            ],
            "techs": ["Python", "Flask", "PostgreSQL", "Redis", "Tailwind/CSS"],
        },
        {
            "name": "أكاديمي سمارت | Academy Smart",
            "slug": "academy-smart-lms",
            "cat": "education-management",
            "tagline": "منظومة إدارة المدارس والمعاهد والتعلم الإلكتروني",
            "short_description": "إدارة الطلاب، المعلمين، الجداول الدراسية، الاختبارات، والرسوم مع بوابة خاصة لأولياء الأمور.",
            "full_description": "يساعد أكاديمي سمارت المؤسسات التعليمية على أتمتة الأعمال الإدارية والمالية ومتابعة الأداء الأكاديمي للطلاب من خلال تقارير ورسوم بيانية واضحة.",
            "requirements": "متصفح ويب حديث، خادم سحابي أو محلي.",
            "license_type": "ترخيص سنوي حسب عدد الطلاب",
            "price": 1400,
            "price_label": "يبدأ من 1,400$",
            "availability": "custom_order",
            "version": "v1.8",
            "is_featured": True,
            "cover_image": "images/demo-academy.svg",
            "features": [
                ("شؤون الطلاب والقبول", "ملفات كاملة للطلاب وحضور وغياب يومي."),
                ("الاختبارات والدرجات", "إصدار الشهادات والتقارير الفصلية تلقائياً."),
                ("الرسوم والمحاسبة", "متابعة الأقساط والإشعارات المالية."),
            ],
            "techs": ["Python", "PostgreSQL", "JavaScript ES6+", "Chart.js"],
        },
    ]

    for idx, pdata in enumerate(demo_products, 1):
        if Product.query.filter_by(slug=pdata["slug"]).first():
            continue
        p = Product(
            category_id=prod_cats[pdata["cat"]].id,
            name=pdata["name"],
            slug=pdata["slug"],
            tagline=pdata["tagline"],
            short_description=pdata["short_description"],
            full_description=pdata["full_description"],
            requirements=pdata["requirements"],
            license_type=pdata["license_type"],
            price=pdata["price"],
            price_label=pdata["price_label"],
            availability=pdata["availability"],
            version=pdata["version"],
            cover_image=pdata["cover_image"],
            is_featured=pdata["is_featured"],
            is_published=True,
            is_demo=True,
            has_trial=True,
            display_order=idx,
        )
        db.session.add(p)
        db.session.flush()
        for f_idx, (ftitle, fdesc) in enumerate(pdata["features"], 1):
            db.session.add(ProductFeature(product_id=p.id, title=ftitle, description=fdesc, display_order=f_idx))
        for t_idx, tech in enumerate(pdata["techs"], 1):
            db.session.add(ProductTechnology(product_id=p.id, name=tech, display_order=t_idx))

    # Services
    if Service.query.count() == 0:
        services_data = [
            ("تطوير الأنظمة الإدارية وERP", "erp-development", "بناء أنظمة مخصصة للمحاسبة والمخزون والموارد البشرية وإدارة العمليات.", "layers", [
                ("تحليل دقيق للاحتياج", "دراسة سير العمل داخل مؤسستك قبل كتابة سطر كود واحد."),
                ("أمان وصلاحيات متقدمة", "تحكم كامل بالوصول وتشفير البيانات وسجلات تدقيق."),
            ]),
            ("تطوير تطبيقات الويب", "web-applications", "منصات SaaS ومواقع شركات ولوحات تحكم تفاعلية عالية الأداء.", "globe", [
                ("بنية معيارية قابلة للتوسع", "كود نظيف يسهل تطويره وصيانته مستقبلاً."),
                ("متوافق مع جميع الأجهزة", "تجربة ممتازة على الهاتف واللوحي والحاسوب."),
            ]),
            ("تطوير تطبيقات الجوال", "mobile-apps", "تطبيقات Android وiOS عصرية مترابطة مع أنظمتك السحابية.", "smartphone", [
                ("واجهات سريعة وجذابة", "تجربة مستخدم سلسة مع دعم كامل للغة العربية."),
                ("إشعارات وربط API", "تكامل فوري مع لوحة الإدارة وقواعد البيانات."),
            ]),
            ("تصميم واجهات المستخدم UI/UX", "ui-ux-design", "تصميم تجارب رقمية حديثة تركز على الوضوح والتحويل التجاري.", "palette", [
                ("نماذج تفاعلية قبل التطوير", "اعتماد الشكل وتجربة الاستخدام مبكراً."),
                ("هوية بصرية متسقة", "نظام تصميم موحد يدعم الوضعين الداكن والفاتح."),
            ]),
            ("الاستشارات والتحول الرقمي", "digital-consulting", "تقييم البنية التقنية الحالية ووضع خارطة طريق للتحول الرقمي.", "compass", [
                ("تحسين الأداء والأمان", "مراجعة الأنظمة القائمة وسد الثغرات."),
                ("اختيار التقنيات الأنسب", "قرارات هندسية توفر الوقت والتكلفة."),
            ]),
            ("الاستضافة والدعم الفني", "hosting-support", "تشغيل الأنظمة على خوادم آمنة مع نسخ احتياطي ودعم مستمر.", "shield-check", [
                ("مراقبة واستمرارية", "متابعة استقرار الخوادم وقواعد البيانات."),
                ("صيانة وتحديثات دورية", "حماية مستمرة ضد الثغرات التقنية."),
            ]),
        ]
        for idx, (title, slug, desc, icon, feats) in enumerate(services_data, 1):
            s = Service(
                title=title,
                slug=slug,
                short_description=desc,
                full_description=desc,
                icon=icon,
                display_order=idx,
                is_featured=True,
                is_demo=True,
            )
            db.session.add(s)
            db.session.flush()
            for fi, (ft, fd) in enumerate(feats, 1):
                db.session.add(ServiceFeature(service_id=s.id, title=ft, description=fd, display_order=fi))

    # Project Categories & Projects (demo)
    proj_cats_data = [
        ("أنظمة مؤسسية", "enterprise"),
        ("مواقع ومنصات ويب", "web-platforms"),
        ("تطبيقات جوال", "mobile-apps"),
    ]
    proj_cats = {}
    for idx, (name, slug) in enumerate(proj_cats_data, 1):
        c = ProjectCategory.query.filter_by(slug=slug).first()
        if not c:
            c = ProjectCategory(name=name, slug=slug, display_order=idx)
            db.session.add(c)
            db.session.flush()
        proj_cats[slug] = c

    demo_projects = [
        (
            "منصة إدارة سلاسل الإمداد لشركة تجارية (نموذج تجريبي)",
            "supply-chain-demo",
            "enterprise",
            "شركة النور للتجارة (مثال)",
            "توحيد عمليات المستودعات والشحن والموردين في لوحة تحكم واحدة فورية.",
            "كانت البيانات موزعة بين ملفات إكسل متعددة مما يسبب أخطاء في الجرد وتأخراً في تلبية الطلبات.",
            "تم بناء منصة ويب مترابطة مع قاعدة PostgreSQL توفر تحديثاً لحظياً للمخزون وتقارير آلية للموردين.",
            "Python, Flask, PostgreSQL, Chart.js",
            "images/demo-project-1.svg",
            True,
        ),
        (
            "بوابة حجز خدمات طبية واستشارات عن بُعد (نموذج تجريبي)",
            "telehealth-portal-demo",
            "web-platforms",
            "مجمع الشفاء الطبي (مثال)",
            "منصة رقمية متكاملة لحجز المواعيد وإدارة ملفات المراجعين ومتابعة الاستشارات.",
            "ازدحام الاتصال الهاتفي وصعوبة تنظيم جداول الأطباء عبر عدة عيادات.",
            "تطوير بوابة متجاوبة باللغة العربية تتيح الحجز الإلكتروني خلال ثوانٍ مع إشعارات فورية للإدارة.",
            "Flask, PostgreSQL, JavaScript ES6+, REST API",
            "images/demo-project-2.svg",
            True,
        ),
        (
            "تطبيق ولاء ومبيعات ميدانية للمندوبين (نموذج تجريبي)",
            "field-sales-demo",
            "mobile-apps",
            "مؤسسة الريادة (مثال)",
            "تمكين مندوبي المبيعات من تسجيل الطلبات وإصدار الفواتير ومتابعة العملاء ميدانياً.",
            "تأخر وصول طلبات الفروع والمندوبين إلى الإدارة المالية وصعوبة تتبع التحصيلات.",
            "تطبيق متكامل مع لوحة إدارة مركزية لمزامنة الفواتير والأرصدة لحظياً.",
            "Flutter, Python API, PostgreSQL, Docker",
            "images/demo-project-3.svg",
            True,
        ),
    ]
    for idx, (title, slug, cat_slug, client, summary, problem, solution, techs, cover, featured) in enumerate(demo_projects, 1):
        if Project.query.filter_by(slug=slug).first():
            continue
        db.session.add(
            Project(
                category_id=proj_cats[cat_slug].id,
                title=title,
                slug=slug,
                client_name=client,
                summary=summary,
                problem=problem,
                solution=solution,
                technologies=techs,
                cover_image=cover,
                status="completed",
                is_featured=featured,
                is_published=True,
                is_demo=True,
                display_order=idx,
            )
        )

    # Testimonials (demo)
    if Testimonial.query.count() == 0:
        db.session.add_all([
            Testimonial(
                client_name="أ. محمد العولقي (رأي تجريبي)",
                client_role="المدير التنفيذي",
                company_name="مجموعة التطوير التجارية",
                content="النظام الذي طورته لنا يمن كود اختصر أكثر من نصف وقت العمل اليومي في المستودعات والمحاسبة، والدعم الفني سريع ومحترف.",
                rating=5,
                display_order=1,
                is_demo=True,
            ),
            Testimonial(
                client_name="د. سارة الحمادي (رأي تجريبي)",
                client_role="مديرة المركز",
                company_name="مركز العناية الطبي",
                content="واجهة سهلة جداً ومناسبة للفريق، وأصبح تنظيم المواعيد وملفات المرضى أكثر دقة واحترافية مما انعكس على رضا المراجعين.",
                rating=5,
                display_order=2,
                is_demo=True,
            ),
            Testimonial(
                client_name="م. خالد اليافعي (رأي تجريبي)",
                client_role="مدير العمليات",
                company_name="منصة أفق للتجارة",
                content="أعجبنا التزام الفريق بالموعد وجودة الكود والأمان العالي. المنصة تعمل بسلاسة ممتازة على الهواتف والحواسيب.",
                rating=5,
                display_order=3,
                is_demo=True,
            ),
        ])

    # FAQs
    if FaqCategory.query.count() == 0:
        fc_gen = FaqCategory(name="أسئلة عامة", slug="general", display_order=1)
        fc_lic = FaqCategory(name="التراخيص والأسعار", slug="licensing", display_order=2)
        fc_sup = FaqCategory(name="الدعم الفني والتنفيذ", slug="support", display_order=3)
        db.session.add_all([fc_gen, fc_lic, fc_sup])
        db.session.flush()

        db.session.add_all([
            Faq(
                category_id=fc_gen.id,
                question="هل تقدمون أنظمة جاهزة أم مشاريع مخصصة فقط؟",
                answer="نقدم المسارين معاً: منتجات وأنظمة برمجية جاهزة قابلة للتخصيص السريع، كما نصمم ونطور مشاريع مخصصة بالكامل حسب طبيعة عمل مؤسستك.",
                is_featured=True,
                display_order=1,
                is_demo=True,
            ),
            Faq(
                category_id=fc_lic.id,
                question="كيف يتم تحديد تكلفة النظام أو المشروع المخصص؟",
                answer="تعتمد التكلفة على حجم الوحدات المطلوبة، عدد المستخدمين، وخيار الاستضافة (سحابي أو محلي). يمكنك إرسال طلب عرض سعر وسنقدم لك عرضاً فنياً ومالياً واضحاً.",
                is_featured=True,
                display_order=2,
                is_demo=True,
            ),
            Faq(
                category_id=fc_sup.id,
                question="هل يتوفر دعم فني وتدريب بعد تسليم النظام؟",
                answer="نعم، نقدم تدريباً عملياً لفريقك ودعماً فنياً مستمراً مع خطط صيانة وتحديثات دورية لضمان استقرار النظام وأمانه.",
                is_featured=True,
                display_order=3,
                is_demo=True,
            ),
            Faq(
                category_id=fc_gen.id,
                question="هل يمكن طلب عرض تجريبي (Demo) قبل الشراء؟",
                answer="بالتأكيد! من صفحة أي منتج يمكنك النقر على «طلب عرض تجريبي» وسينسق فريقنا معك جلسة تعريفية مباشرة بالنظام.",
                is_featured=True,
                display_order=4,
                is_demo=True,
            ),
        ])

    # Sample demo inquiry
    if Inquiry.query.count() == 0:
        first_prod = Product.query.first()
        db.session.add(
            Inquiry(
                reference_code="YC-DEMO-0001",
                full_name="طلب تجريبي - شركة مثال",
                phone="+967770000001",
                email="client@example.com",
                company_name="شركة مثال للتجارة",
                inquiry_type="demo",
                status="new",
                subject="طلب تجربة نظام ERP Pro",
                message="هذا سجل تجريبي لتوضيح شكل وصول طلبات العملاء داخل نظام إدارة الطلبات (CRM).",
                product_id=first_prod.id if first_prod else None,
                source_page="/products/yemen-code-erp-pro",
            )
        )

    db.session.commit()
