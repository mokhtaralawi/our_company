"""Branded PDF Quotation Generator for Admin CRM inquiries (supports Arabic RTL)."""
import io
import os
from datetime import datetime, timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    _HAS_ARABIC = True
except ImportError:
    _HAS_ARABIC = False


_REGISTERED_FONT = None


def _ensure_arabic_font() -> str:
    global _REGISTERED_FONT
    if _REGISTERED_FONT:
        return _REGISTERED_FONT

    candidates = [
        r"C:\Windows\Fonts\arial.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        r"C:\Windows\Fonts\segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.isfile(path):
            try:
                pdfmetrics.registerFont(TTFont("YCArabic", path))
                _REGISTERED_FONT = "YCArabic"
                return _REGISTERED_FONT
            except Exception:
                continue
    _REGISTERED_FONT = "Helvetica"
    return _REGISTERED_FONT


def _ar(text: str | None) -> str:
    if not text:
        return ""
    s = str(text)
    if _HAS_ARABIC and any("\u0600" <= ch <= "\u06ff" for ch in s):
        return get_display(arabic_reshaper.reshape(s))
    return s


def build_inquiry_quote_pdf(inquiry, settings: dict) -> io.BytesIO:
    """Build a polished PDF quotation for the given Inquiry and return BytesIO."""
    font_name = _ensure_arabic_font()
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
        title=f"Yemen Code Quote {inquiry.reference_code}",
    )

    styles = getSampleStyleSheet()
    primary_color = colors.HexColor("#0d9488")
    navy_color = colors.HexColor("#071527")
    muted_color = colors.HexColor("#4b647d")

    title_style = ParagraphStyle(
        "YCTitle",
        parent=styles["Heading1"],
        fontName=font_name,
        fontSize=19,
        textColor=navy_color,
        alignment=2,  # right align for RTL
        spaceAfter=6,
    )
    sub_style = ParagraphStyle(
        "YCSub",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=10,
        textColor=muted_color,
        alignment=2,
        spaceAfter=14,
    )
    body_style = ParagraphStyle(
        "YCBody",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=10.5,
        textColor=navy_color,
        leading=17,
        alignment=2,
    )
    section_style = ParagraphStyle(
        "YCSection",
        parent=styles["Heading3"],
        fontName=font_name,
        fontSize=12.5,
        textColor=primary_color,
        alignment=2,
        spaceBefore=12,
        spaceAfter=6,
    )

    story = []
    # Header Banner
    brand_title = f"{settings.get('site_name', 'Yemen Code')} | {settings.get('site_name_ar', 'يمن كود')}"
    story.append(Paragraph(_ar(brand_title), title_style))
    story.append(Paragraph(_ar(f"عرض سعر رسمي مبدئي • رقم المرجع: {inquiry.reference_code}"), sub_style))

    # Accent divider
    divider = Table([[""]], colWidths=[doc.width], rowHeights=[3])
    divider.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), primary_color)]))
    story.append(divider)
    story.append(Spacer(1, 12))

    # Client & Request Details Table
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rows = [
        [_ar(inquiry.full_name), _ar("العميل")],
        [_ar(inquiry.company_name or "—"), _ar("الشركة / الجهة")],
        [_ar(inquiry.phone), _ar("رقم الهاتف")],
        [_ar(inquiry.email or "—"), _ar("البريد الإلكتروني")],
        [_ar(inquiry.type_label), _ar("نوع الطلب")],
        [_ar(inquiry.status_label), _ar("حالة الطلب")],
        [_ar(inquiry.budget_range or "يُحدد حسب العرض النهائي"), _ar("الميزانية التقديرية")],
        [_ar(inquiry.timeline or "يُحدد بالاتفاق"), _ar("الإطار الزمني")],
        [_ar(now_str), _ar("تاريخ الإصدار")],
    ]
    if inquiry.product:
        rows.insert(5, [_ar(f"{inquiry.product.name} ({inquiry.product.formatted_price})"), _ar("المنتج المطلوب")])

    tbl = Table(rows, colWidths=[doc.width * 0.68, doc.width * 0.32])
    tbl.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("BACKGROUND", (1, 0), (1, -1), colors.HexColor("#eef5fa")),
        ("TEXTCOLOR", (1, 0), (1, -1), navy_color),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#1f344a")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cddbe8")),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
    ]))
    story.append(tbl)

    story.append(Paragraph(_ar("ملخص المتطلبات والرسالة"), section_style))
    story.append(Paragraph(_ar(inquiry.message or "—"), body_style))

    # Footer Notes
    story.append(Spacer(1, 20))
    story.append(Paragraph(_ar("ملاحظات وشروط عامة"), section_style))
    story.append(
        Paragraph(
            _ar("• يُعد هذا المستند عرضاً مبدئياً مبنياً على تفاصيل الطلب الواردة ويُعتمد نهائياً بعد المراجعة الفنية."),
            body_style,
        )
    )
    story.append(
        Paragraph(
            _ar(f"• للتواصل: {settings.get('contact_email', '')} | {settings.get('contact_phone', '')}"),
            body_style,
        )
    )

    doc.build(story)
    buf.seek(0)
    return buf
