"""Instant notification dispatchers (Telegram Bot + Email fallback)."""
import json
import logging
import urllib.error
import urllib.request
from flask import current_app
from app.services.mail import send_inquiry_notification

logger = logging.getLogger(__name__)


def send_telegram_inquiry_alert(inquiry) -> bool:
    """Send an instant Telegram Bot notification if TELEGRAM_BOT_TOKEN & TELEGRAM_CHAT_ID are set."""
    token = (current_app.config.get("TELEGRAM_BOT_TOKEN") or "").strip()
    chat_id = (current_app.config.get("TELEGRAM_CHAT_ID") or "").strip()
    if not token or not chat_id:
        return False

    text = (
        f"🔔 طلب جديد في Yemen Code\n"
        f"المرجع: {inquiry.reference_code}\n"
        f"النوع: {inquiry.type_label}\n"
        f"العميل: {inquiry.full_name}\n"
        f"الهاتف: {inquiry.phone}\n"
        f"البريد: {inquiry.email or 'غير محدد'}\n"
        f"الرسالة:\n{(inquiry.message or '')[:800]}"
    )

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = json.dumps({
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True,
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            return 200 <= resp.status < 300
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        logger.warning("Failed to send Telegram inquiry alert: %s", exc)
        return False


def dispatch_inquiry_notifications(inquiry) -> dict[str, bool]:
    """Send all configured inquiry alerts safely without breaking form submissions."""
    return {
        "email": send_inquiry_notification(inquiry),
        "telegram": send_telegram_inquiry_alert(inquiry),
    }
