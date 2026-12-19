from app.models import Project


def test_project_crud_and_public_view(client, admin_user, login_as, csrf_token_helper):
    login_as("testadmin", "StrongPass123!")
    token = csrf_token_helper("/admin/projects/new")
    resp = client.post(
        "/admin/projects/new",
        data={
            "csrf_token": token,
            "title": "منصة توصيل ذكية",
            "category_id": "0",
            "project_type": "منصة ويب وتطبيق",
            "client_name": "شركة سريع",
            "show_client_name": "y",
            "development_duration": "8 أسابيع",
            "supported_platforms": "Web, Android, iOS",
            "summary": "منصة لإدارة طلبات التوصيل وتتبع السائقين لحظياً.",
            "overview": "<p>منصة رقمية متكاملة لإدارة عمليات التوصيل.</p>",
            "problem": "صعوبة متابعة المندوبين.",
            "solution": "تطوير لوحة تحكم وتطبيق تتبع.",
            "solutions_text": "أتمتة الطلبات | تحويل التوزيع لمسار آلي | zap",
            "features_text": "تتبع مباشر | متابعة لحظية للمندوبين | map-pin",
            "technologies": "Flask, PostgreSQL, Flutter",
            "project_url": "https://example.com/delivery",
            "status": "completed",
            "is_published": "y",
            "is_featured": "y",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    project = Project.query.filter_by(title="منصة توصيل ذكية").first()
    assert project is not None
    assert len(project.solutions) == 1
    assert len(project.features) == 1
    assert len(project.technology_items) == 3

    pub = client.get(f"/projects/{project.slug}")
    html = pub.get_data(as_text=True)
    assert pub.status_code == 200
    assert "شركة سريع" in html
    assert "أتمتة الطلبات" in html
    assert "تتبع مباشر" in html
    assert "8 أسابيع" in html
    assert "هل تحتاج إلى نظام مشابه لمشروعك؟" in html
