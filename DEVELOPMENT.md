# DEVELOPMENT.md — BudgetApp

Panduan ini untuk developer yang akan melanjutkan/memelihara project ini.

## Development Workflow

Alur yang disarankan untuk setiap perubahan:

```text
1. Baca README.md untuk konteks umum aplikasi.
2. Baca ARCHITECTURE.md untuk paham layer mana yang bertanggung jawab atas apa.
3. Tentukan module/file yang relevan (lihat "Where to Make Changes" di bawah).
4. Ubah satu bagian pada satu waktu.
5. Jalankan aplikasi (python app.py, atau USE_SQLITE=1 python app.py untuk test cepat)
   dan uji manual perubahan Anda lewat browser.
6. Cek ulang API.md kalau perubahan menyentuh endpoint -- pastikan URL, method,
   dan format request/response tetap terdokumentasi dengan benar.
7. Commit perubahan.
```

Project ini TIDAK PUNYA AUTOMATED TEST SUITE (tidak ditemukan folder tests/ atau file test_.py di source code) — verifikasi saat ini murni manual lewat menjalankan aplikasi dan mencoba fitur terkait di browser.

## Where to Make Changes

| Ingin mengubah... | Ubah di... |
|---|---|
| Halaman baru / navigasi | `routes/pages.py` + `templates/` |
| Tampilan/behavior frontend (tanpa ubah data) | `templates/.html`, `static/js/.js`, `static/css/style.css` |
| Endpoint Project (CRUD tabel) | `routes/project.py` |
| Endpoint Custom Column | `routes/custom_column.py` |
| Endpoint Item (CRUD baris + gambar) | `routes/item.py` |
| Endpoint Laporan/filter | `routes/laporan.py` |
| Endpoint Export Excel | `routes/export.py` (orkestrasi) + `services/excel_service.py` (logic & formatting) |
| Endpoint History/restore | `routes/history.py` |
| Struktur/field database | `models/.py` — lihat "Important Constraints" di bawah sebelum mengubah apapun di sini |
| Cara pencatatan history | `services/history_service.py` (`log_history()`) |
| Cara upload/resize/hapus gambar | `services/image_service.py` |
| Format/isi file Excel export | `services/excel_service.py` |
| Konfigurasi (DB URI, folder upload, dll) | `config.py` |
| Koneksi database / extension Flask lain | `extensions.py` |
| Startup aplikasi / registrasi blueprint | `app.py` |
| Helper generik (parsing angka/tanggal) | `utils/helpers.py`, `utils/date_utils.py` |

## Important Constraints

Hal-hal yang WAJIB diperhatikan sebelum mengubah kode, berdasarkan implementasi aktual:

1. ITEM PUNYA COMPOSITE PRIMARY KEY (PROJECT_ID, ID_BARANG) — bukan id auto-increment. Query/update terhadap Item di seluruh routes/item.py dan routes/history.py menggunakan db.session.get(Item, (project_id, id_barang)) dengan urutan tuple ini. Jangan ubah urutan atau tipe.
2. HISTORY.PROJECT_ID SENGAJA BUKAN FOREIGNKEY. Ini menjaga agar riwayat tetap ada walau project sumbernya sudah dihapus. Jangan "diperbaiki" jadi ForeignKey.
3. NILAI CUSTOM COLUMN DISIMPAN DI ITEM.EXTRA_DATA sebagai JSON, dikunci oleh id milik CustomColumn (bukan nama). Lihat DATABASE.md untuk detail.
4. ITEM.GAMBAR MENYIMPAN PATH RELATIF, bukan path absolut dan bukan isi file. File fisiknya ada di static/uploads/items/. Kalau folder ini tidak ikut dipindah saat deploy/backup, semua link gambar akan patah walau datanya di database tetap ada.
5. FORMAT EXCEL EXPORT (SERVICES/EXCEL_SERVICE.PY) SUDAH DIPAKAI SECARA AKTIF — header, urutan kolom, style warna, ukuran gambar (EXPORT_IMAGE_PX), dan baris TOTAL sudah sesuai kebutuhan pengguna saat ini. Ubah hanya kalau memang diminta, dan pertimbangkan dampaknya ke file Excel yang sudah pernah dihasilkan/dipakai user.
6. JANGAN PINDAHKAN LOGIC ROUTE/MODEL/SERVICE KEMBALI KE APP.PY. app.py harus tetap murni entry point (lihat ARCHITECTURE.md).
7. NAMA BLUEPRINT DAN ENDPOINT FLASK HARUS DIPERTAHANKAN (pages, project, custom_column, item, laporan, export, history). Template memakai url_for('pages.index'), dst — mengganti nama Blueprint akan membuat url_for() di template gagal (BuildError).
8. LOG_HISTORY() TIDAK MELAKUKAN COMMIT SENDIRI — pemanggilnya (di routes/) yang bertanggung jawab memanggil db.session.commit() setelahnya, supaya history dan perubahan data lain tersimpan dalam satu transaksi.
9. TIDAK ADA AUTENTIKASI/OTORISASI di endpoint manapun. Kalau project ini akan dikembangkan jadi sistem multi-user, ini perlu ditambahkan terlebih dahulu sebelum deployment ke luar lingkungan personal.

## Common Pitfalls

Kesalahan yang mudah terjadi kalau tidak familiar dengan struktur project ini:

- Lupa import model baru di `models/__init__.py` (dan `app.py`). Kalau menambah model baru tapi tidak pernah di-import di manapun sebelum `db.create_all()` dipanggil, SQLAlchemy tidak akan membuat tabelnya. Lihat komentar di `app.py` baris import model dan `models/__init__.py`.
- Menganggap `Item` punya kolom `id`. Tidak ada — primary key-nya `(project_id, id_barang)`. Kode yang mengasumsikan `item.id` akan error (`AttributeError`).
- Menulis `url_for('index')` (tanpa prefix Blueprint) di template baru. Sejak refactor, semua route halaman ada di Blueprint `pages`, jadi endpoint name-nya adalah `pages.index`, `pages.project_detail`, `pages.laporan_page`, `pages.history_page` — bukan nama polos.
- Mengubah `Item.gambar` jadi path absolut — akan merusak cara file dilayani lewat `/static/...` dan cara `services/image_service.py`/`services/excel_service.py` mencari file di disk (keduanya menghitung path lewat `current_app.static_folder` + path relatif).
- Menambahkan constraint ForeignKey ke `History.project_id` — akan mengubah behavior inti fitur History saat project dihapus (lihat Constraint #2 di atas).
- Mengubah struktur `extra_data` jadi bukan flat JSON object (mis. nested object atau array) — kode yang membaca (`extra_data_dict`) dan menulis (`routes/item.py`) mengasumsikan bentuknya selalu `{"<column_id>": "value"}`.
- Menjalankan `python app.py` untuk production — ini memakai server development Flask (`debug=True`). Untuk produksi gunakan WSGI server (`waitress`/`gunicorn`), sesuai catatan di README.md.

## Dependency Baru

Kalau perlu menambah dependency Python baru, tambahkan ke `requirements.txt` dengan versi minimum yang jelas (ikuti pola yang sudah ada, mis. `nama-package>=x.y.z`). Jangan menghapus dependency yang sudah ada di `requirements.txt` (`Flask`, `Flask-SQLAlchemy`, `PyMySQL`, `openpyxl`, `Pillow`) kecuali benar-benar dipastikan tidak dipakai lagi di seluruh source code.
