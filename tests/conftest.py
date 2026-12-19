import re
import pytest
from app import create_app
from app.extensions import db as _db
from app.models import Role, User
from app.seed import init_rbac


@pytest.fixture(scope="function")
def app():
    app = create_app("testing")
    with app.app_context():
        _db.drop_all()
        _db.create_all()
        init_rbac()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def csrf_token_helper(client):
    def _get(url: str) -> str:
        resp = client.get(url)
        html = resp.get_data(as_text=True)
        match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)
        assert match, f"No CSRF token found on {url}"
        return match.group(1)
    return _get


@pytest.fixture()
def admin_user(app):
    role = Role.query.filter_by(slug="admin").first()
    user = User(
        full_name="مدير الاختبار",
        username="testadmin",
        email="testadmin@yemencode.test",
        is_active=True,
        is_superadmin=True,
        role_id=role.id,
    )
    user.set_password("StrongPass123!")
    _db.session.add(user)
    _db.session.commit()
    return user


@pytest.fixture()
def sales_user(app):
    role = Role.query.filter_by(slug="sales").first()
    user = User(
        full_name="موظف مبيعات",
        username="testsales",
        email="sales@yemencode.test",
        is_active=True,
        is_superadmin=False,
        role_id=role.id,
    )
    user.set_password("SalesPass123!")
    _db.session.add(user)
    _db.session.commit()
    return user


@pytest.fixture()
def login_as(client, csrf_token_helper):
    def _login(username: str, password: str):
        token = csrf_token_helper("/auth/login")
        return client.post(
            "/auth/login",
            data={
                "csrf_token": token,
                "identifier": username,
                "password": password,
            },
            follow_redirects=True,
        )
    return _login
