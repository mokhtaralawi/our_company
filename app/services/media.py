import os
import uuid
from pathlib import Path
from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError
from werkzeug.datastructures import FileStorage
from app.extensions import db
from app.models.content import Media

ALLOWED_FOLDERS = {"products", "projects", "services", "branding", "general", "testimonials"}
EXECUTABLE_EXTENSIONS = {
    "exe", "bat", "cmd", "sh", "php", "py", "js", "vbs", "ps1", "msi", "dll", "so", "html", "htm", "svg"
}
THUMB_SIZE = (480, 320)
MAX_IMAGE_DIMENSION = 2000


class MediaUploadError(ValueError):
    """Raised when an uploaded file fails validation or processing."""


def _validate_extension(filename: str) -> str:
    if not filename or "." not in filename:
        raise MediaUploadError("اسم الملف غير صالح أو لا يحتوي على امتداد.")
    ext = filename.rsplit(".", 1)[1].lower().strip()
    if ext in EXECUTABLE_EXTENSIONS:
        raise MediaUploadError("لا يُسمح برفع الملفات التنفيذية أو البرمجية.")
    allowed = current_app.config.get("ALLOWED_IMAGE_EXTENSIONS", {"jpg", "jpeg", "png", "webp", "gif"})
    if ext not in allowed:
        raise MediaUploadError(f"نوع الملف غير مدعوم. الأنواع المسموحة: {', '.join(sorted(allowed))}")
    return ext


def save_uploaded_image(
    file_storage: FileStorage,
    folder: str = "general",
    alt_text: str | None = None,
    uploaded_by_id: int | None = None,
    convert_webp: bool = True,
    make_thumb: bool = True,
) -> Media:
    """Validate, sanitize, optionally convert to WebP, generate thumbnail, and save to DB."""
    if not file_storage or not file_storage.filename:
        raise MediaUploadError("لم يتم اختيار أي ملف للرفع.")

    if folder not in ALLOWED_FOLDERS:
        folder = "general"

    orig_name = Path(file_storage.filename).name[:255]
    ext = _validate_extension(orig_name)

    # Check content size before reading everything into memory
    stream = file_storage.stream
    stream.seek(0, os.SEEK_END)
    size_bytes = stream.tell()
    stream.seek(0)
    max_bytes = current_app.config.get("MAX_CONTENT_LENGTH", 10 * 1024 * 1024)
    if size_bytes == 0:
        raise MediaUploadError("الملف المرفوع فارغ.")
    if size_bytes > max_bytes:
        raise MediaUploadError("حجم الملف يتجاوز الحد المسموح به.")

    try:
        with Image.open(stream) as img:
            img.verify()
        stream.seek(0)
        with Image.open(stream) as img:
            img = ImageOps.exif_transpose(img)
            # Resize oversized images while preserving aspect ratio
            if img.width > MAX_IMAGE_DIMENSION or img.height > MAX_IMAGE_DIMENSION:
                img.thumbnail((MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION), Image.Resampling.LANCZOS)

            if img.mode in ("RGBA", "LA", "P") and not convert_webp:
                save_ext = "png" if ext in ("png", "gif") else ext
                if save_ext == "jpg":
                    save_ext = "jpeg"
                img_to_save = img.convert("RGB") if save_ext == "jpeg" else img
            elif convert_webp:
                save_ext = "webp"
                img_to_save = img.convert("RGBA") if img.mode in ("RGBA", "LA", "P") else img.convert("RGB")
            else:
                save_ext = "jpeg" if ext == "jpg" else ext
                img_to_save = img.convert("RGB") if save_ext == "jpeg" else img

            token = uuid.uuid4().hex
            stored_name = f"{token}.{save_ext}"
            upload_root = Path(current_app.config["UPLOAD_FOLDER"])
            target_dir = upload_root / folder
            thumb_dir = upload_root / "thumbs" / folder
            target_dir.mkdir(parents=True, exist_ok=True)
            thumb_dir.mkdir(parents=True, exist_ok=True)

            file_abs = target_dir / stored_name
            if save_ext == "webp":
                img_to_save.save(file_abs, format="WEBP", quality=84, method=4)
                mime_type = "image/webp"
            elif save_ext == "png":
                img_to_save.save(file_abs, format="PNG", optimize=True)
                mime_type = "image/png"
            elif save_ext == "gif":
                img_to_save.save(file_abs, format="GIF")
                mime_type = "image/gif"
            else:
                img_to_save.save(file_abs, format="JPEG", quality=85, optimize=True)
                mime_type = "image/jpeg"

            width, height = img_to_save.size
            thumb_rel = None
            if make_thumb:
                thumb_img = img_to_save.copy()
                thumb_img.thumbnail(THUMB_SIZE, Image.Resampling.LANCZOS)
                thumb_name = f"{token}_thumb.webp"
                thumb_abs = thumb_dir / thumb_name
                thumb_img.save(thumb_abs, format="WEBP", quality=80)
                thumb_rel = f"uploads/thumbs/{folder}/{thumb_name}"

            final_size = file_abs.stat().st_size
            file_rel = f"uploads/{folder}/{stored_name}"

    except UnidentifiedImageError as exc:
        raise MediaUploadError("الملف المرفوع ليس صورة صالحة أو قد يكون تالفاً.") from exc
    except MediaUploadError:
        raise
    except Exception as exc:
        raise MediaUploadError("تعذر معالجة الصورة المرفوعة.") from exc

    media = Media(
        original_name=orig_name,
        stored_name=stored_name,
        file_path=file_rel,
        thumb_path=thumb_rel,
        folder=folder,
        mime_type=mime_type,
        file_size=final_size,
        width=width,
        height=height,
        alt_text=(alt_text or orig_name)[:255],
        uploaded_by_id=uploaded_by_id,
    )
    db.session.add(media)
    db.session.flush()
    return media


def delete_media_files(file_path: str | None, thumb_path: str | None = None) -> None:
    """Safely remove uploaded files under app/static/uploads only."""
    upload_root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    static_root = upload_root.parent.parent / "static"

    for rel in (file_path, thumb_path):
        if not rel or not rel.startswith("uploads/"):
            continue
        abs_path = (static_root / rel).resolve()
        try:
            abs_path.relative_to(upload_root)
        except ValueError:
            continue
        if abs_path.is_file():
            try:
                abs_path.unlink()
            except OSError:
                pass
