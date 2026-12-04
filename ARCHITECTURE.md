# ARCHITECTURE.md — BudgetApp

Dokumen ini menjelaskan struktur kode BudgetApp setelah refactor (Stage 1–9): dari satu file `app.py` (919 baris, lihat `app.py.backup`) menjadi beberapa layer dengan tanggung jawab terpisah.

## Diagram Alur Umum

```text
Browser
   │
   │  (fetch API / navigasi halaman)
   ▼
Flask Routes (routes/.py, 7 Blueprint)
   │
   ├──────────────────────┐
   ▼                       ▼
Models (models/.py)   Services (services/.py)
   │                       │
   ▼                       ├── excel_service.py   -> generate file .xlsx (openpyxl)
Database                   ├── image_service.py   -> resize & simpan gambar (Pillow)
(MySQL/SQLite)             └── history_service.py -> catat log_history() ke DB
                                │
                                ▼
                          Models (History)
                                │
                                ▼
                            Database
```

Alur khas satu request (contoh: update item):
```text
1. Browser (project.js) -> fetch PUT /api/projects/<id>/items/<id_barang>
2. routes/item.py: api_update_item()
     - ambil Item dari database via db.session.get()
     - simpan snapshot "before" (item.to_dict())
     - update field sesuai body request
     - panggil services/history_service.log_history() untuk catat perubahan
     - db.session.commit()
3. Response JSON balik ke browser -> project.js update tampilan tabel
```

`utils/` (helper generik) dipakai lintas layer mana pun yang membutuhkan — tidak spesifik ke satu arah panah di diagram.

## Arah Dependency (Import)

```text
app.py
  │
  ▼
routes/  ──────────► services/ ──────────► models/ ──────────► extensions/
  │                      │                    │
  └──────────────────────┴────────────────────┴───────► utils/ (dipakai siapa saja)
```

Aturan yang dijaga ketat (diaudit di setiap tahap refactor, termasuk Stage 9):
- `models/` tidak pernah import dari `routes/`, `services/`, atau `app.py`.
- `services/` tidak pernah import dari `routes/` atau `app.py`.
- `routes/` tidak pernah import dari `app.py`.
- `utils/` tidak import apapun dari layer lain (murni helper berdiri sendiri).
- Tidak ada `from app import ...` di manapun selain `app.py` itu sendiri.

## Tanggung Jawab Tiap Layer

### `app.py`
Application entry point. Hanya berisi:
- Pembuatan Flask app (`create_app()`)
- Load konfigurasi (`app.config.from_object(Config)`)
- Inisialisasi extension (`db.init_app(app)`)
- Import model (`from models import Project, Item, CustomColumn, History`) — wajib ada meski terlihat "tidak dipakai langsung", karena SQLAlchemy hanya membuat tabel untuk model yang sudah di-import sebelum `db.create_all()` dipanggil.
- Registrasi 7 Blueprint
- `init_db()` — memanggil `db.create_all()`, dibungkus try/except dengan pesan error khusus Laragon/MySQL kalau koneksi gagal
- `app.run()` di dalam `if __name__ == "__main__":`

Tidak boleh berisi route/model/service — kalau menemukan kode seperti itu di `app.py`, itu adalah regresi dari struktur Stage 1–8.

### `config.py`
Semua nilai konfigurasi: koneksi database (MySQL/SQLite, termasuk logic `USE_SQLITE`), folder upload gambar, ukuran kanvas gambar, konstanta ukuran gambar/baris Excel export, dan class `Config` (dipakai `app.config.from_object`). Lihat README.md bagian Configuration untuk daftar lengkap.

### `extensions.py`
Berisi hanya `db = SQLAlchemy()` — sengaja dibuat tanpa app terikat, supaya `models/.py` bisa `from extensions import db` tanpa perlu import `app.py` (yang akan menyebabkan circular import, karena `app.py` sendiri butuh import model).

### `models/`
Definisi tabel database (SQLAlchemy `db.Model`), lengkap dengan computed property dan `to_dict()` masing-masing.

| File | Model | Isi Utama |
|---|---|---|
| `project.py` | `Project` | Data tabel/klien; relationship ke `Item` dan `CustomColumn`; property `item_count`, `grand_total` |
| `item.py` | `Item` | Baris barang; primary key komposit `(project_id, id_barang)`; property kalkulasi harga/PPN |
| `custom_column.py` | `CustomColumn` | Definisi kolom tambahan per project |
| `history.py` | `History` | Log audit trail; `project_id` sengaja bukan ForeignKey |

Detail lengkap field ada di DATABASE.md.

### `routes/`
Endpoint HTTP — request parsing, pemanggilan model/service, dan response. Dikelompokkan per Blueprint:

| File | Blueprint | Tanggung Jawab |
|---|---|---|
| `pages.py` | `pages_bp` | 4 route render halaman (`/`, `/project/<id>`, `/history`, `/laporan`) — tidak ada logic API, murni `render_template()` |
| `project.py` | `project_bp` | CRUD Project (`/api/projects...`) |
| `custom_column.py` | `custom_column_bp` | CRUD CustomColumn (`/api/projects/<id>/columns`, `/api/columns/<id>`) |
| `item.py` | `item_bp` | CRUD Item + upload/hapus gambar (`/api/projects/<id>/items...`) |
| `laporan.py` | `laporan_bp` | Filter item lintas tabel berdasarkan tanggal (`/api/items/filter`) |
| `export.py` | `export_bp` | Export ke Excel (`/api/export`) — murni orkestrasi, logic Excel di `services/excel_service.py` |
| `history.py` | `history_bp` | List/filter history + restore item (`/api/history...`) |

### `services/`
Business logic reusable yang dipanggil dari lebih dari satu tempat di `routes/`.

| File | Fungsi Utama | Dipakai Oleh |
|---|---|---|
| `history_service.py` | `log_history(project, action, entity, detail, before, after)` | `routes/project.py`, `routes/custom_column.py`, `routes/item.py`, `routes/history.py` (13 titik pemanggilan total) |
| `image_service.py` | `_allowed_image_filename()`, `_save_standardized_image()`, `_delete_image_file()` | `routes/item.py` |
| `excel_service.py` | `build_export_file(projects)` (dan helper internal `_safe_sheet_title`, `_write_project_sheet`) | `routes/export.py` |

### `utils/`
Helper generik, tidak spesifik ke satu domain/fitur:

| File | Isi |
|---|---|
| `helpers.py` | `_to_float(val, default)` — konversi string/None ke float dengan fallback aman |
| `date_utils.py` | `parse_date_range(mode, value)` — ubah filter `date`/`month`/`year` jadi rentang `[start, end)` datetime |

### `templates/` & `static/`
Tidak berubah dari sebelum refactor — server-rendered Jinja2 (`templates/`) + vanilla JavaScript (`static/js/`) yang berkomunikasi dengan endpoint `/api/...` lewat `fetch()`. Lihat API.md untuk daftar endpoint yang dipanggil frontend.

## Catatan Desain Penting

- `current_app.static_folder` menggantikan `app.static_folder` di `services/image_service.py` dan `services/excel_service.py`. Ini murni penyesuaian pola (karena kedua file itu tidak lagi punya akses langsung ke object `app` tanpa circular import), bukan perubahan behavior — nilainya identik selama dipanggil di dalam request context (yang selalu terjadi, karena kedua fungsi hanya dipanggil dari dalam route handler).
- `log_history()` tidak melakukan `db.session.commit()` sendiri — ia hanya `db.session.add()`. Commit dilakukan oleh route pemanggilnya (biasanya di baris terakhir fungsi route), supaya history dan perubahan data lainnya tersimpan dalam satu transaksi yang sama.
