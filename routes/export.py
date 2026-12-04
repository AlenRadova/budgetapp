"""API Export tabel/project ke file PDF (.pdf).

Stage 11: sebelumnya endpoint ini menghasilkan file Excel (.xlsx) lewat
services/excel_service.py. Sekarang menghasilkan PDF lewat
services/pdf_service.py -- URL, method, dan parameter TIDAK berubah.
services/excel_service.py TIDAK dihapus (dipertahankan sebagai referensi/
rollback, lihat DEVELOPMENT.md)."""
from flask import Blueprint, request, jsonify, send_file

from models import Project
from services.pdf_service import build_export_pdf

export_bp = Blueprint("export", __name__)


@export_bp.route("/api/export", methods=["GET"])
def api_export():
    """Export 1 atau beberapa tabel ke satu file PDF, 1 section per tabel,
    mengikuti struktur informasi yang sama seperti export Excel sebelumnya."""
    ids_param = request.args.get("project_ids", "")
    ids = [int(x) for x in ids_param.split(",") if x.strip().isdigit()]
    if not ids:
        return jsonify({"error": "Pilih minimal 1 tabel untuk diexport"}), 400

    projects = Project.query.filter(Project.id.in_(ids)).order_by(Project.name).all()
    if not projects:
        return jsonify({"error": "Tabel tidak ditemukan"}), 404

    buffer, filename = build_export_pdf(projects)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=filename,
        mimetype="application/pdf",
    )
