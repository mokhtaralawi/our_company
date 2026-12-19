from urllib.parse import urlparse
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from app.extensions import db, limiter
from app.forms.auth import ChangePasswordForm, LoginForm
from app.models import User, utcnow
from app.services.audit import log_activity

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


def _is_safe_next_url(target: str | None) -> bool:
    if not target:
        return False
    parsed = urlparse(target)
    return not parsed.scheme and not parsed.netloc and target.startswith("/")


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        ident = form.identifier.data.strip()
        user = User.query.filter(
            (User.username == ident) | (User.email == ident.lower())
        ).first()
        if user and user.check_password(form.password.data):
            if not user.is_active:
                flash("هذا الحساب معطّل حالياً. يرجى التواصل مع المسؤول.", "danger")
                return render_template("auth/login.html", form=form), 403
            login_user(user, remember=form.remember.data)
            user.last_login_at = utcnow()
            log_activity(
                action="auth.login",
                entity_type="user",
                entity_id=user.id,
                description=f"تسجيل دخول ناجح للمستخدم {user.username}",
                user_id=user.id,
            )
            db.session.commit()
            next_page = request.args.get("next")
            if _is_safe_next_url(next_page):
                return redirect(next_page)
            return redirect(url_for("admin.dashboard"))

        log_activity(
            action="auth.login_failed",
            entity_type="user",
            description=f"محاولة تسجيل دخول فاشلة للمعرف: {ident[:64]}",
            commit=True,
        )
        flash("بيانات الدخول غير صحيحة. يرجى التحقق والمحاولة مجدداً.", "danger")

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    log_activity(
        action="auth.logout",
        entity_type="user",
        entity_id=current_user.id,
        description=f"تسجيل خروج المستخدم {current_user.username}",
        commit=True,
    )
    logout_user()
    flash("تم تسجيل الخروج بنجاح.", "info")
    return redirect(url_for("public.index"))


@auth_bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("كلمة المرور الحالية غير صحيحة.", "danger")
        else:
            current_user.set_password(form.new_password.data)
            log_activity(
                action="auth.password_changed",
                entity_type="user",
                entity_id=current_user.id,
                description=f"تغيير كلمة المرور للمستخدم {current_user.username}",
            )
            db.session.commit()
            flash("تم تحديث كلمة المرور بنجاح.", "success")
            return redirect(url_for("admin.dashboard"))
    return render_template("auth/change_password.html", form=form)
