"""API Laporan/filter item lintas semua tabel berdasarkan tanggal input."""
from flask import Blueprint, request, jsonify

from models import Item
from utils.date_utils import parse_date_range

laporan_bp = Blueprint("laporan", __name__)


@laporan_bp.route("/api/items/filter", methods=["GET"])
def api_filter_items():
    """Laporan/filter item lintas semua tabel berdasarkan tanggal input.
    Query params: mode=date|month|year, value sesuai mode
      mode=date  -> value "YYYY-MM-DD" (tanggal spesifik)
      mode=month -> value "YYYY-MM"    (bulan tertentu, semua tanggal)
      mode=year  -> value "YYYY"       (tahun tertentu, semua bulan/tanggal)
    """
    mode = request.args.get("mode", "")
    value = request.args.get("value", "")
    if not mode or not value:
        return jsonify({"error": "mode dan value wajib diisi"}), 400
    try:
        start, end = parse_date_range(mode, value)
    except (ValueError, IndexError):
        return jsonify({"error": "Format filter tidak valid"}), 400

    items = (
        Item.query
        .filter(Item.created_at >= start, Item.created_at < end)
        .order_by(Item.created_at.desc())
        .all()
    )

    result = []
    grand_total = 0
    for it in items:
        d = it.to_dict()
        d["project_name"] = it.project.name if it.project else "(tabel terhapus)"
        result.append(d)
        grand_total += it.harga_jual_total

    return jsonify({"items": result, "grand_total": round(grand_total, 2), "count": len(result)})
