// ---------------------------------------------------------------------------
// Helper umum
// ---------------------------------------------------------------------------
function showToast(message, type = "success") {
  const holder = document.getElementById("toastHolder");
  if (!holder) return;
  const id = "t" + Date.now();
  const bg = type === "error" ? "text-bg-danger" : (type === "warn" ? "text-bg-warning" : "text-bg-success");
  holder.insertAdjacentHTML("beforeend", `
    <div id="${id}" class="toast ${bg}" role="alert">
      <div class="d-flex">
        <div class="toast-body">${message}</div>
        <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
      </div>
    </div>
  `);
  const toastEl = document.getElementById(id);
  const toast = new bootstrap.Toast(toastEl, { delay: 2500 });
  toast.show();
  toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
}

function formatRupiah(num) {
  num = Number(num) || 0;
  return "Rp " + num.toLocaleString("id-ID", { maximumFractionDigits: 0 });
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

async function apiFetch(url, options = {}) {
  options.headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  const res = await fetch(url, options);
  if (!res.ok) {
    let msg = "Terjadi kesalahan";
    try {
      const err = await res.json();
      msg = err.error || msg;
    } catch (e) {}
    throw new Error(msg);
  }
  if (res.status === 204) return null;
  return res.json();
}

// ---------------------------------------------------------------------------
// Project CRUD (dipakai di index.html & project.html)
// ---------------------------------------------------------------------------
async function createProject() {
  const name = document.getElementById("newProjectName").value.trim();
  const description = document.getElementById("newProjectDesc").value.trim();
  const tableTypeEl = document.querySelector('input[name="newProjectTableType"]:checked');
  const table_type = tableTypeEl ? tableTypeEl.value : "sparepart";
  if (!name) {
    showToast("Nama tabel wajib diisi", "error");
    return;
  }
  try {
    await apiFetch("/api/projects", {
      method: "POST",
      body: JSON.stringify({ name, description, table_type }),
    });
    showToast("Tabel berhasil ditambahkan");
    setTimeout(() => location.reload(), 500);
  } catch (e) {
    showToast(e.message, "error");
  }
}

function openRenameModal(id, name, description) {
  document.getElementById("renameProjectId").value = id;
  document.getElementById("renameProjectName").value = name;
  document.getElementById("renameProjectDesc").value = description;
  const modalEl = document.getElementById("modalRenameProject");
  const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
  modal.show();
}

async function submitRenameProject() {
  const id = document.getElementById("renameProjectId").value;
  const name = document.getElementById("renameProjectName").value.trim();
  const description = document.getElementById("renameProjectDesc").value.trim();
  if (!name) {
    showToast("Nama tabel wajib diisi", "error");
    return;
  }
  try {
    await apiFetch(`/api/projects/${id}`, {
      method: "PUT",
      body: JSON.stringify({ name, description }),
    });
    showToast("Tabel berhasil diperbarui");
    setTimeout(() => location.reload(), 400);
  } catch (e) {
    showToast(e.message, "error");
  }
}

async function deleteProject(id, name) {
  if (!confirm(`Hapus tabel "${name}" beserta seluruh isinya? Aksi ini tidak bisa dibatalkan.`)) return;
  try {
    await apiFetch(`/api/projects/${id}`, { method: "DELETE" });
    showToast("Tabel dihapus");
    setTimeout(() => location.reload(), 300);
  } catch (e) {
    showToast(e.message, "error");
  }
}

// ---------------------------------------------------------------------------
// Export ke PDF (modal bersama, dipakai di navbar semua halaman & di halaman tabel)
// Stage 11: sebelumnya export ke Excel (.xlsx), endpoint & alur JS di bawah TIDAK berubah,
// hanya file yang dihasilkan server sekarang berformat .pdf.
// ---------------------------------------------------------------------------
async function openExportModal(preselectProjectId = null) {
  const listEl = document.getElementById("exportProjectList");
  listEl.innerHTML = '<div class="text-muted small p-2">Memuat daftar tabel...</div>';

  const modalEl = document.getElementById("modalExport");
  const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
  modal.show();

  try {
    const projects = await apiFetch("/api/projects");
    if (projects.length === 0) {
      listEl.innerHTML = '<div class="text-muted small p-2">Belum ada tabel untuk diexport.</div>';
      return;
    }
    listEl.innerHTML = projects.map((p) => `
      <div class="form-check">
        <input class="form-check-input export-checkbox" type="checkbox" value="${p.id}" id="exportChk${p.id}"
          ${preselectProjectId && Number(preselectProjectId) === p.id ? "checked" : ""}>
        <label class="form-check-label" for="exportChk${p.id}">
          ${escapeHtml(p.name)} <span class="text-muted small">(${p.item_count} item)</span>
        </label>
      </div>
    `).join("");
  } catch (e) {
    listEl.innerHTML = `<div class="text-danger small p-2">${e.message}</div>`;
  }
}

function submitExport() {
  const checked = Array.from(document.querySelectorAll(".export-checkbox:checked")).map((c) => c.value);
  if (checked.length === 0) {
    showToast("Pilih minimal 1 tabel untuk diexport", "error");
    return;
  }
  const url = `/api/export?project_ids=${checked.join(",")}`;
  window.location.href = url;

  const modalEl = document.getElementById("modalExport");
  bootstrap.Modal.getOrCreateInstance(modalEl).hide();
  showToast("Export dimulai, file akan otomatis terunduh");
}

// ---------------------------------------------------------------------------
// Theme toggle (dark/light mode)
// ---------------------------------------------------------------------------
function initTheme() {
  const savedTheme = localStorage.getItem("theme");
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  const theme = savedTheme || (prefersDark ? "dark" : "light");
  
  document.documentElement.setAttribute("data-theme", theme);
  updateThemeIcon(theme);
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme") || "light";
  const newTheme = current === "dark" ? "light" : "dark";
  
  document.documentElement.setAttribute("data-theme", newTheme);
  localStorage.setItem("theme", newTheme);
  updateThemeIcon(newTheme);
}

function updateThemeIcon(theme) {
  const btn = document.getElementById("themeToggle");
  if (!btn) return;
  
  const icon = btn.querySelector("i");
  if (theme === "dark") {
    icon.className = "bi bi-sun-fill";
  } else {
    icon.className = "bi bi-moon-stars";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  initTheme();
});
