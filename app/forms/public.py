from flask_wtf import FlaskForm
from wtforms import HiddenField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional


class InquiryForm(FlaskForm):
    # Honeypot anti-spam field (must remain empty)
    website = StringField("Website", validators=[Optional(), Length(max=200)])

    full_name = StringField(
        "الاسم الكامل",
        validators=[DataRequired(message="يرجى إدخال اسمك الكامل."), Length(min=2, max=140)],
    )
    phone = StringField(
        "رقم الهاتف / واتساب",
        validators=[DataRequired(message="يرجى إدخال رقم الهاتف للتواصل."), Length(min=7, max=40)],
    )
    email = StringField(
        "البريد الإلكتروني (اختياري)",
        validators=[Optional(), Email(message="يرجى إدخال بريد إلكتروني صحيح."), Length(max=180)],
    )
    company_name = StringField(
        "اسم الشركة أو الجهة (اختياري)",
        validators=[Optional(), Length(max=160)],
    )
    inquiry_type = SelectField(
        "نوع الطلب",
        choices=[
            ("general", "استفسار عام"),
            ("purchase", "طلب شراء نظام/منتج"),
            ("demo", "طلب عرض تجريبي"),
            ("custom_project", "طلب مشروع مخصص"),
        ],
        default="general",
        validators=[DataRequired()],
    )
    subject = StringField(
        "موضوع الرسالة",
        validators=[Optional(), Length(max=200)],
    )
    budget_range = SelectField(
        "الميزانية التقديرية (اختياري)",
        choices=[
            ("", "غير محددة بعد"),
            ("أقل من 1,500$", "أقل من 1,500$"),
            ("1,500$ - 5,000$", "1,500$ - 5,000$"),
            ("5,000$ - 15,000$", "5,000$ - 15,000$"),
            ("أكثر من 15,000$", "أكثر من 15,000$"),
        ],
        validators=[Optional()],
    )
    timeline = SelectField(
        "الإطار الزمني المتوقع (اختياري)",
        choices=[
            ("", "مرن"),
            ("أقل من شهر", "أقل من شهر"),
            ("1 - 3 أشهر", "1 - 3 أشهر"),
            ("3 - 6 أشهر", "3 - 6 أشهر"),
            ("أكثر من 6 أشهر", "أكثر من 6 أشهر"),
        ],
        validators=[Optional()],
    )
    message = TextAreaField(
        "تفاصيل الطلب أو الرسالة",
        validators=[
            DataRequired(message="يرجى كتابة تفاصيل طلبك أو استفسارك."),
            Length(min=10, max=4000, message="يرجى كتابة تفاصيل كافية (10 أحرف على الأقل)."),
        ],
    )
    product_id = HiddenField(validators=[Optional()])
    submit = SubmitField("إرسال الطلب")
