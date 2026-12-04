"""
Budget & Penawaran Harga - Web App
Flask + MySQL (lewat Laragon) / SQLite + SQLAlchemy

Fitur:
- Tabel dinamis (project/sheet): tambah, hapus, rename
- Baris item dinamis di dalam tiap tabel: tambah, edit, hapus (lewat modal)
- Perhitungan PPN per item (persen dari harga/pcs) -> harga final otomatis
- Riwayat (history) semua perubahan data, bisa difilter tanggal/bulan/tahun
- Laporan/filter data item berdasarkan tanggal input (tanggal spesifik, bulan, atau tahun)

File ini HANYA menjadi entry point aplikasi: membuat Flask app, memuat
konfigurasi, menginisialisasi extension, mendaftarkan blueprint, dan
menjalankan server. Seluruh implementasi (model, route, service, helper)
sudah dipindah ke models/, routes/, services/, utils/ -- lihat file-file
tersebut untuk detail masing-masing.
"""
import config
from flask import Flask

from config import Config
from extensions import db

# Import model di sini (walau tidak dipakai langsung di file ini) supaya
# SQLAlchemy mengenali SEMUA model sebelum db.create_all() dipanggil --
# tanpa baris ini, tabel yang modelnya tidak pernah di-import di manapun
# tidak akan ikut dibuat.
from models import Project, Item, CustomColumn, History  # noqa: F401

from routes.pages import pages_bp
from routes.project import project_bp
from routes.custom_column import custom_column_bp
from routes.item import item_bp
from routes.laporan import laporan_bp
from routes.export import export_bp
from routes.history import history_bp


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    app.register_blueprint(pages_bp)
    app.register_blueprint(project_bp)
    app.register_blueprint(custom_column_bp)
    app.register_blueprint(item_bp)
    app.register_blueprint(laporan_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(history_bp)

    return app


app = create_app()


def _ensure_table_type_column():
    """Migrasi ringan khusus Stage 12: kolom projects.table_type mungkin belum
    ada di database yang sudah berjalan sebelum fitur ini ada. db.create_all()
    TIDAK menambah kolom baru ke tabel yang sudah eksis (keterbatasan bawaan
    SQLAlchemy -- ia hanya membuat tabel yang belum ada sama sekali), jadi
    kolomnya ditambahkan sendiri di sini lewat ALTER TABLE.

    Dibungkus try/except supaya aman dijalankan berkali-kali setiap startup
    (kalau kolom sudah ada, error "duplicate column" cukup diabaikan) --
    pendekatan paling sederhana untuk aplikasi lokal ini, tanpa perlu
    migration framework (Alembic/Flask-Migrate) hanya demi 1 kolom.

    DEFAULT 'sparepart' di level SQL (bukan cuma di model Python) supaya
    project lama otomatis dianggap 'sparepart' begitu kolom ini ditambahkan
    -- perilakunya identik seperti sebelum Stage 12 (kolom Gambar/ID Barang/dst
    tetap tampil seperti biasa)."""
    from sqlalchemy import text
    try:
        db.session.execute(text(
            "ALTER TABLE projects ADD COLUMN table_type VARCHAR(20) DEFAULT 'sparepart'"
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()  # kolom kemungkinan sudah ada -- aman diabaikan
    else:
        # jaring pengaman tambahan kalau ada baris lama yang DEFAULT-nya
        # entah kenapa tidak terisi otomatis oleh engine database tertentu
        try:
            db.session.execute(text(
                "UPDATE projects SET table_type='sparepart' WHERE table_type IS NULL"
            ))
            db.session.commit()
        except Exception:
            db.session.rollback()


def init_db():
    """Dipindah apa adanya dari app.py lama (termasuk pesan error
    Laragon/MySQL yang detail kalau db.create_all() gagal) -- tidak ada
    perubahan logic, hanya `USE_SQLITE`/`DB_NAME` diakses lewat `config.`
    (bukan `from config import ...`) supaya tidak ImportError saat
    USE_SQLITE=1 (lihat penjelasan di laporan Tahap 8).

    Stage 12: setelah db.create_all() berhasil, jalankan juga
    _ensure_table_type_column() untuk kompatibilitas project lama."""
    with app.app_context():
        try:
            db.create_all()
            _ensure_table_type_column()
        except Exception as e:
            print("=" * 70)
            print("GAGAL KONEK KE DATABASE.")
            if config.USE_SQLITE:
                print(f"Detail error: {e}")
            else:
                print("Pastikan:")
                print("  1) Laragon sudah di-Start (MySQL menyala, cek ikon Laragon).")
                print(f"  2) Database '{config.DB_NAME}' sudah dibuat (lewat HeidiSQL / phpMyAdmin di Laragon):")
                print(f"        CREATE DATABASE {config.DB_NAME};")
                print("  3) Kalau user/password MySQL kamu beda dari default Laragon,")
                print("     set environment variable DB_USER / DB_PASSWORD / DB_HOST / DB_PORT / DB_NAME.")
                print("  Atau, untuk coba cepat tanpa MySQL, jalankan dengan:")
                print("        set USE_SQLITE=1   (Windows cmd)")
                print("        $env:USE_SQLITE=1  (PowerShell)")
                print(f"  Detail error asli: {e}")
            print("=" * 70)
            raise


init_db()


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
