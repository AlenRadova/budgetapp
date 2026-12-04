# BudgetApp — Budget & Penawaran Harga

Aplikasi web internal untuk membuat dan mengelola PENAWARAN HARGA / BUDGET — pengganti alur kerja Excel manual, dipakai oleh seorang leader di perusahaan untuk menyimpan, menghitung, dan mengexport data penawaran per klien.

> CATATAN STRUKTUR KODE: dokumen ini menjelaskan project setelah REFACTOR (Stage 1–9): kode yang sebelumnya berada dalam satu file `app.py` (919 baris) kini terbagi ke `models/`, `routes/`, `services/`, `utils/`. Behavior aplikasi TIDAK BERUBAH — lihat `app.py.backup` untuk versi asli, dan ARCHITECTURE.md untuk penjelasan struktur baru.

## Project Overview

- NAMA PROJECT: `budgetapp`
- TUJUAN: sistem input dan pengelolaan data penawaran harga milik satu leader — menggantikan file Excel yang sebelumnya dikelola manual.
- FUNGSI UTAMA: membuat "tabel" (disebut PROJECT di database, mewakili satu klien/penawaran/sheet), mengisi baris-baris ITEM (barang) di dalamnya lengkap dengan harga dan PPN, mencatat semua perubahan sebagai riwayat (history), dan mengexport hasil akhirnya ke file Excel multi-sheet.
- TIDAK ADA SISTEM LOGIN/AUTENTIKASI — seluruh endpoint terbuka tanpa proteksi (dikonfirmasi lewat source code — tidak ada `Flask-Login`/session check di manapun). Ini konsisten dengan pemakaian sebagai tools personal, bukan sistem multi-user.
- DATABASE: MySQL (lewat Laragon, default) atau SQLite (opsi development/testing cepat).

## Main Features

Fitur berikut dikonfirmasi ada di source code (detail endpoint di API.md):

1. TABEL DINAMIS (PROJECT) — tambah, ganti nama, hapus tabel kapan saja lewat UI, tanpa perlu ubah kode (routes/project.py).
2. BARIS ITEM DINAMIS (ITEM) — tambah/edit/hapus item per tabel lewat modal, dengan ID BARANG yang diinput manual sebagai bagian dari primary key (routes/item.py, lihat DATABASE.md untuk detail composite key).
3. KOLOM CUSTOM — tombol "Tambah Kolom" untuk menambah kolom bebas (mis. "Lokasi Gudang", "Supplier") khusus per tabel; nilainya tersimpan sebagai JSON di Item.extra_data dan ikut terbawa ke Excel export (routes/custom_column.py).
4. PERHITUNGAN HARGA & PPN OTOMATIS — user input Harga/Pcs dan PPN (%); sistem hitung PPN per pcs, Harga Final/Pcs, dan Total Harga Jual otomatis sebagai computed property (models/item.py).
5. UPLOAD & STANDARISASI GAMBAR ITEM — gambar yang diupload otomatis diseragamkan ke kanvas persegi 300×300 (proporsional, latar putih), disimpan sebagai file fisik di static/uploads/items/ (services/image_service.py).
6. RIWAYAT (HISTORY) / AUDIT TRAIL — semua aksi tambah/ubah/ganti-nama/hapus (baik untuk tabel, item, maupun kolom custom) tercatat otomatis dengan waktu dan snapshot data (services/history_service.py).
7. RESTORE ITEM — item yang diubah/dihapus bisa dipulihkan ke versi sebelumnya dari snapshot history; kalau item sudah terhapus permanen, dibuat ulang dari snapshot (routes/history.py).
8. LAPORAN / FILTER — lihat item dari semua tabel sekaligus, difilter berdasarkan tanggal spesifik / bulan / tahun, lengkap dengan grand total hasil filter (routes/laporan.py).
9. EXPORT EXCEL MULTI-SHEET — export 1 atau beberapa tabel sekaligus ke satu file .xlsx (1 sheet per tabel), termasuk gambar item yang ikut ter-embed, format "All Borders", dan baris TOTAL KESELURUHAN (services/excel_service.py).

## Technology Stack

Diambil dari `requirements.txt` dan import aktual di source code:

```text
Backend:
- Python 3
- Flask (>=3.0.3)
- Flask-SQLAlchemy (>=3.1.1)

Database:
- MySQL, via PyMySQL (>=1.1.1)     -- default
- SQLite                            -- opsi development/testing (USE_SQLITE=1)

Excel:
- openpyxl (>=3.1.5)

Image:
- Pillow (>=10.4.0)

Frontend:
- Server-rendered Jinja2 + Bootstrap 5
- Vanilla JavaScript (fetch API) untuk interaksi tanpa reload halaman
```

## Installation

1. CLONE/COPY PROJECT ke lokasi kerja Anda.
2. BUAT VIRTUAL ENVIRONMENT (opsional tapi disarankan):
   ```bash
   python -m venv venv
   venv\Scripts\activate         # Windows
   source venv/bin/activate      # Linux/Mac
   ```
3. INSTALL DEPENDENCY:
   ```bash
   pip install -r requirements.txt
   ```
4. SETUP DATABASE — lihat [Configuration](#configuration). Untuk mulai cepat tanpa MySQL, cukup set USE_SQLITE=1. Untuk MySQL, pastikan Laragon menyala dan database budget_app sudah dibuat (CREATE DATABASE budget_app; lewat HeidiSQL/phpMyAdmin).
5. TIDAK PERLU MIGRASI MANUAL — app.py memanggil db.create_all() otomatis saat aplikasi dijalankan (lihat init_db() di app.py), asal database MySQL-nya sendiri sudah ada.
6. JALANKAN APLIKASI — lihat [Running](#running).

## Configuration

Environment variable yang dibaca `config.py`:

| Variable | Default | Keterangan |
|---|---|---|
| USE_SQLITE | "0" | Set "1" untuk pakai SQLite (instance/budget.db) alih-alih MySQL |
| DB_HOST | 127.0.0.1 | Host MySQL (hanya dipakai jika USE_SQLITE bukan "1") |
| DB_PORT | 3306 | Port MySQL |
| DB_USER | root | User MySQL (default Laragon) |
| DB_PASSWORD | "" (kosong) | Password MySQL (default Laragon) |
| DB_NAME | budget_app | Nama database MySQL |

Tidak ditemukan environment variable lain di source code selain yang tercantum di atas.

Konfigurasi tetap (di `config.py`, tidak bisa diubah lewat env var):

| Konfigurasi | Nilai | Keterangan |
|---|---|---|
| SQLALCHEMY_TRACK_MODIFICATIONS | False | |
| JSON_AS_ASCII | False | supaya response JSON tidak meng-escape karakter non-ASCII |
| MAX_CONTENT_LENGTH | 8 MB | batas ukuran upload |
| UPLOAD_FOLDER | static/uploads/items/ | lokasi penyimpanan file gambar item |
| ALLOWED_IMAGE_EXT | png, jpg, jpeg, webp, gif | ekstensi gambar yang diterima |
| THUMB_CANVAS_SIZE | 300 x 300 px | ukuran kanvas standar gambar tersimpan |
| EXPORT_IMAGE_PX | 130 px | ukuran gambar saat ditampilkan di Excel export |
| EXPORT_ROW_HEIGHT | 100 pt | tinggi baris Excel export |

## Running

```bash
python app.py
```

Aplikasi berjalan di `http://0.0.0.0:5000` dengan `debug=True` (lihat `if __name__ == "__main__":` di `app.py`). Tabel database (`projects`, `items`, `custom_columns`, `history`) otomatis dibuat sendiri saat pertama kali dijalankan.

Untuk development cepat dengan SQLite (tanpa Laragon/MySQL):
```bash
# Windows cmd
set USE_SQLITE=1 && python app.py

# PowerShell
$env:USE_SQLITE=1; python app.py

# Linux/Mac
USE_SQLITE=1 python app.py
```

Kalau konfigurasi MySQL salah (Laragon belum jalan / database belum dibuat), aplikasi akan mencetak pesan error dengan langkah perbaikan yang jelas di terminal (lihat `init_db()` di `app.py`).

> CATATAN PRODUKSI: untuk pemakaian sehari-hari/produksi (bukan sekadar development), jalankan lewat WSGI server seperti waitress atau gunicorn, bukan python app.py langsung — app.py memakai server development bawaan Flask (debug=True).

## Project Structure

```text
budgetapp/
├── app.py               # Entry point: buat Flask app, load config, init extension,
│                         #   register 7 blueprint, jalankan server. ~92 baris.
├── app.py.backup         # Backup app.py versi ORIGINAL (919 baris, sebelum refactor)
│                         #   -- referensi historis, TIDAK dipakai aplikasi saat runtime.
├── config.py             # Semua konfigurasi (database URI, upload, ukuran gambar, dll).
├── extensions.py         # Instance SQLAlchemy (db = SQLAlchemy()) tanpa terikat app,
│                         #   supaya model tidak perlu import app.py (hindari circular import).
├── requirements.txt       # Daftar dependency Python.
│
├── models/                # Definisi tabel database (SQLAlchemy models): Project, Item,
│                          #   CustomColumn, History.
├── routes/                # Endpoint HTTP, dikelompokkan per Blueprint/fitur (7 file).
├── services/              # Business logic reusable: history, image processing, Excel.
├── utils/                 # Helper generik: parsing tanggal, konversi angka.
│
├── templates/              # Template HTML (Jinja2): base, index, project, history, laporan.
├── static/                 # CSS, JavaScript, dan file gambar item yang diupload.
│   └── uploads/items/       # Lokasi fisik file gambar item (path relatifnya ada di DB).
└── instance/                # Lokasi file database SQLite (kalau USE_SQLITE=1).
```

Penjelasan mendalam tiap layer ada di ARCHITECTURE.md. Daftar lengkap 22 endpoint ada di API.md. Struktur database & relasi ada di DATABASE.md. Panduan melanjutkan development ada di DEVELOPMENT.md.

## Struktur Data Mengacu ke File Excel Asli

Struktur tabel dinamis di aplikasi ini dibuat mengikuti pola file Excel budget yang dipakai sebelumnya: 1 tabel (PROJECT) = 1 sheet/klien, dengan kolom PPN dibuat generik (persen bebas per item) supaya cocok untuk semua jenis penawaran. Data lama di Excel tidak di-import otomatis — data dimasukkan ulang lewat UI, dan sejak itu semua perubahan otomatis tercatat di Riwayat.
