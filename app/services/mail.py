import logging
from flask import current_app
from flask_mail import Message
from app.extensions import mail

logger = logging.getLogger(__name__)


def send_inquiry_notification(inquiry) -> bool:
    """Send an email notification to the configured admin email if mail is configured."""
    if not current_app.config.get("MAIL_SERVER") or not current_app.config.get("MAIL_NOTIFY_ADMIN_EMAIL"):
        return False
    try:
        subject = f"[Yemen Code] طلب جديد ({inquiry.reference_code}): {inquiry.type_label}"
        body = (
            f"تم استلام طلب جديد عبر منصة يمن كود:\n\n"
            f"رقم المرجع: {inquiry.reference_code}\n"
            f"الاسم: {inquiry.full_name}\n"
            f"الهاتف: {inquiry.phone}\n"
            f"البريد: {inquiry.email or 'غير محدد'}\n"
            f"النوع: {inquiry.type_label}\n"
            f"الرسالة:\n{inquiry.message}\n"
        )
        msg = Message(
            subject=subject,
            recipients=[current_app.config["MAIL_NOTIFY_ADMIN_EMAIL"]],
            body=body,
        )
        mail.send(msg)
        return True
    except Exception as exc:
        logger.warning("Failed to send inquiry email notification: %s", exc)
        return False
