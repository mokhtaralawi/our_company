from flask_wtf import FlaskForm
from wtforms import BooleanField, PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, EqualTo, Length


class LoginForm(FlaskForm):
    identifier = StringField(
        "اسم المستخدم أو البريد الإلكتروني",
        validators=[DataRequired(message="هذا الحقل مطلوب."), Length(max=180)],
    )
    password = PasswordField(
        "كلمة المرور",
        validators=[DataRequired(message="يرجى إدخال كلمة المرور."), Length(max=128)],
    )
    remember = BooleanField("تذكرني")
    submit = SubmitField("تسجيل الدخول")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField(
        "كلمة المرور الحالية",
        validators=[DataRequired(message="يرجى إدخال كلمة المرور الحالية.")],
    )
    new_password = PasswordField(
        "كلمة المرور الجديدة",
        validators=[
            DataRequired(message="يرجى إدخال كلمة المرور الجديدة."),
            Length(min=8, max=128, message="يجب أن تتكون كلمة المرور من 8 أحرف على الأقل."),
        ],
    )
    confirm_password = PasswordField(
        "تأكيد كلمة المرور الجديدة",
        validators=[
            DataRequired(message="يرجى تأكيد كلمة المرور الجديدة."),
            EqualTo("new_password", message="كلمتا المرور غير متطابقتين."),
        ],
    )
    submit = SubmitField("تحديث كلمة المرور")
