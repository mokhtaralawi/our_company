from flask import current_app, request


def build_seo_context(
    title: str | None = None,
    description: str | None = None,
    image: str | None = None,
    canonical_url: str | None = None,
    og_type: str = "website",
    schema_data: dict | None = None,
) -> dict:
    site_url = current_app.config.get("SITE_URL", "http://localhost:5000").rstrip("/")
    canonical = canonical_url or f"{site_url}{request.path}"
    return {
        "title": title or "Yemen Code | يمن كود - حلول برمجية وأنظمة متكاملة",
        "description": description
        or "شركة يمن كود لتطوير الأنظمة الإدارية والمحاسبية، التطبيقات، والمواقع الإلكترونية والحلول التقنية المتقدمة.",
        "image": image,
        "canonical_url": canonical,
        "og_type": og_type,
        "schema_data": schema_data,
    }


def organization_schema(settings: dict) -> dict:
    site_url = current_app.config.get("SITE_URL", "http://localhost:5000").rstrip("/")
    return {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": f"{settings.get('site_name', 'Yemen Code')} | {settings.get('site_name_ar', 'يمن كود')}",
        "url": site_url,
        "description": settings.get("site_description", ""),
        "email": settings.get("contact_email", ""),
        "telephone": settings.get("contact_phone", ""),
        "address": {
            "@type": "PostalAddress",
            "addressLocality": settings.get("contact_address", "صنعاء"),
            "addressCountry": "YE",
        },
    }


def product_schema(product, settings: dict) -> dict:
    site_url = current_app.config.get("SITE_URL", "http://localhost:5000").rstrip("/")
    data = {
        "@context": "https://schema.org",
        "@type": "SoftwareApplication",
        "name": product.name,
        "description": product.short_description,
        "applicationCategory": "BusinessApplication",
        "operatingSystem": "Web, Cloud, On-Premise",
        "url": f"{site_url}/products/{product.slug}",
        "publisher": {
            "@type": "Organization",
            "name": settings.get("site_name", "Yemen Code"),
        },
    }
    if product.price is not None:
        data["offers"] = {
            "@type": "Offer",
            "price": str(product.price),
            "priceCurrency": product.currency or "USD",
            "availability": "https://schema.org/InStock"
            if product.availability == "available"
            else "https://schema.org/PreOrder",
        }
    return data
