def test_login_logout_flow(client, admin_user, csrf_token_helper):
    token = csrf_token_helper("/auth/login")
    resp = client.post(
        "/auth/login",
        data={
            "csrf_token": token,
            "identifier": "testadmin",
            "password": "StrongPass123!",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "لوحة التحكم الرئيسية" in resp.get_data(as_text=True)

    # Logout with CSRF
    dash_html = resp.get_data(as_text=True)
    import re
    m = re.search(r'action="/auth/logout"[^>]*>\s*<input[^>]*value="([^"]+)"', dash_html)
    assert m
    out = client.post("/auth/logout", data={"csrf_token": m.group(1)}, follow_redirects=True)
    assert out.status_code == 200
    assert "تم تسجيل الخروج" in out.get_data(as_text=True)


def test_login_rejects_wrong_password(client, admin_user, csrf_token_helper):
    token = csrf_token_helper("/auth/login")
    resp = client.post(
        "/auth/login",
        data={
            "csrf_token": token,
            "identifier": "testadmin",
            "password": "WrongPassword",
        },
        follow_redirects=True,
    )
    assert "بيانات الدخول غير صحيحة" in resp.get_data(as_text=True)
