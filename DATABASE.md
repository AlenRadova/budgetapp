# DATABASE.md — BudgetApp

Struktur database diambil langsung dari `models/.py`. Database yang dipakai adalah MySQL (default) atau SQLite (opsi development, `USE_SQLITE=1`) — schema yang sama berlaku untuk keduanya (SQLAlchemy menangani perbedaan dialect).

## Diagram Relasi

```text
Project (projects)
   │
   ├──< Item (items)              [1-to-many, cascade delete]
   │
   └──< CustomColumn (custom_columns)  [1-to-many, cascade delete]

History (history)                 [BERDIRI SENDIRI -- project_id BUKAN ForeignKey]
```

---

## `Project` (table: `projects`)

File: `models/project.py`

| Field | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | Integer | Primary Key | |
| `name` | String(255) | `nullable=False` | Nama tabel/klien |
| `description` | String(500) | default `""` | |
| `created_at` | DateTime | default `utcnow()` | |
| `updated_at` | DateTime | default & `onupdate` `utcnow()` | Diperbarui otomatis setiap kali project atau item di dalamnya berubah |

Relationship:
- `items` — one-to-many ke `Item`, `cascade="all, delete-orphan"` (hapus project = hapus semua itemnya), diurutkan berdasarkan `Item.position`. `backref="project"` — dari `Item`, bisa akses `item.project`.
- `custom_columns` — one-to-many ke `CustomColumn`, cascade sama, diurutkan `CustomColumn.position`. `backref="project"`.

Computed property (bukan kolom database):
- `item_count` — `len(self.items)`
- `grand_total` — jumlah `harga_jual_total` seluruh item di project ini

`to_dict(with_items=False)` — kalau `with_items=True`, menyertakan array `items` (masing-masing lewat `Item.to_dict()`).

---

## `Item` (table: `items`)

File: `models/item.py`

PENTING — PRIMARY KEY KOMPOSIT: Item TIDAK PUNYA KOLOM ID. Primary key-nya adalah gabungan (project_id, id_barang) — bukan single primary key. id_barang diinput manual oleh user (bukan auto-increment), dan hanya wajib unik di dalam satu project — ID Barang yang sama boleh dipakai ulang di project lain.

| Field | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `project_id` | Integer | Primary Key (bagian 1/2), `ForeignKey("projects.id")` | |
| `id_barang` | String(100) | Primary Key (bagian 2/2) | Kode barang, diinput user, wajib unik per-project |
| `position` | Integer | default `0` | Urutan tampil baris |
| `sparepart` | String(500) | default `""` | Nama barang |
| `deskripsi` | Text | default `""` | Keterangan tambahan, mendukung multi-baris |
| `qty` | Float | default `1` | |
| `satuan` | String(50) | default `"Unit"` | |
| `harga_pcs` | Float | default `0` | Harga per pcs, sebelum PPN |
| `ppn_percent` | Float | default `0` | Persentase PPN yang diinput user |
| `gambar` | String(300) | default `""` | Path relatif file gambar (relatif terhadap folder `static/`), bukan path absolut dan bukan isi file |
| `extra_data` | Text | default `"{}"` | JSON string — nilai kolom custom, lihat bagian [Item.extra_data](#itemextra_data) |
| `created_at` | DateTime | default `utcnow()` | Dipakai sebagai basis filter Laporan (`/api/items/filter`) |
| `updated_at` | DateTime | default & `onupdate` `utcnow()` | |

Computed property (bukan kolom database) — semua dihitung on-the-fly dari `harga_pcs`, `ppn_percent`, `qty`:
- `ppn_per_pcs` = `harga_pcs  (ppn_percent / 100)`, dibulatkan 2 desimal
- `harga_final_pcs` = `harga_pcs + ppn_per_pcs`
- `harga_total_sebelum_ppn` = `harga_pcs  qty`
- `harga_jual_total` = `harga_final_pcs  qty` — ini yang dipakai sebagai "Total" per baris & basis `grand_total`
- `extra_data_dict` — hasil `json.loads(extra_data)`, aman terhadap data korup (return `{}` kalau gagal parse)

`to_dict()` menyertakan semua field di atas plus `gambar_url` (`/static/<gambar>` atau `null`), `tanggal_input` (format `DD-MM-YYYY`), `tanggal_input_iso` (format `YYYY-MM-DD`).

---

## `CustomColumn` (table: `custom_columns`)

File: `models/custom_column.py`

| Field | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | Integer | Primary Key | |
| `project_id` | Integer | `ForeignKey("projects.id")`, `nullable=False` | |
| `name` | String(100) | `nullable=False` | Nama kolom (bisa diganti kapan saja) |
| `position` | Integer | default `0` | Urutan tampil kolom |
| `created_at` | DateTime | default `utcnow()` | |

Cara kerja: kolom ini hanya menyimpan definisi kolom (nama + urutan). Nilai aktualnya per item tersimpan di `Item.extra_data` (lihat di bawah), dikunci pakai `id` dari `CustomColumn` ini (bukan nama) — supaya kalau kolom di-rename, nilai yang sudah tersimpan tidak perlu migrasi/berubah.

---

## `History` (table: `history`)

File: `models/history.py`

PENTING — PROJECT_ID BUKAN FOREIGNKEY. Ini desain yang sengaja, bukan bug: History.project_id adalah kolom Integer biasa tanpa constraint foreign key ke projects.id. Alasannya: kalau sebuah project dihapus, entri history yang mencatat aksi-aksi pada project tersebut harus tetap ada sebagai jejak audit — kalau project_id dibuat sebagai ForeignKey (apalagi dengan cascade delete), riwayatnya akan ikut terhapus atau insert-nya akan gagal begitu project sudah tidak ada. Jangan "memperbaiki" ini menjadi ForeignKey — itu akan mengubah behavior inti fitur History.

| Field | Tipe | Constraint | Keterangan |
|---|---|---|---|
| `id` | Integer | Primary Key | |
| `timestamp` | DateTime | default `utcnow()` | |
| `project_id` | Integer | BUKAN ForeignKey, `nullable=True` | Disimpan sebagai referensi id biasa saja |
| `project_name` | String(255) | default `""` | Disalin sebagai teks pada saat pencatatan, supaya nama project tetap terbaca di history meski project aslinya sudah dihapus |
| `action` | String(50) | | `created` / `updated` / `deleted` / `renamed` |
| `entity` | String(50) | | `project` / `item` / `column` |
| `detail` | Text | default `""` | Deskripsi human-readable, mis. `"Item 'Baut M8' (ID Barang: SP-001) ditambahkan ke 'PT Contoh'"` |
| `before` | Text | default `""` | JSON snapshot data sebelum perubahan (opsional, tergantung aksi) |
| `after` | Text | default `""` | JSON snapshot data sesudah perubahan (opsional) |

`before`/`after` inilah yang dipakai fitur restore item (`POST /api/history/<id>/restore-item`) — snapshot `before` di-`json.loads()` lalu field-fieldnya dipakai untuk mengembalikan/membuat ulang `Item`.

---

## `Item.extra_data` — Cara Kerja Custom Column

Setiap `Item` punya kolom `extra_data` berisi string JSON, bentuknya:
```json
{
  "3": "Gudang A",
  "7": "PT Supplier XYZ"
}
```
Key-nya adalah `id` milik `CustomColumn` (dalam bentuk string, karena JSON key selalu string), bukan nama kolomnya. Jadi kalau ada `CustomColumn` dengan `id=3, name="Lokasi Gudang"`, maka nilai `"Gudang A"` di atas adalah isi kolom "Lokasi Gudang" untuk item tersebut.

Kenapa dikunci pakai id, bukan name: kalau nama kolom diganti (PUT /api/columns/<id>), data yang sudah tersimpan di semua item tidak perlu diubah — karena kuncinya (id) tidak berubah, hanya labelnya (name) yang berubah saat ditampilkan.

Route yang membaca/menulis `extra_data` melakukan `json.loads()`/`json.dumps()` secara langsung (lihat `routes/item.py` dan `Item.extra_data_dict` property) — tidak ada validasi schema di luar "harus berupa JSON object yang valid".
