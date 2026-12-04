# PETA PROJECT BUDGETAPP

Panduan untuk developer baru (atau siapa saja yang baru belajar coding). Dokumen ini menjelaskan project ini dengan bahasa sederhana, tanpa asumsi kamu sudah paham istilah teknis.

## MULAI DARI SINI

Bayangkan project ini seperti sebuah restoran:
- DAPUR (models/) = tempat data disimpan dan diolah
- PELAYAN (routes/) = yang menerima pesanan dari customer dan membawa makanan
- CHEF (services/) = yang memasak dan memproses pesanan khusus
- RESEP (utils/) = kumpulan rumus/cara masak yang bisa dipakai siapa saja
- MENU (templates/) = halaman yang dilihat customer
- PINTU MASUK (app.py) = yang mengatur semua orang dan membuka restoran

---

## GAMBARAN UMUM: 3 FOLDER UTAMA

Semua folder di project ini dibagi jadi 3 kelompok besar:

### TAMPILAN (Yang dilihat user)

Folder yang berisi semua yang terlihat di browser:
- templates/ → halaman HTML
- static/css/ → desain tampilan
- static/js/ → interaksi (tombol, animasi)
- static/uploads/ → gambar yang diupload user

Contoh: Kalau user buka halaman dashboard dan lihat tabel barang, semua itu dari folder TAMPILAN.

### LOGIC (Yang memproses data)

Folder yang berisi semua yang mengolah data:
- routes/ → terima permintaan dari browser, tentukan apa yang harus dilakukan
- models/ → desain dan aturan untuk tabel database
- services/ → tugas berat (proses gambar, bikin Excel, catat history)
- utils/ → rumus bantu (konversi angka, hitung tanggal)

Contoh: Kalau user klik tombol "Simpan", file di folder LOGIC yang menerima data, memvalidasi, dan menyimpan ke database.

### KONFIGURASI (Pengaturan)

File yang berisi setting aplikasi:
- app.py → pintu masuk, mengatur semuanya
- config.py → pengaturan database, upload, ukuran gambar
- extensions.py → koneksi ke database
- requirements.txt → daftar software yang dibutuhkan

Contoh: Kalau mau ganti password database, ubah di config.py atau di lingkungan sistem (environment variable).

---

## STRUKTUR FOLDER (Dijelaskan Sederhana)

### 1. FILE UTAMA (Di Folder Paling Atas)

FILE app.py
Apa: Pintu masuk aplikasi, yang pertama kali dijalankan
Fungsi: Nyalakan server, hubungkan database, atur semua bagian aplikasi
Analogi: Seperti saklar listrik utama di rumah

FILE config.py
Apa: Tempat pengaturan aplikasi
Fungsi: Simpan setting seperti password database, lokasi upload gambar, ukuran gambar
Analogi: Seperti buku panduan settingan AC/TV di rumah

FILE extensions.py
Apa: Jembatan ke database
Fungsi: Bikin koneksi ke database supaya bisa simpan/ambil data
Analogi: Seperti remote control yang connect ke TV

FILE requirements.txt
Apa: Daftar belanja library/tools yang dibutuhkan
Fungsi: Daftar semua software tambahan yang harus diinstall (Flask, Pillow, dll)
Analogi: Seperti daftar bahan untuk masak nasi goreng

FILE app.py.backup
Apa: Backup kode lama (919 baris sebelum dipecah jadi banyak file)
Fungsi: Cuma untuk referensi, TIDAK dipakai saat aplikasi jalan
Analogi: Seperti foto rumah sebelum renovasi

---

### 2. FOLDER models/ (TEMPAT DATA DISIMPAN)

Apa itu models: Ini kayak desain tabel Excel, tapi versi kode. Setiap file di sini = 1 tabel di database.

FILE project.py
Apa: Tabel daftar project/klien
Isi: id, nama project, deskripsi, tanggal dibuat
Contoh data: id=1, name="PT Maju Jaya", description="Penawaran AC", created_at="2024-01-15"

FILE item.py
Apa: Tabel barang/sparepart per project
Isi: id_barang, nama barang, qty, harga, PPN, gambar
Contoh data: id_barang="AC-001", sparepart="AC 1 PK", qty=5, harga_pcs=2000000, ppn_percent=11
PENTING: id_barang diinput manual oleh user (bukan otomatis), dan hanya wajib unik di 1 project saja

FILE custom_column.py
Apa: Tabel kolom tambahan yang dibuat user (misal "Supplier", "Gudang", dll)
Isi: id, nama kolom, urutan tampil
Contoh data: id=3, name="Lokasi Gudang", position=1

FILE history.py
Apa: Tabel riwayat semua perubahan (siapa ubah apa kapan)
Isi: waktu, nama project, aksi (created/updated/deleted), detail perubahan
Contoh data: timestamp="2024-01-15 10:30", action="created", detail="Item AC-001 ditambahkan"

---

### 3. FOLDER routes/ (PINTU MASUK REQUEST DARI BROWSER)

Apa itu routes: Ini kayak kasir di toko. Kalau browser minta "tampilkan halaman X" atau "simpan data Y", file di sini yang terima dan proses.

FILE pages.py
Fungsi: Tampilkan halaman HTML (dashboard, detail project, history, laporan)
Contoh: User buka http://localhost:5000/ → file ini kasih halaman dashboard

FILE project.py
Fungsi: Handle request tentang project (buat baru, edit nama, hapus project)
Contoh: User klik "Buat Tabel Baru" → file ini simpan ke database

FILE item.py
Fungsi: Handle request tentang barang (tambah barang, edit harga, upload gambar, hapus barang)
Contoh: User upload gambar AC → file ini yang terima dan simpan gambar

FILE custom_column.py
Fungsi: Handle request tentang kolom custom (tambah kolom baru, ganti nama, hapus kolom)

FILE laporan.py
Fungsi: Filter barang dari semua project berdasarkan tanggal

FILE export.py
Fungsi: Bikin file Excel dari data project yang dipilih

FILE history.py
Fungsi: Tampilkan riwayat perubahan, restore item yang dihapus

---

### 4. FOLDER services/ (TUKANG KHUSUS UNTUK TUGAS BERAT)

Apa itu services: Ini kayak tukang spesialis. Kalau ada kerjaan yang ribet dan dipakai di banyak tempat, dipanggil tukang dari sini.

FILE history_service.py
Fungsi: Catat semua perubahan ke tabel history
Kapan dipanggil: Setiap kali ada tambah/edit/hapus data (dari routes/)
Analogi: Kayak CCTV yang rekam semua aktivitas

FILE image_service.py
Fungsi: Proses gambar (cek format, resize jadi 300x300 px, simpan ke disk, hapus gambar lama)
Kapan dipanggil: Waktu user upload gambar barang
Analogi: Kayak foto studio yang edit foto sebelum dicetak

FILE excel_service.py
Fungsi: Bikin file Excel (.xlsx) lengkap dengan format dan gambar
Kapan dipanggil: Waktu user klik tombol "Export ke Excel"
Analogi: Kayak printer yang cetak dokumen

---

### 5. FOLDER utils/ (KOTAK PERALATAN)

Apa itu utils: Kumpulan fungsi kecil yang sering dipakai, kayak obeng/tang di toolkit.

FILE helpers.py
Fungsi: Konversi text jadi angka dengan aman (misal "1000" jadi 1000, kalau gagal jadi 0)

FILE date_utils.py
Fungsi: Ubah filter tanggal (misal "2024-01" jadi rentang 1 Jan - 31 Jan 2024)

---

### 6. FOLDER templates/ (HALAMAN HTML)

Apa: File HTML yang dilihat user di browser
Isi: base.html (template umum), index.html (dashboard), project.html (detail tabel), history.html, laporan.html

---

### 7. FOLDER static/ (GAMBAR, CSS, JAVASCRIPT)

css/style.css = desain tampilan (warna, font, ukuran)
js/ = kode JavaScript yang jalan di browser (fetch data, validasi form, dll)
uploads/items/ = LOKASI FILE GAMBAR BARANG YANG DIUPLOAD USER (PENTING: jangan hapus folder ini)

---

## BAGAIMANA SEMUA FILE SALING TERHUBUNG?

Bayangkan seperti rantai kerja di restoran:

1. CUSTOMER (Browser) pesan makanan → masuk lewat PINTU (app.py)
2. PELAYAN (routes/) terima pesanan
3. PELAYAN panggil CHEF (services/) kalau ada yang perlu dimasak khusus
4. PELAYAN ambil/simpan data dari DAPUR (models/)
5. DAPUR simpan ke KULKAS (Database)
6. PELAYAN bawa makanan jadi ke CUSTOMER

Contoh nyata: USER UPLOAD GAMBAR BARANG

1. User klik "Upload Gambar" di browser
2. Browser kirim file ke routes/item.py (PELAYAN)
3. routes/item.py panggil image_service.py (CHEF) untuk:
   - Cek format gambar OK atau tidak
   - Resize gambar jadi 300x300 pixel
   - Simpan file ke folder static/uploads/items/
4. routes/item.py simpan path gambar ke models/item.py (DAPUR)
5. models/item.py simpan ke database (KULKAS)
6. routes/item.py panggil history_service.py untuk catat "User upload gambar AC-001"
7. routes/item.py kirim response "Berhasil upload" ke browser

ATURAN PENTING:
- DAPUR (models/) tidak boleh panggil PELAYAN (routes/) atau CHEF (services/)
- CHEF (services/) tidak boleh panggil PELAYAN (routes/)
- Semua harus lewat jalur yang benar supaya tidak bingung

---

## KALAU MAU UBAH SESUATU, UBAH DI MANA?

Tabel sederhana untuk cari file yang tepat:

### MAU UBAH TAMPILAN

Mau ubah apa? → Ubah file mana?

"Ubah warna/font/ukuran text" → static/css/style.css
"Ubah layout halaman dashboard" → templates/index.html
"Ubah layout halaman detail project" → templates/project.html
"Ubah text tombol atau label" → templates/ (file HTML yang sesuai)
"Ubah behavior klik tombol (misal konfirmasi hapus)" → static/js/ (file JS yang sesuai)

### MAU UBAH DATA

Mau ubah apa? → Ubah file mana?

"Tambah kolom baru di tabel Project (misal: nomor telepon)" → models/project.py
"Tambah kolom baru di tabel Item (misal: berat barang)" → models/item.py
"Ubah cara hitung harga total" → models/item.py (bagian property)
"Ubah cara simpan gambar (misal: ukuran jadi 500x500)" → config.py (THUMB_CANVAS_SIZE) + services/image_service.py

### MAU UBAH FITUR

Mau ubah apa? → Ubah file mana?

"Tambah endpoint API baru (misal: /api/suppliers)" → Buat file baru di routes/ atau tambah di file routes/ yang ada
"Ubah format Excel (misal: tambah kolom)" → services/excel_service.py
"Ubah filter laporan (misal: filter per minggu)" → routes/laporan.py + utils/date_utils.py
"Ubah cara catat history" → services/history_service.py
"Tambah validasi (misal: harga tidak boleh minus)" → routes/ (file yang handle request)

### MAU UBAH SETTING

Mau ubah apa? → Ubah file mana?

"Ganti password database" → config.py atau environment variable DB_PASSWORD
"Ganti folder upload gambar" → config.py (UPLOAD_FOLDER)
"Ganti ekstensi gambar yang boleh diupload" → config.py (ALLOWED_IMAGE_EXT)
"Ganti ukuran gambar di Excel" → config.py (EXPORT_IMAGE_PX)

---

## HAL YANG JANGAN DIUBAH (KECUALI KAMU SUDAH PAHAM BETUL)

### 1. ID BARANG DI TABEL ITEM

Kenapa: id_barang + project_id adalah kunci utama (primary key) tabel Item. Kalau diubah, semua query di 20+ tempat akan error.
Lokasi: models/item.py
Yang boleh: Ubah panjang maksimal (misal dari 100 jadi 200 karakter)
Yang JANGAN: Ubah jadi auto-increment atau hapus id_barang

### 2. HISTORY.PROJECT_ID BUKAN FOREIGNKEY

Kenapa: Ini sengaja dibuat begini supaya history tetap ada walau project-nya dihapus. Kalau dijadikan ForeignKey, history ikut terhapus.
Lokasi: models/history.py
Yang boleh: Tambah kolom baru di history
Yang JANGAN: Ubah project_id jadi ForeignKey

### 3. PATH GAMBAR DISIMPAN RELATIF (BUKAN ABSOLUT)

Kenapa: Kalau path absolut (misal C:\Users\Kowe\budgetapp\static\uploads\ac.jpg), pas dipindah ke komputer lain akan error. Path relatif (uploads/items/ac.jpg) bisa jalan di mana saja.
Lokasi: models/item.py (kolom gambar)
Yang boleh: Ubah nama folder (tapi harus konsisten di config.py juga)
Yang JANGAN: Ubah jadi path absolut

### 4. LOG_HISTORY() TIDAK COMMIT SENDIRI

Kenapa: Supaya kalau ada error di tengah proses, semua data bisa di-rollback (dibatalin) sekaligus. Kalau log_history() commit sendiri, history sudah tersimpan tapi data utama gagal = data jadi tidak konsisten.
Lokasi: services/history_service.py
Yang boleh: Tambah parameter baru di log_history()
Yang JANGAN: Tambah db.session.commit() di dalam log_history()

### 5. NAMA BLUEPRINT

Kenapa: Template HTML pakai url_for('pages.index'), url_for('project.api_get_projects'), dll. Kalau nama blueprint diubah, semua url_for() akan error.
Lokasi: routes/ (setiap file punya Blueprint dengan nama tertentu)
Yang boleh: Tambah blueprint baru
Yang JANGAN: Ubah nama blueprint yang sudah ada (pages, project, item, custom_column, laporan, export, history)

---

## CHECKLIST SEBELUM UBAH KODE

Sebelum mulai ubah kode, cek dulu:

1. SUDAH PAHAM FILE MANA YANG MAU DIUBAH?
   - Baca bagian "Kalau Mau Ubah Sesuatu" di atas
   - Kalau tidak yakin, tanya dulu atau baca dokumentasi lain (README.md, ARCHITECTURE.md)

2. SUDAH BACKUP KODE?
   - Copy file yang mau diubah ke file backup (misal: item.py.backup)
   - Atau commit dulu ke git sebelum ubah

3. SUDAH BACA KODE YANG MAU DIUBAH?
   - Baca minimal 5 menit untuk paham konteks kode
   - Cari tahu variabel/fungsi yang dipakai di bagian yang mau diubah

4. SUDAH SIAP TEST?
   - Pastikan aplikasi bisa jalan sebelum ubah
   - Siapkan cara test perubahan (misal: buka browser, klik tombol X, cek hasilnya)

---

## CHECKLIST SETELAH UBAH KODE

Setelah selesai ubah kode, cek ini:

1. APLIKASI MASIH BISA JALAN?
   - Jalankan: python app.py
   - Cek tidak ada error di terminal

2. FITUR YANG DIUBAH SUDAH DICOBA?
   - Buka browser, test fitur yang kamu ubah
   - Coba skenario normal (input data benar)
   - Coba skenario error (input data salah, kosong, dll)

3. FITUR LAIN TIDAK RUSAK?
   - Test minimal 3-5 fitur lain untuk pastikan tidak ada side effect
   - Contoh: kalau ubah harga, cek juga export Excel masih OK atau tidak

4. TIDAK ADA KODE DEBUG TERSISA?
   - Cari print() di kode Python (hapus kalau ada)
   - Cari console.log() di kode JavaScript (hapus kalau ada)

5. TIDAK ADA PASSWORD/RAHASIA DI KODE?
   - Cek tidak ada hardcoded password, API key, atau data sensitif

6. DOKUMENTASI DIUPDATE (KALAU PERLU)?
   - Kalau ubah endpoint, update API.md
   - Kalau ubah struktur tabel, update DATABASE.md
   - Kalau ubah cara kerja fitur, update README.md

---

## KALAU STUCK / BINGUNG

### Langkah 1: Baca Dokumentasi

- README.md → Penjelasan umum aplikasi, cara install, cara jalankan
- ARCHITECTURE.md → Penjelasan layer (models, routes, services, utils)
- DATABASE.md → Penjelasan struktur tabel database
- API.md → Daftar lengkap 22 endpoint (URL, request, response)
- DEVELOPMENT.md → Tips development dan kesalahan yang sering terjadi
- PROJECT-MAP.md → Dokumen ini (peta project untuk pemula)

### Langkah 2: Cari Error Message

Kalau ada error:
1. Copy pesan error lengkap
2. Cari di Google dengan keyword: "flask [pesan error]" atau "python [pesan error]"
3. Baca 2-3 hasil teratas, biasanya ada solusi

### Langkah 3: Debug Bertahap

Cara debug sederhana:
1. Tambahkan print() di beberapa baris untuk lihat nilai variabel
   Contoh: print("Nilai harga:", harga_pcs)
2. Jalankan aplikasi, lihat output di terminal
3. Cek di baris mana nilai variabel jadi aneh atau error muncul
4. Fokus perbaiki di baris itu

### Langkah 4: Bandingkan dengan Kode yang Jalan

Kalau ubah kode dan jadi error:
1. Lihat file backup atau commit git sebelumnya
2. Bandingkan baris per baris apa yang berubah
3. Coba kembalikan perubahan satu per satu sampai error hilang
4. Setelah tahu baris mana yang bikin error, fokus perbaiki di situ

### Langkah 5: Tanya

Kalau sudah coba 4 langkah di atas masih stuck:
- Tanya senior/mentor dengan membawa:
  - Pesan error lengkap
  - File yang diubah
  - Langkah yang sudah dicoba
  - Screenshot kalau perlu

---

## TOOLS YANG MEMBANTU

### 1. Text Editor / IDE

Rekomendasi: Visual Studio Code (gratis)
- Install extension: Python, Pylance (untuk autocomplete)
- Fitur berguna: Find (Ctrl+F), Find in Files (Ctrl+Shift+F), Go to Definition (F12)

### 2. Browser Developer Tools

Cara buka: Klik kanan di halaman web → Inspect / Inspect Element
- Tab Console: lihat error JavaScript
- Tab Network: lihat request/response API
- Tab Elements: lihat/edit HTML/CSS langsung

### 3. Database Viewer

Untuk MySQL: HeidiSQL (sudah termasuk di Laragon)
Untuk SQLite: DB Browser for SQLite (gratis)
- Berguna untuk lihat isi tabel, edit data manual, cek struktur tabel

### 4. Git (Version Control)

Install: Git for Windows
- Berguna untuk backup kode dan track perubahan
- Command dasar:
  - git status (lihat file yang berubah)
  - git add . (tambah semua perubahan)
  - git commit -m "pesan" (simpan perubahan)
  - git log (lihat history commit)

---

## ISTILAH TEKNIS DIJELASKAN SEDERHANA

BACKEND: Kode yang jalan di server (Python, Flask) — user tidak lihat, tapi proses data di sini
FRONTEND: Kode yang jalan di browser (HTML, CSS, JavaScript) — user lihat dan interaksi di sini
DATABASE: Tempat simpan data permanen (MySQL atau SQLite) — kayak Excel tapi lebih canggih
API: Jembatan antara frontend dan backend — kayak menu restoran, frontend pesan lewat API, backend yang masak
ENDPOINT: Alamat URL untuk akses fitur tertentu — misal /api/projects untuk ambil daftar project
ROUTE: Sama seperti endpoint — jalan masuk untuk akses fitur
MODEL: Desain tabel database dalam bentuk kode Python
QUERY: Perintah untuk ambil/ubah data dari database
COMMIT: Simpan perubahan ke database — kalau tidak commit, perubahan hilang
ROLLBACK: Batalkan perubahan (kebalikan commit)
PRIMARY KEY: Kunci utama tabel — nilai harus unik, tidak boleh kosong, tidak boleh duplikat
FOREIGN KEY: Kunci asing — menghubungkan 2 tabel (misal Item.project_id hubungkan ke Project.id)
JSON: Format data yang mudah dibaca manusia dan komputer — pakai kurung kurawal dan koma
REQUEST: Permintaan dari browser ke server — "tolong kasih data project"
RESPONSE: Jawaban dari server ke browser — "ini data project-nya: [...]"
STATUS CODE: Kode angka status response — 200 (OK), 404 (tidak ditemukan), 500 (error server)

---

SELAMAT CODING!

Ingat: semua orang pernah jadi pemula. Kalau ada yang tidak paham, wajar. Yang penting terus belajar dan jangan takut bertanya.
