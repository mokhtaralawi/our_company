from app.models import Inquiry


def test_public_inquiry_submission_and_honeypot(client, csrf_token_helper):
    token = csrf_token_helper("/contact")
    resp = client.post(
        "/contact",
        data={
            "csrf_token": token,
            "full_name": "أحمد محمد",
            "phone": "+967771234567",
            "email": "ahmed@example.com",
            "inquiry_type": "general",
            "subject": "استفسار عن نظام",
            "message": "أرغب في معرفة تفاصيل نظام المحاسبة والأسعار المتاحة.",
            "website": "",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "تم إرسال رسالتك بنجاح" in resp.get_data(as_text=True)
    assert Inquiry.query.filter_by(email="ahmed@example.com").count() == 1

    # Honeypot spam should be silently ignored
    token2 = csrf_token_helper("/contact")
    client.post(
        "/contact",
        data={
            "csrf_token": token2,
            "full_name": "Spam Bot",
            "phone": "12345678",
            "inquiry_type": "general",
            "message": "Buy cheap links right now spam message!",
            "website": "http://spam.example",
        },
        follow_redirects=True,
    )
    assert Inquiry.query.filter_by(full_name="Spam Bot").count() == 0
