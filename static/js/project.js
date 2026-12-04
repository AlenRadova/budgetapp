let items = [];
let columns = [];   // kolom custom untuk tabel ini: [{id, name, position}, ...]
let itemModal = null;
let pendingUploadIdBarang = null;   // ID Barang tujuan upload gambar yang sedang berjalan
let editingIdBarang = null;         // ID Barang asli yang sedang diedit (null = mode tambah baru)

document.addEventListener("DOMContentLoaded", async () => {
  itemModal = new bootstrap.Modal(document.getElementById("modalItemForm"));
  applyTableTypeUI();

  // Event delegation: aman dipakai walau ID Barang / nama kolom berisi karakter aneh (kutip, dsb),
  // karena tidak dimasukkan mentah-mentah ke dalam atribut onclick.
  document.getElementById("itemsTbody").addEventListener("click", (e) => {
    const editBtn = e.target.closest(".btn-edit-item");
    const delBtn = e.target.closest(".btn-delete-item");
    const uploadBtn = e.target.closest(".btn-upload-image");
    const changeImg = e.target.closest(".btn-change-image");
    const removeImgBtn = e.target.closest(".btn-remove-image");

    if (editBtn) openItemModal(editBtn.dataset.idBarang);
    if (delBtn) deleteRow(delBtn.dataset.idBarang);
    if (uploadBtn) triggerImageUpload(uploadBtn.dataset.idBarang);
    if (changeImg) triggerImageUpload(changeImg.dataset.idBarang);
    if (removeImgBtn) removeItemImage(removeImgBtn.dataset.idBarang);
  });

  document.getElementById("itemsHeaderRow").addEventListener("click", (e) => {
    const delColBtn = e.target.closest(".btn-delete-column");
    const renameColBtn = e.target.closest(".btn-rename-column");
    if (delColBtn) deleteColumn(parseInt(delColBtn.dataset.columnId, 10), delColBtn.dataset.columnName);
    if (renameColBtn) promptRenameColumn(parseInt(renameColBtn.dataset.columnId, 10), renameColBtn.dataset.columnName);
  });

  document.getElementById("imageUploadInput").addEventListener("change", onImageFileSelected);

  await Promise.all([loadColumns(), loadItems()]);
});

async function loadItems() {
  items = await apiFetch(`/api/projects/${PROJECT_ID}/items`);
  renderTable();
}

async function loadColumns() {
  columns = await apiFetch(`/api/projects/${PROJECT_ID}/columns`);
  renderColumnHeaders();
}

// ---------------------------------------------------------------------------
// Stage 12: sesuaikan label & kolom/field yang ditampilkan berdasarkan
// PROJECT_TABLE_TYPE ("mesin" atau "sparepart"). Dipanggil sekali saat load,
// karena table_type tidak pernah berubah untuk 1 project (fixed saat dibuat).
// Field database (sparepart, id_barang, deskripsi, ppn_percent, dst) TIDAK
// berubah sama sekali -- ini murni penyesuaian tampilan/label.
// ---------------------------------------------------------------------------
function applyTableTypeUI() {
  const isMesin = PROJECT_TABLE_TYPE === "mesin";
  const table = document.getElementById("itemsTable");

  if (isMesin) {
    table.classList.add("table-type-mesin");

    document.querySelector('th[data-field="nama"]').textContent = "Mesin";
    document.querySelector('th[data-field="harga_pcs"]').textContent = "Harga (Rp)";
    document.querySelector('th[data-field="total"]').textContent = "Total Harga (Rp)";
    document.getElementById("footerTotalLabel").textContent = "TOTAL KESELURUHAN";

    document.getElementById("labelNama").textContent = "Mesin";
    document.getElementById("labelHargaPcs").textContent = "Harga (Rp)";
    document.getElementById("labelPreviewTotal").textContent = "Total Harga";

    document.getElementById("fieldGroupIdBarang").classList.add("d-none");

    // "Nama" jadi selebar 12 kolom karena "ID Barang" (col-5) di sebelahnya disembunyikan
    const namaGroup = document.getElementById("fieldGroupNama");
    namaGroup.classList.remove("col-7");
    namaGroup.classList.add("col-12");
  }
}

// Kolom Gambar untuk project Sparepart: hanya ditampilkan kalau MINIMAL SATU
// item punya gambar. Untuk Mesin, kolom Gambar permanen disembunyikan lewat
// class "table-type-mesin" (lihat applyTableTypeUI()), jadi fungsi ini tidak
// perlu dipanggil untuk Mesin.
function updateGambarColumnVisibility() {
  if (PROJECT_TABLE_TYPE === "mesin") return;
  const table = document.getElementById("itemsTable");
  const anyHasImage = items.some((it) => !!it.gambar_url);
  table.classList.toggle("hide-gambar-col", !anyHasImage);
}

// Colspan label "TOTAL KESELURUHAN" di footer harus mengikuti jumlah kolom
// dasar yang SEDANG TAMPIL (tergantung table_type & kondisi kolom Gambar)
// ditambah jumlah kolom custom.
function computeFooterColspan() {
  if (PROJECT_TABLE_TYPE === "mesin") {
    return 8 + columns.length;   // no, nama(mesin), deskripsi, qty, satuan, harga_pcs, ppn, harga_final
  }
  const table = document.getElementById("itemsTable");
  const gambarHidden = table.classList.contains("hide-gambar-col");
  const base = gambarHidden ? 10 : 11;   // 11 kolom dasar sparepart, -1 kalau Gambar disembunyikan
  return base + columns.length;
}
function renderColumnHeaders() {
  const headerRow = document.getElementById("itemsHeaderRow");
  const thAksi = document.getElementById("thAksi");

  // buang th kolom custom lama (kalau ada) sebelum render ulang
  headerRow.querySelectorAll("[data-custom-column]").forEach((el) => el.remove());

  columns.forEach((col) => {
    const th = document.createElement("th");
    th.dataset.customColumn = col.id;
    th.style.minWidth = "120px";
    th.innerHTML = `
      <div class="d-flex align-items-center justify-content-center gap-1">
        <span>${escapeHtml(col.name)}</span>
        <button class="btn btn-sm btn-link text-primary p-0 btn-rename-column" data-column-id="${col.id}" data-column-name="${escapeHtml(col.name)}" title="Ganti nama kolom ini">
          <i class="bi bi-pencil-square"></i>
        </button>
        <button class="btn btn-sm btn-link text-danger p-0 btn-delete-column" data-column-id="${col.id}" data-column-name="${escapeHtml(col.name)}" title="Hapus kolom ini">
          <i class="bi bi-x-circle"></i>
        </button>
      </div>
    `;
    headerRow.insertBefore(th, thAksi);
  });
}

async function promptAddColumn() {
  const name = prompt("Nama kolom baru (mis. Lokasi Gudang, Supplier, dll):");
  if (name === null) return;
  const trimmed = name.trim();
  if (!trimmed) {
    showToast("Nama kolom tidak boleh kosong", "error");
    return;
  }
  try {
    const col = await apiFetch(`/api/projects/${PROJECT_ID}/columns`, {
      method: "POST",
      body: JSON.stringify({ name: trimmed }),
    });
    columns.push(col);
    renderColumnHeaders();
    renderTable();
    showToast(`Kolom "${trimmed}" ditambahkan`);
  } catch (e) {
    showToast(e.message, "error");
  }
}

async function promptRenameColumn(columnId, currentName) {
  const name = prompt("Nama baru untuk kolom ini:", currentName);
  if (name === null) return;
  const trimmed = name.trim();
  if (!trimmed) {
    showToast("Nama kolom tidak boleh kosong", "error");
    return;
  }
  try {
    const updated = await apiFetch(`/api/columns/${columnId}`, {
      method: "PUT",
      body: JSON.stringify({ name: trimmed }),
    });
    const i = columns.findIndex((c) => c.id === columnId);
    if (i !== -1) columns[i] = updated;
    renderColumnHeaders();
    renderTable();
    showToast("Nama kolom diperbarui");
  } catch (e) {
    showToast(e.message, "error");
  }
}

async function deleteColumn(columnId, columnName) {
  if (!confirm(`Hapus kolom "${columnName}"? Semua nilai yang pernah diisi di kolom ini akan ikut hilang.`)) return;
  try {
    await apiFetch(`/api/columns/${columnId}`, { method: "DELETE" });
    columns = columns.filter((c) => c.id !== columnId);
    renderColumnHeaders();
    renderTable();
    showToast("Kolom dihapus");
  } catch (e) {
    showToast(e.message, "error");
  }
}

// ---------------------------------------------------------------------------
// Render tabel item
// ---------------------------------------------------------------------------
function renderTable() {
  const tbody = document.getElementById("itemsTbody");
  const emptyState = document.getElementById("itemsEmpty");
  tbody.innerHTML = "";

  if (items.length === 0) {
    emptyState.classList.remove("d-none");
  } else {
    emptyState.classList.add("d-none");
  }

  updateGambarColumnVisibility();

  items.forEach((item, idx) => {
    const tr = document.createElement("tr");
    tr.dataset.idBarang = item.id_barang;
    const idAttr = escapeHtml(item.id_barang);
    const imageCellHtml = item.gambar_url
      ? `<img src="${item.gambar_url}" class="img-thumb btn-change-image" data-id-barang="${idAttr}" title="Klik untuk ganti gambar">
         <button class="img-remove-btn btn-remove-image" data-id-barang="${idAttr}" title="Hapus gambar"><i class="bi bi-x"></i></button>`
      : `<button class="img-upload-btn btn-upload-image" data-id-barang="${idAttr}" title="Upload gambar"><i class="bi bi-camera"></i></button>`;

    const customCellsHtml = columns
      .map((col) => `<td class="text-center">${escapeHtml(item.extra_data && item.extra_data[col.id] || "") || '<span class="text-muted">-</span>'}</td>`)
      .join("");

    tr.innerHTML = `
      <td class="row-no" data-field="no">${idx + 1}</td>
      <td class="img-cell" data-field="gambar"><div class="img-wrapper">${imageCellHtml}</div></td>
      <td class="text-center cell-muted" data-field="tanggal">${item.tanggal_input}</td>
      <td class="text-center fw-semibold" data-field="id_barang">${escapeHtml(item.id_barang)}</td>
      <td class="fw-semibold" data-field="nama">${escapeHtml(item.sparepart) || '<span class="text-muted">(tanpa nama)</span>'}</td>
      <td class="cell-desc" data-field="deskripsi">${escapeHtml(item.deskripsi) || '<span class="text-muted">-</span>'}</td>
      <td class="text-center" data-field="qty">${item.qty}</td>
      <td class="text-center" data-field="satuan">${escapeHtml(item.satuan)}</td>
      <td class="text-end" data-field="harga_pcs">${formatRupiah(item.harga_pcs)}</td>
      <td class="text-center" data-field="ppn">${item.ppn_percent}%</td>
      <td class="text-end fw-semibold" data-field="harga_final">${formatRupiah(item.harga_final_pcs)}</td>
      <td class="text-end fw-semibold" data-field="total">${formatRupiah(item.harga_jual_total)}</td>
      ${customCellsHtml}
      <td class="text-center text-nowrap">
        <button class="btn btn-sm btn-outline-primary btn-edit-item" data-id-barang="${idAttr}" title="Edit item">
          <i class="bi bi-pencil"></i>
        </button>
        <button class="btn btn-sm btn-outline-danger btn-delete-item" data-id-barang="${idAttr}" title="Hapus item">
          <i class="bi bi-trash"></i>
        </button>
      </td>
    `;
    tbody.appendChild(tr);
  });

  document.getElementById("footerTotalLabel").colSpan = computeFooterColspan();
  updateGrandTotal();
}

function updateGrandTotal() {
  const total = items.reduce((sum, it) => sum + it.harga_jual_total, 0);
  document.getElementById("grandTotalCell").textContent = formatRupiah(total);
}

// ---------------------------------------------------------------------------
// Upload / ganti / hapus gambar item
// ---------------------------------------------------------------------------
function triggerImageUpload(idBarang) {
  pendingUploadIdBarang = idBarang;
  const input = document.getElementById("imageUploadInput");
  input.value = "";   // reset supaya pilih file yang sama pun tetap trigger change
  input.click();
}

async function onImageFileSelected(e) {
  const file = e.target.files[0];
  if (!file || !pendingUploadIdBarang) return;

  const idBarang = pendingUploadIdBarang;
  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch(`/api/projects/${PROJECT_ID}/items/${encodeURIComponent(idBarang)}/gambar`, {
      method: "POST",
      body: formData,
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.error || "Gagal upload gambar");
    }
    const updated = await res.json();
    const i = items.findIndex((it) => it.id_barang === idBarang);
    if (i !== -1) items[i] = updated;
    renderTable();
    showToast("Gambar berhasil diupload");
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    pendingUploadIdBarang = null;
  }
}

async function removeItemImage(idBarang) {
  if (!confirm("Hapus gambar item ini?")) return;
  try {
    const updated = await apiFetch(`/api/projects/${PROJECT_ID}/items/${encodeURIComponent(idBarang)}/gambar`, {
      method: "DELETE",
    });
    const i = items.findIndex((it) => it.id_barang === idBarang);
    if (i !== -1) items[i] = updated;
    renderTable();
    showToast("Gambar dihapus");
  } catch (e) {
    showToast(e.message, "error");
  }
}

// ---------------------------------------------------------------------------
// Modal Tambah / Edit Item
// ---------------------------------------------------------------------------
function renderCustomColumnFields(existingExtraData = {}) {
  const container = document.getElementById("customColumnFields");
  if (columns.length === 0) {
    container.innerHTML = "";
    return;
  }
  container.innerHTML = `<hr class="my-3">` + columns
    .map((col) => `
      <div class="mb-2">
        <label class="form-label">${escapeHtml(col.name)}</label>
        <input type="text" class="form-control custom-column-input" data-column-id="${col.id}" value="${escapeHtml(existingExtraData[col.id] || "")}">
      </div>
    `)
    .join("");
}

function openItemModal(idBarang = null) {
  const form = {
    sparepart: document.getElementById("itemSparepart"),
    id_barang: document.getElementById("itemIdBarang"),
    deskripsi: document.getElementById("itemDeskripsi"),
    qty: document.getElementById("itemQty"),
    satuan: document.getElementById("itemSatuan"),
    harga_pcs: document.getElementById("itemHargaPcs"),
    ppn_percent: document.getElementById("itemPpn"),
  };

  if (idBarang) {
    const item = items.find((i) => i.id_barang === idBarang);
    if (!item) return;
    editingIdBarang = item.id_barang;
    document.getElementById("modalItemFormTitle").textContent = "Edit Baris";
    form.id_barang.value = item.id_barang;
    form.sparepart.value = item.sparepart;
    form.deskripsi.value = item.deskripsi;
    form.qty.value = item.qty;
    form.satuan.value = (item.satuan || "UNIT").toUpperCase();
    form.harga_pcs.value = item.harga_pcs;
    form.ppn_percent.value = item.ppn_percent;
    renderCustomColumnFields(item.extra_data || {});
  } else {
    editingIdBarang = null;
    document.getElementById("modalItemFormTitle").textContent = "Tambah Baris";
    form.id_barang.value = "";
    form.sparepart.value = "";
    form.deskripsi.value = "";
    form.qty.value = 1;
    form.satuan.value = "UNIT";
    form.harga_pcs.value = 0;
    form.ppn_percent.value = 0;
    renderCustomColumnFields({});
  }

  previewItemModal();
  itemModal.show();
}

function previewItemModal() {
  const harga_pcs = parseFloat(document.getElementById("itemHargaPcs").value) || 0;
  const ppn_percent = parseFloat(document.getElementById("itemPpn").value) || 0;
  const qty = parseFloat(document.getElementById("itemQty").value) || 0;

  const hargaFinalPcs = harga_pcs + harga_pcs * (ppn_percent / 100);
  const total = hargaFinalPcs * qty;

  document.getElementById("previewFinalPcs").textContent = formatRupiah(hargaFinalPcs);
  document.getElementById("previewTotal").textContent = formatRupiah(total);
}

function collectCustomColumnValues() {
  const extra = {};
  document.querySelectorAll(".custom-column-input").forEach((input) => {
    extra[input.dataset.columnId] = input.value.trim();
  });
  return extra;
}

async function submitItemModal() {
  const isMesin = PROJECT_TABLE_TYPE === "mesin";
  let idBarang = document.getElementById("itemIdBarang").value.trim();
  const sparepart = document.getElementById("itemSparepart").value.trim();

  if (!idBarang) {
    if (isMesin && !editingIdBarang) {
      // Mesin: field ID Barang sengaja disembunyikan dari user (bukan konsep
      // yang relevan untuk Mesin) -- tapi kolom project_id+id_barang di
      // database tetap primary key wajib diisi (lihat models/item.py, TIDAK
      // diubah pada Stage 12 ini). Jadi digenerate otomatis di sini, murni
      // sebagai kunci internal yang tidak pernah ditampilkan ke user.
      idBarang = "MSN-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 6);
    } else {
      showToast("ID Barang wajib diisi", "error");
      return;
    }
  }
  if (!sparepart) {
    showToast(isMesin ? "Nama Mesin wajib diisi" : "Nama Sparepart wajib diisi", "error");
    return;
  }

  const payload = {
    id_barang: idBarang,
    sparepart,
    deskripsi: document.getElementById("itemDeskripsi").value.trim(),
    qty: document.getElementById("itemQty").value,
    satuan: document.getElementById("itemSatuan").value,
    harga_pcs: document.getElementById("itemHargaPcs").value,
    ppn_percent: document.getElementById("itemPpn").value,
    extra_data: collectCustomColumnValues(),
  };

  try {
    let saved;
    if (editingIdBarang) {
      saved = await apiFetch(`/api/projects/${PROJECT_ID}/items/${encodeURIComponent(editingIdBarang)}`, {
        method: "PUT",
        body: JSON.stringify(payload),
      });
      const i = items.findIndex((it) => it.id_barang === editingIdBarang);
      if (i !== -1) items[i] = saved;
      showToast("Baris berhasil diperbarui");
    } else {
      saved = await apiFetch(`/api/projects/${PROJECT_ID}/items`, {
        method: "POST",
        body: JSON.stringify(payload),
      });
      items.push(saved);
      showToast("Baris berhasil ditambahkan");
    }
    renderTable();       // update tabel & grand total seketika, tanpa reload halaman
    itemModal.hide();
  } catch (e) {
    showToast(e.message, "error");
  }
}

async function deleteRow(idBarang) {
  if (!confirm(`Hapus baris dengan ID Barang "${idBarang}"?`)) return;
  try {
    await apiFetch(`/api/projects/${PROJECT_ID}/items/${encodeURIComponent(idBarang)}`, { method: "DELETE" });
    items = items.filter((i) => i.id_barang !== idBarang);
    renderTable();
    showToast("Baris dihapus");
  } catch (e) {
    showToast(e.message, "error");
  }
}
