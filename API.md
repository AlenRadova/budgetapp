# API.md — BudgetApp

Dokumentasi seluruh 22 endpoint, dikelompokkan per Blueprint. Setiap endpoint diambil langsung dari kode di `routes/` — parameter, format request/response, dan status code mengikuti implementasi aktual.

> Tidak ada autentikasi di endpoint manapun (dikonfirmasi dari source code).

---

## Pages (`routes/pages.py`, Blueprint `pages`) — 4 endpoint

Endpoint ini merender halaman HTML, bukan JSON. Data tabel diambil terpisah oleh JavaScript lewat endpoint API di bawah setelah halaman dimuat.

### `GET /`
- Purpose: Dashboard — daftar semua tabel/project, diurutkan berdasarkan `updated_at` terbaru.
- Response: halaman HTML (`index.html`).

### `GET /project/<int:project_id>`
- Purpose: Halaman detail 1 tabel — tempat input/edit item.
- Parameters: `project_id` (path, integer).
- Response: halaman HTML (`project.html`). 404 kalau `project_id` tidak ditemukan (`get_or_404`).

### `GET /history`
- Purpose: Halaman riwayat perubahan (shell HTML saja; data diambil lewat `GET /api/history`).
- Response: halaman HTML (`history.html`).

### `GET /laporan`
- Purpose: Halaman laporan/filter item lintas tabel (shell HTML saja; data diambil lewat `GET /api/items/filter`).
- Response: halaman HTML (`laporan.html`).

---

## Project (`routes/project.py`, Blueprint `project`) — 4 endpoint

### `GET /api/projects`
- Purpose: Ambil daftar semua project, diurutkan `updated_at` terbaru.
- Response: `200` — array of Project object (lihat `Project.to_dict()` di DATABASE.md).

### `POST /api/projects`
- Purpose: Buat project baru.
- Request body (JSON): `{"name": "string (wajib)", "description": "string (opsional)"}`
- Response:
  - `201` — object Project yang baru dibuat.
  - `400` — `{"error": "Nama tabel wajib diisi"}` kalau `name` kosong.
- Side effect: mencatat `log_history(action="created", entity="project")`.

### `PUT /api/projects/<int:project_id>`
- Purpose: Update nama/deskripsi project.
- Parameters: `project_id` (path, integer).
- Request body (JSON): `{"name": "string (opsional)", "description": "string (opsional)"}` — field yang tidak dikirim tidak diubah.
- Response: `200` — object Project terbaru. `404` kalau `project_id` tidak ada.
- Side effect: mencatat `log_history` dengan action `"renamed"` (kalau `name` berubah) atau `"updated"` (kalau tidak).

### `DELETE /api/projects/<int:project_id>`
- Purpose: Hapus project beserta seluruh item & custom column di dalamnya (cascade delete lewat relationship SQLAlchemy).
- Parameters: `project_id` (path, integer).
- Response: `200` — `{"ok": true}`. `404` kalau tidak ada.
- Side effect: mencatat `log_history(action="deleted", entity="project")` sebelum delete dieksekusi (supaya `project.items` masih bisa dihitung untuk pesan detail).

---

## Custom Column (`routes/custom_column.py`, Blueprint `custom_column`) — 4 endpoint

### `GET /api/projects/<int:project_id>/columns`
- Purpose: Ambil daftar kolom custom milik satu project, urut berdasarkan `position`.
- Parameters: `project_id` (path, integer).
- Response: `200` — array of CustomColumn object. `404` kalau project tidak ada.

### `POST /api/projects/<int:project_id>/columns`
- Purpose: Tambah kolom custom baru ke sebuah project.
- Parameters: `project_id` (path, integer).
- Request body (JSON): `{"name": "string (wajib)"}`
- Response: `201` — object CustomColumn baru. `400` kalau `name` kosong. `404` kalau project tidak ada.
- Catatan: `position` otomatis diisi `max(position) + 1` di antara kolom milik project yang sama.
- Side effect: `log_history(action="created", entity="column")`.

### `PUT /api/columns/<int:column_id>`
- Purpose: Ganti nama kolom custom.
- Parameters: `column_id` (path, integer).
- Request body (JSON): `{"name": "string (wajib)"}`
- Response: `200` — object CustomColumn terbaru. `400` kalau `name` kosong. `404` kalau `column_id` tidak ada.
- Side effect: `log_history(action="renamed", entity="column")` (hanya jika project pemilik kolom masih ada).

### `DELETE /api/columns/<int:column_id>`
- Purpose: Hapus kolom custom. Catatan: ini tidak menghapus data `extra_data` yang sudah tersimpan di item manapun — kolom yang dihapus hanya tidak lagi tampil sebagai kolom terdefinisi.
- Parameters: `column_id` (path, integer).
- Response: `200` — `{"ok": true}`. `404` kalau tidak ada.
- Side effect: `log_history(action="deleted", entity="column")`.

---

## Item (`routes/item.py`, Blueprint `item`) — 6 endpoint

### `GET /api/projects/<int:project_id>/items`
- Purpose: Ambil semua item milik sebuah project.
- Parameters: `project_id` (path, integer).
- Response: `200` — array of Item object (lihat `Item.to_dict()` di DATABASE.md). `404` kalau project tidak ada.

### `POST /api/projects/<int:project_id>/items`
- Purpose: Tambah item baru ke sebuah project.
- Parameters: `project_id` (path, integer).
- Request body (JSON):
  ```json
  {
    "id_barang": "string (wajib, jadi bagian primary key)",
    "sparepart": "string (opsional)",
    "deskripsi": "string (opsional)",
    "qty": "number (opsional, default 1)",
    "satuan": "string (opsional, default 'Unit')",
    "harga_pcs": "number (opsional, default 0)",
    "ppn_percent": "number (opsional, default 0)",
    "extra_data": "object (opsional, key = id CustomColumn sebagai string)"
  }
  ```
- Response:
  - `201` — object Item baru (termasuk field kalkulasi harga).
  - `400` — `{"error": "ID Barang wajib diisi..."}` kalau `id_barang` kosong, atau `{"error": "ID Barang '<x>' sudah dipakai..."}` kalau bentrok dengan item lain di project yang sama.
  - `404` — project tidak ada.
- Side effect: `log_history(action="created", entity="item", after=item.to_dict())`; `project.updated_at` ikut diperbarui.

### `PUT /api/projects/<int:project_id>/items/<path:id_barang>`
- Purpose: Update item. Catatan penting: `id_barang` bisa ikut diganti lewat body request (karena ia adalah primary key, bukan sekadar field biasa).
- Parameters: `project_id` (path, integer), `id_barang` (path, string, pakai `<path:...>` supaya boleh mengandung karakter `/`).
- Request body (JSON): field apapun dari daftar di atas (semua opsional, hanya field yang dikirim yang diubah), plus opsional `"id_barang": "string baru"` untuk ganti ID.
- Response: `200` — object Item terbaru. `400` kalau `id_barang` baru bentrok dengan item lain. `404` kalau item tidak ditemukan.
- Side effect: `log_history(action="updated", entity="item", before=..., after=...)`.

### `DELETE /api/projects/<int:project_id>/items/<path:id_barang>`
- Purpose: Hapus item (termasuk file gambar terkait, kalau ada).
- Parameters: `project_id` (path, integer), `id_barang` (path, string).
- Response: `200` — `{"ok": true}`. `404` kalau item tidak ditemukan.
- Side effect: file gambar dihapus dari disk (`_delete_image_file`); `log_history(action="deleted", entity="item", before=...)`.

### `POST /api/projects/<int:project_id>/items/<path:id_barang>/gambar`
- Purpose: Upload/ganti gambar item.
- Parameters: `project_id` (path, integer), `id_barang` (path, string).
- Request: `multipart/form-data`, field file bernama `file`.
- Response:
  - `200` — object Item dengan `gambar_url` terbaru.
  - `400` — tidak ada file (`"Tidak ada file yang diupload"`), format tidak didukung (`"Format file tidak didukung..."`), atau gagal diproses (`"Gagal memproses gambar..."`).
  - `404` — item tidak ditemukan.
- Side effect: gambar lama (kalau ada) dihapus dari disk sebelum yang baru disimpan; `log_history(action="updated", entity="item")`.

### `DELETE /api/projects/<int:project_id>/items/<path:id_barang>/gambar`
- Purpose: Hapus gambar item (item tetap ada, hanya gambarnya yang dihapus).
- Parameters: `project_id` (path, integer), `id_barang` (path, string).
- Response: `200` — object Item dengan `gambar_url: null`. `404` kalau item tidak ditemukan.
- Side effect: `log_history(action="updated", entity="item")`.

---

## Laporan (`routes/laporan.py`, Blueprint `laporan`) — 1 endpoint

### `GET /api/items/filter`
- Purpose: Filter item dari semua project sekaligus berdasarkan tanggal input (`created_at`).
- Query parameters:
  - `mode` (wajib): `date` | `month` | `year`
  - `value` (wajib): sesuai `mode` — `"YYYY-MM-DD"` untuk `date`, `"YYYY-MM"` untuk `month`, `"YYYY"` untuk `year`
- Response:
  - `200` — `{"items": [...Item.to_dict() + project_name...], "grand_total": number, "count": integer}`
  - `400` — `{"error": "mode dan value wajib diisi"}` atau `{"error": "Format filter tidak valid"}`
- Catatan: setiap item di response punya field tambahan `project_name` (nama project pemiliknya, atau `"(tabel terhapus)"` kalau project sudah dihapus tapi itemnya entah bagaimana masih ada).

---

## Export (`routes/export.py`, Blueprint `export`) — 1 endpoint

### `GET /api/export`
- Purpose: Export 1 atau beberapa project ke satu file Excel (`.xlsx`), 1 sheet per project.
- Query parameters: `project_ids` (wajib) — daftar ID project dipisah koma, mis. `?project_ids=1,3,5`.
- Response:
  - `200` — file `.xlsx` (`Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`), dikirim sebagai attachment. Nama file: `Budget_<nama_project>.xlsx` (1 project) atau `Budget_Export_<timestamp>.xlsx` (lebih dari 1 project).
  - `400` — `{"error": "Pilih minimal 1 tabel untuk diexport"}` kalau `project_ids` kosong/tidak valid.
  - `404` — `{"error": "Tabel tidak ditemukan"}` kalau semua ID tidak cocok project manapun.

---

## History (`routes/history.py`, Blueprint `history`) — 2 endpoint

### `GET /api/history`
- Purpose: Ambil log riwayat, dengan filter opsional. Maksimal 500 entri terbaru.
- Query parameters (semua opsional):
  - `project_id` — filter berdasarkan ID project (integer)
  - `action` — filter berdasarkan aksi (`created`/`updated`/`deleted`/`renamed`)
  - `entity` — filter berdasarkan jenis entitas (`project`/`item`/`column`)
  - `q` — keyword, dicocokkan ke `detail` atau `project_name` (pakai `LIKE %keyword%`)
  - `filter_mode` + `filter_value` — filter tanggal (sama seperti `/api/items/filter`: `date`/`month`/`year`)
- Response: `200` — array of History object, diurutkan `timestamp` terbaru dulu.

### `POST /api/history/<int:history_id>/restore-item`
- Purpose: Kembalikan item ke kondisi snapshot `before` dari sebuah entri history (undo edit/hapus item). Kalau item sudah terhapus permanen dari database, item baru dibuat ulang dari snapshot.
- Parameters: `history_id` (path, integer).
- Response:
  - `200` — object Item hasil restore.
  - `400` — beberapa kondisi: entri bukan tentang item / tidak punya snapshot `before` (`"Entri history ini tidak bisa dipulihkan"`), project asal sudah tidak ada (`"Tabel asal sudah tidak ada"`), atau snapshot tidak punya `id_barang` (`"Snapshot lama ini tidak punya ID Barang..."`).
  - `404` — `history_id` tidak ditemukan.
- Side effect: mencatat entri history baru (`action="updated"`) untuk aksi restore itu sendiri.

---

## Ringkasan

| Blueprint | Jumlah Endpoint |
|---|---|
| `pages` | 4 |
| `project` | 4 |
| `custom_column` | 4 |
| `item` | 6 |
| `laporan` | 1 |
| `export` | 1 |
| `history` | 2 |
| Total | 22 |

22/22 endpoint documented.
