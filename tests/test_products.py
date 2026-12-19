from app.models import Product


def test_product_crud_and_public_visibility(client, admin_user, login_as, csrf_token_helper):
    login_as("testadmin", "StrongPass123!")
    token = csrf_token_helper("/admin/products/new")
    resp = client.post(
        "/admin/products/new",
        data={
            "csrf_token": token,
            "name": "نظام يمن كود للموارد البشرية",
            "category_id": "0",
            "short_description": "نظام متكامل لشؤون الموظفين والرواتب والحضور والانصراف.",
            "price": "1100",
            "currency": "USD",
            "availability": "available",
            "features_text": "الرواتب | حساب آلي للرواتب\nالحضور | ربط أجهزة البصمة",
            "technologies_text": "Python, Flask, PostgreSQL",
            "is_published": "y",
            "is_featured": "y",
            "has_trial": "y",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "تم إضافة المنتج بنجاح" in resp.get_data(as_text=True)

    product = Product.query.filter_by(name="نظام يمن كود للموارد البشرية").first()
    assert product is not None
    assert len(product.features) == 2
    assert len(product.technologies) == 3

    # Verify visible on public catalog & detail page
    pub_list = client.get("/products")
    assert "نظام يمن كود للموارد البشرية" in pub_list.get_data(as_text=True)
    pub_detail = client.get(f"/products/{product.slug}")
    assert pub_detail.status_code == 200
    assert "حساب آلي للرواتب" in pub_detail.get_data(as_text=True)

    # Soft delete
    list_token = csrf_token_helper("/admin/products")
    del_resp = client.post(f"/admin/products/{product.id}/delete", data={"csrf_token": list_token}, follow_redirects=True)
    assert del_resp.status_code == 200
    assert Product.query.get(product.id).is_deleted is True
    assert client.get(f"/products/{product.slug}").status_code == 404
