# Yemen Code | يمن كود

منصة الشركة التجارية والتسويقية المتكاملة لعرض وتسويق وبيع المنتجات والأنظمة البرمجية والمشاريع السابقة، مع لوحة تحكم إدارية ونظام إدارة طلبات العملاء (CRM) مصغّر.

## التقنيات المستخدمة
- **Backend:** Python 3.11+, Flask 3, Blueprints, Flask-SQLAlchemy, Flask-Migrate, Flask-Login, Flask-WTF, Flask-Limiter, Flask-Mail
- **Database:** PostgreSQL (إلزامية في التشغيل والاختبارات — لا يوجد اعتماد على SQLite)
- **Frontend:** HTML5, CSS3 (Bento Grid + Glassmorphism + 3-Mode Theme: Dark/Light/System), JavaScript ES6+, Jinja2, Cairo/Tajawal, Lucide Icons, Chart.js
- **Media:** Pillow مع التحقق من الصور والتحويل التلقائي إلى WebP وإنشاء صور مصغرة

## التثبيت والتشغيل المحلي

### 1. إنشاء البيئة الافتراضية وتثبيت الحزم
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. إعداد ملف البيئة `.env`
انسخ ملف `.env.example` إلى `.env` وحدّث القيم:
```powershell
Copy-Item .env.example .env
```
توليد مفتاح سري قوي:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

### 3. إنشاء قواعد بيانات PostgreSQL
```sql
CREATE DATABASE yemen_code_db ENCODING 'UTF8';
CREATE DATABASE yemen_code_test_db ENCODING 'UTF8';
```

### 4. تطبيق الترحيلات والبيانات التجريبية
```powershell
$env:FLASK_APP="run.py"
flask db upgrade
flask seed-db
```
> ملاحظة: جميع البيانات التجريبية في `seed-db` مميّزة بعلامة `is_demo=True` لتمييزها بوضوح عن بيانات المشاريع الحقيقية.

### 5. إنشاء أول حساب مسؤول (بشكل آمن بدون كلمات مرور افتراضية)
```powershell
flask create-admin
```
سيطلب الأمر اسم المستخدم والبريد الإلكتروني وكلمة المرور بشكل تفاعلي وآمن.

### 6. تشغيل المنصة
```powershell
python run.py
```
- الموقع العام: `http://localhost:5000`
- لوحة التحكم الإدارية: `http://localhost:5000/admin/`
- خريطة الموقع SEO: `http://localhost:5000/sitemap.xml`
- ملف الروبوتات: `http://localhost:5000/robots.txt`

## تشغيل الاختبارات (على PostgreSQL فعلياً)
```powershell
pytest -v
```

## الأوامر المتاحة عبر CLI
- `flask init-rbac`: تهيئة الأدوار والصلاحيات الأساسية.
- `flask seed-db`: إضافة بيانات العرض التجريبية (Idempotent).
- `flask create-admin`: إنشاء حساب مدير عام (Superadmin) بشكل آمن.

## الأمان والحماية
- حماية CSRF على جميع النماذج وعمليات POST.
- حماية XSS عبر التهريب التلقائي في Jinja2.
- تحديد معدل الطلبات (Rate Limiting) على تسجيل الدخول ونماذج التواصل.
- حقل Honeypot لمنع الرسائل المزعجة (Spam).
- تشفير كلمات المرور باستخدام `Werkzeug`.
- التحقق من صلاحيات المستخدم على مستوى الخادم (RBAC).
- منع رفع الملفات التنفيذية أو البرمجية في مكتبة الوسائط.
- ترويسات أمان HTTP (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `HSTS`).
- سجل تدقيق (`activity_logs`) للعمليات الإدارية المهمة.
