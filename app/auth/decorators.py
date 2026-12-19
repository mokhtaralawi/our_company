from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user


def admin_access_required(view):
    """Ensure the user is authenticated, active, and has access to the admin panel."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if not current_user.is_active:
            abort(403)
        if not current_user.is_superadmin and current_user.role is None:
            flash("ليس لديك صلاحية للوصول إلى لوحة التحكم.", "danger")
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def permission_required(permission_code: str):
    """Server-side RBAC check decorator."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for("auth.login"))
            if not current_user.has_permission(permission_code):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator
