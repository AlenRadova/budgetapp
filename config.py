import os
from urllib.parse import quote_plus

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# ---------------------------------------------------------------------------
# KONFIGURASI UPLOAD GAMBAR ITEM
# ---------------------------------------------------------------------------
UPLOAD_SUBDIR = "uploads/items"
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", UPLOAD_SUBDIR)
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
ALLOWED_IMAGE_EXT = {"png", "jpg", "jpeg", "webp", "gif"}
THUMB_CANVAS_SIZE = (300, 300)
EXPORT_IMAGE_PX = 130
EXPORT_ROW_HEIGHT = 100

# ---------------------------------------------------------------------------
# KONFIGURASI DATABASE
# ---------------------------------------------------------------------------
USE_SQLITE = os.environ.get("USE_SQLITE", "0") == "1"
DB_SSL = os.environ.get("DB_SSL", "0") == "1"

if USE_SQLITE:
    db_uri = "sqlite:///" + os.path.join(BASE_DIR, "instance", "budget.db")
else:
    DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
    DB_PORT = os.environ.get("DB_PORT", "3306")
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_NAME = os.environ.get("DB_NAME", "budget_app")
    
    safe_user = quote_plus(DB_USER)
    safe_pass = quote_plus(DB_PASSWORD)
    db_uri = f"mysql+pymysql://{safe_user}:{safe_pass}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"


class Config:
    """Dipakai lewat app.config.from_object(Config) di app.py."""
    SQLALCHEMY_DATABASE_URI = db_uri
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_AS_ASCII = False
    MAX_CONTENT_LENGTH = 8 * 1024 * 1024  # batas upload 8MB
    SQLALCHEMY_ENGINE_OPTIONS = (
        {"connect_args": {"ssl": {"ca": "/etc/ssl/certs/ca-certificates.crt"}}}
        if DB_SSL and not USE_SQLITE
        else {"pool_pre_ping": True}
    )
