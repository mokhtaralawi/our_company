def test_admin_routes_require_login(client):
    for path in ["/admin/", "/admin/products", "/admin/projects", "/admin/inquiries", "/admin/users"]:
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]


def test_sales_role_rbac_restrictions(client, sales_user, login_as):
    login_as("testsales", "SalesPass123!")
    # Allowed
    assert client.get("/admin/").status_code == 200
    assert client.get("/admin/inquiries").status_code == 200
    # Forbidden for sales role
    assert client.get("/admin/products").status_code == 403
    assert client.get("/admin/users").status_code == 403
    assert client.get("/admin/settings").status_code == 403
