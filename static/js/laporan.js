document.addEventListener("DOMContentLoaded", () => {
  onFilterModeChange();
  // default: hari ini
  const today = new Date().toISOString().slice(0, 10);
  document.getElementById("filterValueDate").value = today;
});

function onFilterModeChange() {
  const mode = document.getElementById("filterMode").value;
  document.getElementById("filterValueDate").classList.toggle("d-none", mode !== "date");
  document.getElementById("filterValueMonth").classList.toggle("d-none", mode !== "month");
  document.getElementById("filterValueYear").classList.toggle("d-none", mode !== "year");
}

function currentFilterValue(mode) {
  if (mode === "date") return document.getElementById("filterValueDate").value;
  if (mode === "month") return document.getElementById("filterValueMonth").value;
  if (mode === "year") return document.getElementById("filterValueYear").value;
  return "";
}

const modeLabel = {
  date: "tanggal",
  month: "bulan",
  year: "tahun",
};

async function applyFilter() {
  const mode = document.getElementById("filterMode").value;
  const value = currentFilterValue(mode);

  if (!value) {
    showToast("Pilih nilai filter dulu", "error");
    return;
  }

  const summary = document.getElementById("laporanSummary");
  const empty = document.getElementById("laporanEmpty");
  const tbody = document.getElementById("laporanTbody");

  try {
    const params = new URLSearchParams({ mode, value });
    const data = await apiFetch(`/api/items/filter?${params.toString()}`);

    if (data.count === 0) {
      summary.classList.add("d-none");
      empty.classList.remove("d-none");
      empty.querySelector("p").textContent = `Tidak ada data yang diinput pada ${modeLabel[mode]} tersebut.`;
      return;
    }

    empty.classList.add("d-none");
    summary.classList.remove("d-none");

    document.getElementById("laporanSubtitle").textContent =
      `Menampilkan ${data.count} item yang diinput berdasarkan ${modeLabel[mode]}: ${value}`;
    document.getElementById("laporanGrandTotal").textContent = formatRupiah(data.grand_total);

    tbody.innerHTML = "";
    data.items.forEach((item, idx) => {
      const tr = document.createElement("tr");
      tr.innerHTML = `
        <td class="text-center">${item.gambar_url ? `<img src="${item.gambar_url}" class="img-thumb-readonly">` : '<span class="text-muted">-</span>'}</td>
        <td class="row-no">${idx + 1}</td>
        <td class="text-center cell-muted">${item.tanggal_input}</td>
        <td>
          <a href="/project/${item.project_id}" class="text-decoration-none">${escapeHtml(item.project_name)}</a>
        </td>
        <td class="text-center">${escapeHtml(item.id_barang) || '<span class="text-muted">-</span>'}</td>
        <td class="fw-semibold">${escapeHtml(item.sparepart) || '<span class="text-muted">(tanpa nama)</span>'}</td>
        <td class="cell-desc">${escapeHtml(item.deskripsi) || '<span class="text-muted">-</span>'}</td>
        <td class="text-center">${item.qty}</td>
        <td class="text-center">${escapeHtml(item.satuan)}</td>
        <td class="text-end">${formatRupiah(item.harga_pcs)}</td>
        <td class="text-center">${item.ppn_percent}%</td>
        <td class="text-end fw-semibold">${formatRupiah(item.harga_final_pcs)}</td>
        <td class="text-end fw-semibold">${formatRupiah(item.harga_jual_total)}</td>
      `;
      tbody.appendChild(tr);
    });
  } catch (e) {
    showToast(e.message, "error");
  }
}
