"""
Semua konfigurasi aplikasi (database, upload gambar, batas ukuran, dll).

Dipindah apa adanya dari app.py (baris 28-66 versi sebelum refactor) --
tidak ada nilai default, nama environment variable, atau urutan pengecekan
yang diubah. Tujuannya murni memisahkan "apa konfigurasinya" dari
"bagaimana Flask app dibuat" (yang tetap di app.py).

Ada 2 jenis konfigurasi di sini:
1. Konstanta biasa (BASE_DIR, UPLOAD_FOLDER, dll) -- dipakai langsung oleh
   services/routes lewat `from config import UPLOAD_FOLDER` dst, karena
   bukan bagian dari Flask app.config (mis. openpyxl/Pillow tidak peduli
   app.config).
2. Class `Config` -- dipakai lewat `app.config.from_object(Config)` di
   app.py, isinya persis 4 key yang sebelumnya di-set manual satu-satu
   ke app.config di app.py lama.
"""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# ---------------------------------------------------------------------------
# KONFIGURASI UPLOAD GAMBAR ITEM
# ---------------------------------------------------------------------------
# Gambar disimpan sebagai file di static/uploads/items, path relatifnya disimpan
# di database. Setiap gambar yang diupload otomatis diseragamkan ukurannya (persegi,
# proporsional, dilatarbelakangi putih) supaya rapi dilihat di tabel maupun Excel.
UPLOAD_SUBDIR = "uploads/items"
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", UPLOAD_SUBDIR)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_IMAGE_EXT = {"png", "jpg", "jpeg", "webp", "gif"}
THUMB_CANVAS_SIZE = (300, 300)   # ukuran kanvas standar gambar tersimpan
EXPORT_IMAGE_PX = 130            # ukuran tampil gambar waktu diexport ke Excel (samain sama ukuran di web)
EXPORT_ROW_HEIGHT = 100          # tinggi baris (points) yang pas untuk gambar 130px

# ---------------------------------------------------------------------------
# KONFIGURASI DATABASE
# ---------------------------------------------------------------------------
# Default: MySQL lewat Laragon (host/port/user default Laragon: root, tanpa password).
# Bisa dioverride lewat environment variable, atau set USE_SQLITE=1 untuk pakai
# SQLite biasa (mis. kalau belum sempat nyalain Laragon / mau coba cepat tanpa MySQL).
USE_SQLITE = os.environ.get("USE_SQLITE", "0") == "1"

if USE_SQLITE:
    db_uri = "sqlite:///" + os.path.join(BASE_DIR, "instance", "budget.db")
else:
    DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
    DB_PORT = os.environ.get("DB_PORT", "3306")
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")   # default Laragon: kosong
    DB_NAME = os.environ.get("DB_NAME", "budget_app")
    db_uri = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"


class Config:
    """Dipakai lewat app.config.from_object(Config) di app.py."""
    SQLALCHEMY_DATABASE_URI = db_uri
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_AS_ASCII = False
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # batas upload 8MB
