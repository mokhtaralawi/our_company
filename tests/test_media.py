import io
import pytest
from PIL import Image
from werkzeug.datastructures import FileStorage
from app.services.media import MediaUploadError, delete_media_files, save_uploaded_image


def test_valid_image_upload_converts_to_webp(app):
    buf = io.BytesIO()
    Image.new("RGB", (320, 200), color=(20, 184, 166)).save(buf, format="PNG")
    buf.seek(0)
    fs = FileStorage(stream=buf, filename="sample.png", content_type="image/png")

    with app.app_context():
        media = save_uploaded_image(fs, folder="products", alt_text="Test image")
        assert media.stored_name.endswith(".webp")
        assert media.mime_type == "image/webp"
        assert media.thumb_path is not None
        delete_media_files(media.file_path, media.thumb_path)


def test_executable_extension_rejected(app):
    fs = FileStorage(stream=io.BytesIO(b"<?php echo 1; ?>"), filename="shell.php")
    with app.app_context():
        with pytest.raises(MediaUploadError):
            save_uploaded_image(fs, folder="general")
