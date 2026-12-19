from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import (
    BooleanField,
    DateField,
    DecimalField,
    IntegerField,
    PasswordField,
    SelectField,
    SelectMultipleField,
    StringField,
    SubmitField,
    TextAreaField,
)
from wtforms.validators import DataRequired, Email, Length, NumberRange, Optional, URL


class CategoryForm(FlaskForm):
    name = StringField("اسم التصنيف", validators=[DataRequired(), Length(max=120)])
    slug = StringField("الرابط المختصر (Slug)", validators=[Optional(), Length(max=140)])
    description = TextAreaField("الوصف", validators=[Optional(), Length(max=400)])
    icon = StringField("أيقونة Lucide", default="box", validators=[Optional(), Length(max=60)])
    display_order = IntegerField("الترتيب", default=0, validators=[Optional()])
    is_active = BooleanField("نشط", default=True)
    submit = SubmitField("حفظ التصنيف")


class ProductForm(FlaskForm):
    name = StringField("اسم المنتج", validators=[DataRequired(), Length(max=180)])
    slug = StringField("الرابط (Slug)", validators=[Optional(), Length(max=200)])
    category_id = SelectField("التصنيف", coerce=int, validators=[Optional()])
    tagline = StringField("جملة تسويقية مختصرة", validators=[Optional(), Length(max=220)])
    short_description = TextAreaField("وصف مختصر", validators=[DataRequired(), Length(max=500)])
    full_description = TextAreaField("الوصف التفصيلي", validators=[Optional()])
    requirements = TextAreaField("المتطلبات التشغيلية", validators=[Optional()])
    license_type = StringField("نوع الترخيص", validators=[Optional(), Length(max=100)])
    price = DecimalField("السعر (اختياري)", places=2, validators=[Optional(), NumberRange(min=0)])
    currency = SelectField(
        "العملة",
        choices=[("USD", "USD"), ("YER", "YER"), ("SAR", "SAR")],
        default="USD",
    )
    price_label = StringField("نص السعر البديل (مثل: يبدأ من 900$)", validators=[Optional(), Length(max=100)])
    availability = SelectField(
        "حالة التوفر",
        choices=[
            ("available", "متوفر الآن"),
            ("coming_soon", "قريباً"),
            ("custom_order", "حسب الطلب"),
            ("discontinued", "غير متاح"),
        ],
        default="available",
    )
    version = StringField("الإصدار", validators=[Optional(), Length(max=40)])
    video_url = StringField("رابط فيديو توضيحي", validators=[Optional(), Length(max=400)])
    demo_url = StringField("رابط العرض التجريبي", validators=[Optional(), Length(max=400)])
    cover_file = FileField(
        "صورة الغلاف",
        validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp", "gif"], "صورة غير مدعومة.")],
    )
    features_text = TextAreaField(
        "المميزات (ميزة في كل سطر: العنوان | الوصف)",
        validators=[Optional()],
    )
    technologies_text = StringField(
        "التقنيات المستخدمة (مفصولة بفاصلة)",
        validators=[Optional(), Length(max=500)],
    )
    display_order = IntegerField("الترتيب", default=0, validators=[Optional()])
    is_featured = BooleanField("منتج مميز")
    is_published = BooleanField("منشور", default=True)
    has_trial = BooleanField("يدعم طلب عرض تجريبي", default=True)
    is_demo = BooleanField("بيانات تجريبية (Demo)")
    meta_title = StringField("عنوان SEO", validators=[Optional(), Length(max=180)])
    meta_description = TextAreaField("وصف SEO", validators=[Optional(), Length(max=320)])
    submit = SubmitField("حفظ المنتج")


class ProjectForm(FlaskForm):
    title = StringField("اسم المشروع", validators=[DataRequired(), Length(max=180)])
    slug = StringField("الرابط (Slug)", validators=[Optional(), Length(max=200)])
    category_id = SelectField("تصنيف المشروع", coerce=int, validators=[Optional()])
    project_type = StringField("نوع المشروع (مثال: نظام ERP / منصة ويب)", validators=[Optional(), Length(max=100)])
    client_name = StringField("الجهة المستفيدة / العميل", validators=[Optional(), Length(max=150)])
    show_client_name = BooleanField("عرض اسم الجهة المستفيدة للعامة", default=True)
    completion_date = DateField("تاريخ التنفيذ", format="%Y-%m-%d", validators=[Optional()])
    development_duration = StringField("مدة التطوير (مثال: 3 أشهر)", validators=[Optional(), Length(max=100)])
    supported_platforms = StringField("المنصات المدعومة (مثال: Web, Android, iOS)", validators=[Optional(), Length(max=200)])
    summary = TextAreaField("وصف مختصر", validators=[DataRequired(), Length(max=500)])
    overview = TextAreaField("نبذة تفصيلية عن المشروع (Rich Text)", validators=[Optional()])
    problem = TextAreaField("المشكلة والتحديات (Rich Text)", validators=[Optional()])
    solution = TextAreaField("ملخص الحل المقدم (Rich Text)", validators=[Optional()])
    solutions_text = TextAreaField(
        "الحلول التي يقدمها المشروع (سطر لكل حل: العنوان | الوصف | اسم الأيقونة)",
        validators=[Optional()],
    )
    features_text = TextAreaField(
        "المميزات الرئيسية (سطر لكل ميزة: العنوان | الوصف | اسم الأيقونة)",
        validators=[Optional()],
    )
    technologies = StringField("التقنيات المستخدمة (مفصولة بفاصلة)", validators=[Optional(), Length(max=500)])
    project_url = StringField("رابط المشروع الخارجي", validators=[Optional(), URL(message="يرجى إدخال رابط يبدأ بـ http:// أو https://"), Length(max=400)])
    status = SelectField(
        "حالة المشروع",
        choices=[
            ("completed", "مكتمل"),
            ("in_progress", "قيد التنفيذ"),
            ("maintenance", "صيانة وتطوير"),
        ],
        default="completed",
    )
    thumbnail_file = FileField(
        "صورة مصغرة (Thumbnail)",
        validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp", "gif"], "صورة غير مدعومة.")],
    )
    cover_file = FileField(
        "صورة الغلاف الرئيسية (Cover)",
        validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp", "gif"], "صورة غير مدعومة.")],
    )
    display_order = IntegerField("الترتيب", default=0, validators=[Optional()])
    is_featured = BooleanField("تمييز المشروع كمشروع رئيسي")
    is_published = BooleanField("منشور", default=True)
    is_demo = BooleanField("بيانات تجريبية (Demo)")
    meta_title = StringField("عنوان SEO", validators=[Optional(), Length(max=180)])
    meta_description = TextAreaField("وصف SEO", validators=[Optional(), Length(max=320)])
    submit = SubmitField("حفظ المشروع")


class ServiceForm(FlaskForm):
    title = StringField("اسم الخدمة", validators=[DataRequired(), Length(max=160)])
    slug = StringField("الرابط (Slug)", validators=[Optional(), Length(max=180)])
    short_description = TextAreaField("وصف مختصر", validators=[DataRequired(), Length(max=400)])
    full_description = TextAreaField("وصف تفصيلي", validators=[Optional()])
    icon = StringField("أيقونة Lucide", default="code-2", validators=[Optional(), Length(max=60)])
    cover_file = FileField(
        "صورة الخدمة (اختياري)",
        validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp", "gif"], "صورة غير مدعومة.")],
    )
    features_text = TextAreaField("مزايا الخدمة (سطر لكل ميزة: العنوان | الوصف)", validators=[Optional()])
    display_order = IntegerField("الترتيب", default=0, validators=[Optional()])
    is_featured = BooleanField("مميزة في الرئيسية", default=True)
    is_active = BooleanField("نشطة", default=True)
    meta_title = StringField("عنوان SEO", validators=[Optional(), Length(max=180)])
    meta_description = TextAreaField("وصف SEO", validators=[Optional(), Length(max=320)])
    submit = SubmitField("حفظ الخدمة")


class FaqForm(FlaskForm):
    category_id = SelectField("التصنيف", coerce=int, validators=[Optional()])
    product_id = SelectField("مرتبط بمنتج (اختياري)", coerce=int, validators=[Optional()])
    question = StringField("السؤال", validators=[DataRequired(), Length(max=300)])
    answer = TextAreaField("الإجابة", validators=[DataRequired()])
    display_order = IntegerField("الترتيب", default=0, validators=[Optional()])
    is_featured = BooleanField("عرض في الرئيسية")
    is_active = BooleanField("نشط", default=True)
    submit = SubmitField("حفظ السؤال")


class TestimonialForm(FlaskForm):
    client_name = StringField("اسم العميل", validators=[DataRequired(), Length(max=140)])
    client_role = StringField("المسمى الوظيفي", validators=[Optional(), Length(max=140)])
    company_name = StringField("الشركة / الجهة", validators=[Optional(), Length(max=160)])
    content = TextAreaField("نص الرأي", validators=[DataRequired()])
    rating = IntegerField("التقييم (1-5)", default=5, validators=[DataRequired(), NumberRange(min=1, max=5)])
    display_order = IntegerField("الترتيب", default=0, validators=[Optional()])
    is_active = BooleanField("نشط", default=True)
    is_demo = BooleanField("بيانات تجريبية (Demo)")
    submit = SubmitField("حفظ التقييم")


class SocialLinkForm(FlaskForm):
    platform = StringField("المنصة", validators=[DataRequired(), Length(max=60)])
    label = StringField("الاسم الظاهر", validators=[DataRequired(), Length(max=100)])
    url = StringField("الرابط", validators=[DataRequired(), URL(message="رابط غير صالح."), Length(max=400)])
    icon = StringField("أيقونة Lucide", default="globe", validators=[DataRequired(), Length(max=60)])
    display_order = IntegerField("الترتيب", default=0, validators=[Optional()])
    is_active = BooleanField("نشط", default=True)
    submit = SubmitField("حفظ الرابط")


class InquiryStatusForm(FlaskForm):
    status = SelectField(
        "حالة الطلب",
        choices=[
            ("new", "جديد"),
            ("reviewing", "قيد المراجعة"),
            ("contacted", "تم التواصل"),
            ("in_progress", "قيد التنفيذ"),
            ("completed", "مكتمل"),
            ("rejected", "مرفوض"),
        ],
        validators=[DataRequired()],
    )
    submit = SubmitField("تحديث الحالة")


class InquiryNoteForm(FlaskForm):
    content = TextAreaField("ملاحظة داخلية", validators=[DataRequired(), Length(min=2, max=2000)])
    submit = SubmitField("إضافة ملاحظة")


class UserForm(FlaskForm):
    full_name = StringField("الاسم الكامل", validators=[DataRequired(), Length(max=120)])
    username = StringField("اسم المستخدم", validators=[DataRequired(), Length(min=3, max=64)])
    email = StringField("البريد الإلكتروني", validators=[DataRequired(), Email(), Length(max=180)])
    phone = StringField("رقم الهاتف", validators=[Optional(), Length(max=40)])
    role_id = SelectField("الدور الوظيفي", coerce=int, validators=[Optional()])
    password = PasswordField("كلمة المرور", validators=[Optional(), Length(min=8, max=128)])
    is_active = BooleanField("حساب نشط", default=True)
    is_superadmin = BooleanField("صلاحية مدير عام (Superadmin)")
    submit = SubmitField("حفظ المستخدم")


class RoleForm(FlaskForm):
    name = StringField("اسم الدور", validators=[DataRequired(), Length(max=80)])
    slug = StringField("المعرف (Slug)", validators=[Optional(), Length(max=80)])
    description = StringField("الوصف", validators=[Optional(), Length(max=255)])
    permission_ids = SelectMultipleField("الصلاحيات", coerce=int)
    submit = SubmitField("حفظ الدور")
