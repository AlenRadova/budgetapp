"""API History (audit trail) dan restore item dari snapshot history."""
import json

from flask import Blueprint, request, jsonify

from extensions import db
from models import Project, Item, History
from services.history_service import log_history
from utils.date_utils import parse_date_range

history_bp = Blueprint("history", __name__)


@history_bp.route("/api/history", methods=["GET"])
def api_history():
    q = History.query
    project_id = request.args.get("project_id")
    action = request.args.get("action")
    entity = request.args.get("entity")
    keyword = request.args.get("q")

    filter_mode = request.args.get("filter_mode")   # date|month|year
    filter_value = request.args.get("filter_value")

    if project_id:
        q = q.filter(History.project_id == int(project_id))
    if action:
        q = q.filter(History.action == action)
    if entity:
        q = q.filter(History.entity == entity)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(db.or_(History.detail.like(like), History.project_name.like(like)))
    if filter_mode and filter_value:
        try:
            start, end = parse_date_range(filter_mode, filter_value)
            q = q.filter(History.timestamp >= start, History.timestamp < end)
        except (ValueError, IndexError):
            pass

    q = q.order_by(History.timestamp.desc()).limit(500)
    return jsonify([h.to_dict() for h in q.all()])


@history_bp.route("/api/history/<int:history_id>/restore-item", methods=["POST"])
def api_restore_item(history_id):
    """Kembalikan item ke kondisi 'before' dari sebuah entri history (undo edit/hapus)."""
    h = History.query.get_or_404(history_id)
    if h.entity != "item" or not h.before:
        return jsonify({"error": "Entri history ini tidak bisa dipulihkan"}), 400

    snapshot = json.loads(h.before)
    project = Project.query.get(h.project_id)
    if not project:
        return jsonify({"error": "Tabel asal sudah tidak ada"}), 400

    id_barang = snapshot.get("id_barang")
    if not id_barang:
        return jsonify({"error": "Snapshot lama ini tidak punya ID Barang, tidak bisa dipulihkan otomatis"}), 400

    item = db.session.get(Item, (project.id, id_barang))
    if item is None:
        # item sudah dihapus permanen -> buat baru dengan data snapshot
        item = Item(project_id=project.id, id_barang=id_barang)
        db.session.add(item)

    item.sparepart = snapshot.get("sparepart", "")
    item.deskripsi = snapshot.get("deskripsi", "")
    item.qty = snapshot["qty"]
    item.satuan = snapshot["satuan"]
    item.harga_pcs = snapshot["harga_pcs"]
    item.ppn_percent = snapshot["ppn_percent"]

    log_history(project, "updated", "item", f"Item '{item.sparepart}' (ID Barang: {item.id_barang}) dipulihkan dari riwayat", after=item.to_dict())
    db.session.commit()
    return jsonify(item.to_dict())
