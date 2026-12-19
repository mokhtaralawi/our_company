from app.extensions import db
from app.models import Inquiry
from app.services.notifications import send_telegram_inquiry_alert


def test_bilingual_ar_en_rtl_ltr_switch(client):
    # Default is Arabic RTL
    r_ar = client.get("/")
    html_ar = r_ar.get_data(as_text=True)
    assert 'lang="ar" dir="rtl"' in html_ar
    assert "نحوّل أفكارك إلى" in html_ar

    # Switch to English LTR
    r_sw = client.get("/lang/en", follow_redirects=True)
    assert r_sw.status_code == 200
    html_en = r_sw.get_data(as_text=True)
    assert 'lang="en" dir="ltr"' in html_en
    assert "Transforming ideas into" in html_en
    assert "Explore Products" in html_en

    # Switch back to Arabic RTL
    r_back = client.get("/lang/ar", follow_redirects=True)
    assert 'lang="ar" dir="rtl"' in r_back.get_data(as_text=True)


def test_telegram_alert_graceful_when_unconfigured(app):
    inq = Inquiry(
        reference_code="YC-TG-1",
        full_name="عميل اختبار",
        phone="770000000",
        message="رسالة اختبار لتنبيه تيليجرام",
    )
    with app.app_context():
        app.config["TELEGRAM_BOT_TOKEN"] = ""
        app.config["TELEGRAM_CHAT_ID"] = ""
        assert send_telegram_inquiry_alert(inq) is False


def test_admin_inquiry_pdf_quote_export(client, app, admin_user, login_as):
    inq = Inquiry(
        reference_code="YC-PDF-001",
        full_name="شركة النور التجارية",
        phone="+967770000123",
        email="info@noor.example",
        inquiry_type="custom_project",
        status="new",
        budget_range="5,000$ - 15,000$",
        timeline="1 - 3 أشهر",
        message="نرغب في تطوير نظام لإدارة المستودعات والفروع مع تقارير فورية.",
    )
    db.session.add(inq)
    db.session.commit()

    # Unauthenticated redirect
    assert client.get(f"/admin/inquiries/{inq.id}/quote.pdf").status_code == 302

    # Authenticated PDF download
    login_as("testadmin", "StrongPass123!")
    resp = client.get(f"/admin/inquiries/{inq.id}/quote.pdf")
    assert resp.status_code == 200
    assert resp.mimetype == "application/pdf"
    assert resp.data.startswith(b"%PDF-")
    assert len(resp.data) > 1500
