document.addEventListener("DOMContentLoaded", () => {
  onFilterModeChange();
  loadHistory();
});

let debounceTimer = null;
function debouncedHistory() {
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(loadHistory, 300);
}

const actionLabel = {
  created: "Ditambahkan",
  updated: "Diubah",
  renamed: "Diganti Nama",
  deleted: "Dihapus",
};

const actionIcon = {
  created: "bi-plus-circle",
  updated: "bi-pencil",
  renamed: "bi-arrow-repeat",
  deleted: "bi-trash",
};

function onFilterModeChange() {
  const mode = document.getElementById("filterMode").value;
  document.getElementById("filterValueDate").classList.toggle("d-none", mode !== "date");
  document.getElementById("filterValueMonth").classList.toggle("d-none", mode !== "month");
  document.getElementById("filterValueYear").classList.toggle("d-none", mode !== "year");
  loadHistory();
}

function currentFilterValue() {
  const mode = document.getElementById("filterMode").value;
  if (mode === "date") return document.getElementById("filterValueDate").value;
  if (mode === "month") return document.getElementById("filterValueMonth").value;
  if (mode === "year") return document.getElementById("filterValueYear").value;
  return "";
}

async function loadHistory() {
  const entity = document.getElementById("filterEntity").value;
  const action = document.getElementById("filterAction").value;
  const q = document.getElementById("filterKeyword").value;
  const mode = document.getElementById("filterMode").value;
  const value = currentFilterValue();

  const params = new URLSearchParams();
  if (entity) params.set("entity", entity);
  if (action) params.set("action", action);
  if (q) params.set("q", q);
  if (mode && value) {
    params.set("filter_mode", mode);
    params.set("filter_value", value);
  }

  const list = document.getElementById("historyList");
  const empty = document.getElementById("historyEmpty");

  try {
    const data = await apiFetch(`/api/history?${params.toString()}`);
    list.innerHTML = "";
    if (data.length === 0) {
      empty.classList.remove("d-none");
      return;
    }
    empty.classList.add("d-none");

    data.forEach((h) => {
      const canRestore = h.entity === "item" && h.action !== "created" && h.before;
      const item = document.createElement("div");
      item.className = `list-group-item history-item action-${h.action}`;
      item.innerHTML = `
        <div class="d-flex justify-content-between align-items-start flex-wrap gap-2">
          <div>
            <span class="badge bg-secondary badge-action"><i class="bi ${actionIcon[h.action] || 'bi-clock'}"></i> ${actionLabel[h.action] || h.action}</span>
            <span class="badge bg-light text-dark border">${h.entity === 'project' ? 'Tabel' : 'Item'}</span>
            <span class="ms-2">${escapeHtml(h.detail)}</span>
          </div>
          <div class="text-muted small text-nowrap">${h.timestamp_display}</div>
        </div>
        ${canRestore ? `<div class="mt-2"><button class="btn btn-sm btn-outline-primary" onclick="restoreItem(${h.id})"><i class="bi bi-arrow-counterclockwise"></i> Pulihkan versi ini</button></div>` : ""}
      `;
      list.appendChild(item);
    });
  } catch (e) {
    showToast(e.message, "error");
  }
}

async function restoreItem(historyId) {
  if (!confirm("Pulihkan item ke kondisi ini?")) return;
  try {
    await apiFetch(`/api/history/${historyId}/restore-item`, { method: "POST" });
    showToast("Item berhasil dipulihkan");
    loadHistory();
  } catch (e) {
    showToast(e.message, "error");
  }
}
