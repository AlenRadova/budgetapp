"""Pembuatan file PDF (.pdf) untuk export 1 atau beberapa tabel/project.

Mempertahankan informasi yang sama dengan services/excel_service.py (kolom
dasar, urutan, custom column, gambar, grand total) -- hanya format output
yang berbeda. services/excel_service.py TIDAK dihapus/diubah (lihat
DEVELOPMENT.md, bagian "Excel legacy" Stage 11); pdf_service.py ini murni
tambahan baru yang sekarang dipanggil dari routes/export.py.

Library: ReportLab (Platypus: SimpleDocTemplate + Table, bukan Canvas
manual) -- dipilih karena pure-Python (tidak butuh dependency sistem
tambahan di Windows/Laragon) dan Table/TableStyle sudah menangani page
break otomatis untuk tabel panjang, termasuk mengulang header di halaman
berikutnya (repeatRows).

CATATAN KETERBATASAN FONT (lihat DEVELOPMENT.md untuk detail): font
default ReportLab (Helvetica, base-14 PDF font) mendukung karakter Latin
standar (termasuk teks Bahasa Indonesia tanpa diakritik khusus) tetapi
TIDAK mendukung emoji atau aksara non-Latin (mis. Kanji, Arab, Cyrillic).
Karakter yang tidak didukung font akan tampil sebagai kotak/hilang di
PDF -- ini keterbatasan bawaan ReportLab base font, BUKAN sesuatu yang
diam-diam diubah/disensor oleh service ini (teks aslinya tidak dimodifikasi
sama sekali, hanya rendering-nya yang terbatas pada font ini).
"""
import io
import os
import re
from datetime import datetime
from xml.sax.saxutils import escape

from flask import current_app
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as RLImage,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from models import CustomColumn

# ---------------------------------------------------------------------------
# Style & layout constants
# ---------------------------------------------------------------------------
PAGE_SIZE = landscape(A4)
MARGIN = 1.7 * cm

HEADER_BG = colors.HexColor("#D9DDFB")   # sama nuansa dengan HEADER_FILL di excel_service.py
TOTAL_BG = colors.HexColor("#EEF2FF")    # sama nuansa dengan TOTAL_FILL di excel_service.py
GRID_COLOR = colors.black

IMAGE_THUMB_CM = 2.2  # ukuran thumbnail gambar di PDF (cm)

# Definisi kolom dasar per jenis tabel (Stage 12). Setiap entri: (field_key,
# label, lebar_cm). field_key dipakai untuk menyusun isi baris secara dinamis
# di _build_project_table() -- BUKAN hardcode index kolom -- supaya susunan
# kolom yang berubah-ubah (Sparepart dengan/tanpa Gambar, atau Mesin) tetap
# aman tanpa salah taruh nilai di kolom yang salah.
SPAREPART_COLUMNS_BASE = [
    ("no", "No", 0.9),
    ("gambar", "Gambar", 2.6),
    ("id_barang", "ID Barang", 2.4),
    ("nama", "Nama Barang / Sparepart", 4.6),
    ("deskripsi", "Deskripsi", 4.6),
    ("qty", "Qty", 1.4),
    ("satuan", "Satuan", 1.8),
    ("harga", "Harga Satuan (Rp)", 3.0),
    ("total", "Total (Rp)", 3.0),
]
MESIN_COLUMNS_BASE = [
    ("no", "No", 0.9),
    ("nama", "Mesin", 5.5),
    ("deskripsi", "Deskripsi", 5.5),
    ("qty", "Qty", 1.6),
    ("satuan", "Sat", 1.6),
    ("harga", "Harga (Rp)", 3.4),
    ("total", "Total Harga (Rp)", 3.6),
]
CUSTOM_COLUMN_WIDTH_CM = 2.8


def _columns_for_project(project, has_image):
    """Tentukan susunan kolom (field_key, label, lebar_cm) untuk 1 project,
    berdasarkan table_type dan (khusus Sparepart) apakah ada minimal 1 item
    bergambar. Setiap project dievaluasi independen -- lihat build_export_pdf()."""
    table_type = (project.table_type or "sparepart").strip().lower()
    if table_type == "mesin":
        base = MESIN_COLUMNS_BASE
    else:
        base = [c for c in SPAREPART_COLUMNS_BASE if not (c[0] == "gambar" and not has_image)]

    custom_cols = CustomColumn.query.filter_by(project_id=project.id).order_by(CustomColumn.position).all()
    columns = list(base) + [(f"custom_{c.id}", c.name, CUSTOM_COLUMN_WIDTH_CM) for c in custom_cols]
    return columns, custom_cols, table_type

_styles = getSampleStyleSheet()
_TITLE_STYLE = ParagraphStyle("pdf_title", parent=_styles["Title"], fontSize=16, spaceAfter=2)
_SUBTITLE_STYLE = ParagraphStyle("pdf_subtitle", parent=_styles["Normal"], fontSize=10, textColor=colors.HexColor("#555555"))
_HEADER_CELL_STYLE = ParagraphStyle(
    "header_cell", parent=_styles["Normal"], fontSize=8, leading=10,
    alignment=TA_CENTER, fontName="Helvetica-Bold",
)
_BODY_CELL_STYLE = ParagraphStyle("body_cell", parent=_styles["Normal"], fontSize=8, leading=10)
_BODY_CELL_CENTER_STYLE = ParagraphStyle("body_cell_center", parent=_BODY_CELL_STYLE, alignment=TA_CENTER)
_BODY_CELL_RIGHT_STYLE = ParagraphStyle("body_cell_right", parent=_BODY_CELL_STYLE, alignment=TA_RIGHT)
_TOTAL_LABEL_STYLE = ParagraphStyle("total_label", parent=_styles["Normal"], fontSize=10, fontName="Helvetica-Bold", alignment=TA_RIGHT)
_TOTAL_VALUE_STYLE = ParagraphStyle("total_value", parent=_styles["Normal"], fontSize=10, fontName="Helvetica-Bold", alignment=TA_RIGHT)
_EMPTY_STYLE = ParagraphStyle("empty_row", parent=_styles["Normal"], fontSize=9, alignment=TA_CENTER, textColor=colors.HexColor("#666666"))


def _format_rupiah(value):
    """Format angka sebagai Rupiah, konsisten persis dengan formatRupiah() di
    static/js/app.js: "Rp " + toLocaleString("id-ID") -> pemisah ribuan titik,
    tanpa desimal."""
    try:
        n = round(float(value))
    except (TypeError, ValueError):
        n = 0
    return "Rp " + f"{int(n):,}".replace(",", ".")


def _safe_filename_part(name):
    """Sama persis dengan pola sanitasi nama file di excel_service.build_export_file()."""
    return re.sub(r"[^\w\-. ]", "_", name).strip() or "tabel"


def _p(text, style):
    """Bungkus teks sebagai Paragraph (supaya bisa wrap otomatis di dalam sel tabel).

    Paragraph ReportLab memakai markup mirip XML/HTML, sehingga:
    - Karakter newline ("\\n") pada teks asli (mis. Deskripsi multi-baris,
      yang di web memang ditampilkan sejajar ke bawah per baris -- lihat
      form_text di templates/project.html) TIDAK otomatis jadi baris baru
      kalau ditulis apa adanya -- harus diubah eksplisit jadi tag <br/>.
    - Karakter &, <, > pada teks user (nama barang, deskripsi, dll) harus
      di-escape dulu, kalau tidak akan dianggap markup oleh Paragraph dan
      bisa merender salah atau gagal sama sekali.
    """
    if text is None or text == "":
        return ""
    escaped = escape(str(text))
    escaped = escaped.replace("\n", "<br/>")
    return Paragraph(escaped, style)


def _build_project_table(project):
    """Bangun 1 objek Table ReportLab untuk 1 project. Susunan kolom mengikuti
    project.table_type ("mesin"/"sparepart") dan, khusus Sparepart, apakah
    project ini punya minimal 1 item bergambar -- lihat _columns_for_project().
    Setiap project independen: tabel Mesin dan Sparepart bisa tercampur dalam
    1 file PDF (multi-project export), masing-masing pakai kolomnya sendiri."""
    has_image = any(item.gambar for item in project.items)
    columns, custom_cols, table_type = _columns_for_project(project, has_image)
    field_keys = [key for key, _label, _w in columns]
    n_cols = len(columns)
    total_idx = field_keys.index("total")

    header_row = [_p(label, _HEADER_CELL_STYLE) for _key, label, _w in columns]
    data_rows = [header_row]
    row_heights = [0.8 * cm]

    for i, item in enumerate(project.items, start=1):
        extra = item.extra_data_dict
        row = []

        for key in field_keys:
            if key == "no":
                row.append(_p(i, _BODY_CELL_CENTER_STYLE))
            elif key == "gambar":
                # coba render thumbnail; kalau file tidak ada/corrupt, SKIP gambar
                # tapi tetap lanjutkan baris (tidak menggagalkan seluruh export)
                cell = ""
                if item.gambar:
                    image_full_path = os.path.join(current_app.static_folder, item.gambar)
                    if os.path.exists(image_full_path):
                        try:
                            cell = RLImage(image_full_path, width=IMAGE_THUMB_CM * cm, height=IMAGE_THUMB_CM * cm)
                        except Exception:
                            cell = ""  # file ada tapi corrupt/format tidak didukung -> skip gambar saja
                row.append(cell)
            elif key == "id_barang":
                row.append(_p(item.id_barang or "", _BODY_CELL_STYLE))
            elif key == "nama":
                row.append(_p(item.sparepart or "", _BODY_CELL_STYLE))
            elif key == "deskripsi":
                row.append(_p(item.deskripsi or "", _BODY_CELL_STYLE))
            elif key == "qty":
                row.append(_p(item.qty, _BODY_CELL_CENTER_STYLE))
            elif key == "satuan":
                row.append(_p(item.satuan, _BODY_CELL_CENTER_STYLE))
            elif key == "harga":
                row.append(_p(_format_rupiah(item.harga_final_pcs), _BODY_CELL_RIGHT_STYLE))  # sudah termasuk PPN (Mesin: PPN=0, jadi = harga_pcs)
            elif key == "total":
                row.append(_p(_format_rupiah(item.harga_jual_total), _BODY_CELL_RIGHT_STYLE))  # total baris = harga_final_pcs * qty
            elif key.startswith("custom_"):
                col_id = key.split("_", 1)[1]
                row.append(_p(extra.get(col_id, ""), _BODY_CELL_CENTER_STYLE))
            else:
                row.append("")

        data_rows.append(row)
        # Auto-height (None): ReportLab menghitung tinggi baris dari kebutuhan
        # konten sesungguhnya (termasuk wrapping Paragraph Deskripsi multi-baris),
        # bukan nilai tetap -- ini yang membuat Deskripsi panjang tidak
        # terpotong/dipaksa 1 baris. Kalau baris ini juga punya gambar,
        # ReportLab otomatis mengambil tinggi maksimum di antara gambar
        # (tinggi tetap IMAGE_THUMB_CM) dan Paragraph yang wrap, jadi layout
        # tetap benar untuk kedua kasus.
        row_heights.append(None)

    if not project.items:
        empty_row = [_p("(Belum ada item pada tabel ini)", _EMPTY_STYLE)] + [""] * (n_cols - 1)
        data_rows.append(empty_row)
        row_heights.append(1.0 * cm)

    # --- baris TOTAL KESELURUHAN, nilainya dari project.grand_total (bukan hitung ulang) ---
    total_row = [""] * n_cols
    total_row[0] = _p("TOTAL KESELURUHAN", _TOTAL_LABEL_STYLE)
    total_row[total_idx] = _p(_format_rupiah(project.grand_total), _TOTAL_VALUE_STYLE)
    data_rows.append(total_row)
    row_heights.append(0.9 * cm)
    total_row_idx = len(data_rows) - 1

    col_widths = [w * cm for _key, _label, w in columns]
    table = Table(data_rows, colWidths=col_widths, rowHeights=row_heights, repeatRows=1)

    style_cmds = [
        ("GRID", (0, 0), (-1, -1), 0.5, GRID_COLOR),
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BACKGROUND", (0, total_row_idx), (-1, total_row_idx), TOTAL_BG),
        # merge label TOTAL KESELURUHAN dari kolom pertama sampai persis sebelum kolom "total"
        ("SPAN", (0, total_row_idx), (max(total_idx - 1, 0), total_row_idx)),
    ]
    if not project.items:
        empty_row_idx = 1
        style_cmds.append(("SPAN", (0, empty_row_idx), (n_cols - 1, empty_row_idx)))

    table.setStyle(TableStyle(style_cmds))
    return table


def build_export_pdf(projects):
    """Bangun 1 file PDF (multi-section, 1 section per project) dari daftar
    Project. Pola return sama dengan build_export_file() di excel_service.py:
    (buffer: io.BytesIO, filename: str) -- supaya routes/export.py hanya
    perlu ganti satu baris import + mimetype.

    READ ONLY: fungsi ini tidak melakukan db.session.commit() atau perubahan
    data apapun -- murni membaca data yang sudah ada."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=PAGE_SIZE,
        leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN, bottomMargin=MARGIN,
        title="Budget Export",
    )

    generated_at = datetime.now().strftime("%d/%m/%Y %H:%M")

    story = []
    for idx, project in enumerate(projects):
        story.append(Paragraph("BUDGETAPP", _TITLE_STYLE))
        story.append(Paragraph(project.name, ParagraphStyle("project_name", parent=_styles["Heading2"], spaceAfter=4)))
        story.append(Paragraph(
            f"Jumlah item: {project.item_count} &nbsp;&nbsp;|&nbsp;&nbsp; Digenerate: {generated_at}",
            _SUBTITLE_STYLE,
        ))
        story.append(Spacer(1, 0.4 * cm))
        story.append(_build_project_table(project))

        if idx < len(projects) - 1:
            story.append(PageBreak())

    doc.build(story, onFirstPage=_add_page_number, onLaterPages=_add_page_number)
    buffer.seek(0)

    if len(projects) == 1:
        filename = f"Budget_{_safe_filename_part(projects[0].name)}.pdf"
    else:
        filename = f"Budget_Export_{datetime.utcnow().strftime('%Y%m%d_%H%M')}.pdf"

    return buffer, filename


def _add_page_number(canvas, doc):
    """Nomor halaman sederhana di kanan-bawah tiap halaman."""
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(PAGE_SIZE[0] - MARGIN, 0.8 * cm, f"Halaman {doc.page}")
    canvas.restoreState()
