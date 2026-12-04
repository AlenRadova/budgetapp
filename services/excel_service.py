"""Pembuatan file Excel (.xlsx) untuk export 1 atau beberapa tabel/project.

Seluruh logic di sini dipindah APA ADANYA dari app.py (konstanta style, fungsi
_safe_sheet_title, _write_project_sheet) -- tidak ada redesign atau perubahan
format. Satu-satunya penyesuaian pola (bukan perubahan behavior): app.static_folder
diganti flask.current_app.static_folder, dengan alasan yang sama seperti di
services/image_service.py (lihat komentar di _write_project_sheet)."""
import io
import os
import re
from datetime import datetime

from flask import current_app
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.drawing.image import Image as XLImage

from models import CustomColumn
from config import EXPORT_IMAGE_PX, EXPORT_ROW_HEIGHT

BASE_EXPORT_COLUMNS = [
    ("No", 5),
    ("Gambar", 20),
    ("ID Barang", 13),
    ("Nama Barang / Sparepart", 30),
    ("Deskripsi", 30),
    ("Qty", 8),
    ("Satuan", 9),
    ("Harga Satuan (Rp)", 18),
    ("Total (Rp)", 18),
]

# Header pakai teks HITAM tebal di atas fill terang (bukan teks putih di atas fill gelap),
# supaya dijamin selalu kelihatan di Excel apapun, tidak bergantung pada rendering
# warna dengan channel alpha yang kadang bermasalah di beberapa versi Excel/OS.
HEADER_FILL = PatternFill(start_color="FFD9DDFB", end_color="FFD9DDFB", fill_type="solid")
HEADER_FONT = Font(color="FF000000", bold=True)
TOTAL_FILL = PatternFill(start_color="FFEEF2FF", end_color="FFEEF2FF", fill_type="solid")
TOTAL_FONT = Font(bold=True, size=12, color="FF000000")
DATA_FONT = Font(color="FF000000")
ALL_BORDER = Border(
    left=Side(style="thin", color="FF000000"), right=Side(style="thin", color="FF000000"),
    top=Side(style="thin", color="FF000000"), bottom=Side(style="thin", color="FF000000"),
)


def _safe_sheet_title(name, used_titles):
    """Excel membatasi nama sheet maksimal 31 karakter & tidak boleh ada karakter
    tertentu ( ] [ / \\ * ? : ). Fungsi ini merapikan nama tabel supaya aman dipakai
    sebagai nama sheet, dan menghindari duplikat kalau ada 2 tabel bernama mirip."""
    cleaned = re.sub(r"[\[\]\\/*?:]", "-", name).strip() or "Tabel"
    cleaned = cleaned[:31]
    title = cleaned
    n = 2
    while title in used_titles:
        suffix = f" ({n})"
        title = cleaned[: 31 - len(suffix)] + suffix
        n += 1
    used_titles.add(title)
    return title


def _write_project_sheet(wb, project, sheet_title):
    """Tulis 1 sheet berupa TABEL DATA POLOS (bukan surat penawaran) meniru struktur
    & urutan kolom di tabel web, dengan format 'All Borders', kolom Gambar diperbesar,
    dan baris TOTAL di paling bawah berisi total harga yang sudah dihitung (termasuk PPN)."""
    custom_cols = CustomColumn.query.filter_by(project_id=project.id).order_by(CustomColumn.position).all()
    export_columns = BASE_EXPORT_COLUMNS + [(c.name, 18) for c in custom_cols]
    n_cols = len(export_columns)

    ws = wb.create_sheet(title=sheet_title)

    # --- Header tabel item, langsung di baris 1 ---
    header_row_idx = 1
    for col_idx, (label, _width) in enumerate(export_columns, start=1):
        cell = ws.cell(row=header_row_idx, column=col_idx, value=label)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = ALL_BORDER
    ws.row_dimensions[header_row_idx].height = 24

    # --- Daftar item, tersusun vertikal ke bawah, harga di kolom sampingnya ---
    row_idx = header_row_idx + 1
    for i, item in enumerate(project.items, start=1):
        extra = item.extra_data_dict
        values = [
            i,
            "",   # kolom Gambar diisi lewat embed image di bawah, bukan teks
            item.id_barang or "",
            item.sparepart or "",
            item.deskripsi or "",
            item.qty,
            item.satuan,
            item.harga_final_pcs,   # harga satuan yang sudah termasuk PPN
            item.harga_jual_total,  # total baris ini (harga satuan x qty)
        ] + [extra.get(str(c.id), "") for c in custom_cols]

        for col_idx, val in enumerate(values, start=1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = ALL_BORDER
            cell.font = DATA_FONT
            if col_idx == 5:  # kolom Deskripsi: multi-baris tetap tampil vertikal
                cell.alignment = Alignment(wrap_text=True, vertical="top")
            elif col_idx in (8, 9):  # kolom harga: format Rupiah
                cell.number_format = '#,##0'
                cell.alignment = Alignment(horizontal="right", vertical="top")
            elif col_idx in (1, 6, 7):  # No, Qty, Satuan
                cell.alignment = Alignment(horizontal="center", vertical="top")
            elif col_idx == 2:  # Gambar
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif col_idx > 9:  # kolom custom
                cell.alignment = Alignment(horizontal="center", vertical="top", wrap_text=True)
            else:
                cell.alignment = Alignment(vertical="top", wrap_text=True)

        # tempel gambar item (kalau ada file-nya) di kolom Gambar (kolom ke-2), diperbesar supaya jelas
        if item.gambar:
            image_full_path = os.path.join(current_app.static_folder, item.gambar)
            if os.path.exists(image_full_path):
                try:
                    xl_img = XLImage(image_full_path)
                    xl_img.width = EXPORT_IMAGE_PX
                    xl_img.height = EXPORT_IMAGE_PX
                    ws.add_image(xl_img, f"B{row_idx}")
                except Exception:
                    pass  # kalau file gambar corrupt/tidak terbaca, lewati saja tanpa gagalkan export

        ws.row_dimensions[row_idx].height = EXPORT_ROW_HEIGHT   # seragam supaya gambar & teks pas
        row_idx += 1

    if not project.items:
        ws.merge_cells(f"A{row_idx}:{get_column_letter(n_cols)}{row_idx}")
        empty_cell = ws.cell(row=row_idx, column=1, value="(Belum ada item pada tabel ini)")
        empty_cell.alignment = Alignment(horizontal="center")
        empty_cell.font = DATA_FONT
        row_idx += 1

    # --- Baris TOTAL, berisi harga yang sudah dihitung (termasuk PPN) ---
    total_row_idx = row_idx
    ws.merge_cells(f"A{total_row_idx}:{get_column_letter(8)}{total_row_idx}")
    total_label_cell = ws.cell(row=total_row_idx, column=1, value="TOTAL KESELURUHAN")
    total_label_cell.font = TOTAL_FONT
    total_label_cell.alignment = Alignment(horizontal="right", vertical="center")
    total_label_cell.fill = TOTAL_FILL
    total_label_cell.border = ALL_BORDER

    total_value_cell = ws.cell(row=total_row_idx, column=9, value=project.grand_total)
    total_value_cell.font = TOTAL_FONT
    total_value_cell.fill = TOTAL_FILL
    total_value_cell.number_format = '#,##0'
    total_value_cell.alignment = Alignment(horizontal="right", vertical="center")
    total_value_cell.border = ALL_BORDER

    # kalau ada kolom custom di sebelah kanan kolom Total (Rp), beri warna latar & border juga biar rapi
    for col_idx in range(10, n_cols + 1):
        c = ws.cell(row=total_row_idx, column=col_idx)
        c.fill = TOTAL_FILL
        c.border = ALL_BORDER

    for col_idx, (_label, width) in enumerate(export_columns, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    ws.freeze_panes = f"A{header_row_idx + 1}"


def build_export_file(projects):
    """Bangun 1 file Excel (multi-sheet, 1 sheet per project) dari daftar Project.
    Dipindah apa adanya dari isi routes/api_export() versi lama (bagian pembuatan
    workbook & penentuan nama file, BUKAN bagian request-parsing/response).
    Return (buffer: io.BytesIO, filename: str)."""
    wb = Workbook()
    wb.remove(wb.active)  # hapus sheet default kosong

    used_titles = set()
    for project in projects:
        title = _safe_sheet_title(project.name, used_titles)
        _write_project_sheet(wb, project, title)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    if len(projects) == 1:
        safe_name = re.sub(r"[^\w\-. ]", "_", projects[0].name).strip() or "tabel"
        filename = f"Budget_{safe_name}.xlsx"
    else:
        filename = f"Budget_Export_{datetime.utcnow().strftime('%Y%m%d_%H%M')}.xlsx"

    return buffer, filename
