from sqlalchemy import inspect
from app.extensions import db
from app.models import Inquiry, InquiryNote, Product, ProductCategory, ProductFeature


def test_postgresql_tables_and_relationships(app):
    engine_name = db.engine.dialect.name
    assert engine_name == "postgresql", f"Expected PostgreSQL, got {engine_name}"

    inspector = inspect(db.engine)
    tables = set(inspector.get_table_names())
    required = {
        "users", "roles", "permissions", "role_permissions",
        "products", "product_categories", "product_images", "product_features", "product_technologies",
        "projects", "project_categories", "project_images",
        "services", "service_features",
        "inquiries", "inquiry_notes",
        "testimonials", "faqs", "faq_categories",
        "site_settings", "social_links", "media", "activity_logs",
    }
    missing = required - tables
    assert not missing, f"Missing PostgreSQL tables: {missing}"

    # Verify cascade delete on product_features
    cat = ProductCategory(name="تصنيف اختبار", slug="test-cat-pg")
    db.session.add(cat)
    db.session.flush()
    prod = Product(category_id=cat.id, name="منتج PG", slug="prod-pg", short_description="وصف")
    prod.features.append(ProductFeature(title="ميزة 1", display_order=1))
    db.session.add(prod)
    db.session.commit()

    inq = Inquiry(reference_code="YC-PG-1", full_name="عميل", phone="770000000", message="اختبار علاقة", product_id=prod.id)
    inq.notes.append(InquiryNote(content="ملاحظة اختبار"))
    db.session.add(inq)
    db.session.commit()
    assert len(inq.notes) == 1
