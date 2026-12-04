"""Pemrosesan gambar item: validasi ekstensi, hapus file lama, dan
menyeragamkan ukuran gambar upload jadi kanvas persegi.

Dipindah apa adanya dari app.py -- satu-satunya penyesuaian pola (BUKAN
perubahan behavior) ada di _delete_image_file(): app.static_folder diganti
flask.current_app.static_folder, karena file ini tidak lagi punya akses
langsung ke object `app`. Nilainya identik selama fungsi dipanggil di dalam
konteks request Flask (app context aktif) -- lihat penjelasan verifikasi
di laporan setelah file ini."""
import os
import uuid

from flask import current_app
from werkzeug.utils import secure_filename
from PIL import Image as PILImage

from config import ALLOWED_IMAGE_EXT, UPLOAD_FOLDER, UPLOAD_SUBDIR, THUMB_CANVAS_SIZE


def _allowed_image_filename(filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    return ext in ALLOWED_IMAGE_EXT


def _delete_image_file(relative_path):
    """Hapus file gambar lama dari disk (kalau ada) supaya tidak numpuk file yatim."""
    if not relative_path:
        return
    full_path = os.path.join(current_app.static_folder, relative_path)
    if os.path.exists(full_path):
        try:
            os.remove(full_path)
        except OSError:
            pass


def _save_standardized_image(file_storage, project_id, id_barang):
    """Buka gambar yang diupload, seragamkan ukurannya jadi kanvas persegi (proporsional,
    dilatarbelakangi putih supaya tidak gepeng/terpotong), lalu simpan sebagai JPEG.
    Return path relatif (dari folder static/) untuk disimpan di database."""
    img = PILImage.open(file_storage.stream)
    img = img.convert("RGB")

    thumb = img.copy()
    padding = 20
    thumb.thumbnail((THUMB_CANVAS_SIZE[0] - padding, THUMB_CANVAS_SIZE[1] - padding))

    canvas = PILImage.new("RGB", THUMB_CANVAS_SIZE, (255, 255, 255))
    offset = ((THUMB_CANVAS_SIZE[0] - thumb.width) // 2, (THUMB_CANVAS_SIZE[1] - thumb.height) // 2)
    canvas.paste(thumb, offset)

    safe_id = secure_filename(id_barang) or "item"
    filename = f"{project_id}_{safe_id}_{uuid.uuid4().hex[:8]}.jpg"
    full_path = os.path.join(UPLOAD_FOLDER, filename)
    canvas.save(full_path, "JPEG", quality=85)
    return f"{UPLOAD_SUBDIR}/{filename}"
