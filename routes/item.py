"""API CRUD untuk Item (baris di dalam project), termasuk upload/hapus gambar."""
import json
from datetime import datetime

from flask import Blueprint, request, jsonify

from extensions import db
from models import Project, Item
from services.history_service import log_history
from services.image_service import _allowed_image_filename, _delete_image_file, _save_standardized_image
from utils.helpers import _to_float

item_bp = Blueprint("item", __name__)


@item_bp.route("/api/projects/<int:project_id>/items", methods=["GET"])
def api_list_items(project_id):
    project = Project.query.get_or_404(project_id)
    return jsonify([i.to_dict() for i in project.items])


@item_bp.route("/api/projects/<int:project_id>/items", methods=["POST"])
def api_create_item(project_id):
    project = Project.query.get_or_404(project_id)
    data = request.get_json(force=True)

    id_barang = (data.get("id_barang") or "").strip()
    if not id_barang:
        return jsonify({"error": "ID Barang wajib diisi (dipakai sebagai primary key)"}), 400

    existing = db.session.get(Item, (project.id, id_barang))
    if existing is not None:
        return jsonify({"error": f"ID Barang '{id_barang}' sudah dipakai di tabel ini. Gunakan ID Barang lain."}), 400

    max_pos = db.session.query(db.func.max(Item.position)).filter_by(project_id=project.id).scalar() or 0

    item = Item(
        project_id=project.id,
        id_barang=id_barang,
        position=max_pos + 1,
        sparepart=data.get("sparepart", ""),
        deskripsi=data.get("deskripsi", ""),
        qty=_to_float(data.get("qty"), 1),
        satuan=data.get("satuan", "Unit"),
        harga_pcs=_to_float(data.get("harga_pcs"), 0),
        ppn_percent=_to_float(data.get("ppn_percent"), 0),
        extra_data=json.dumps(data.get("extra_data") or {}, ensure_ascii=False),
    )
    db.session.add(item)
    db.session.flush()
    log_history(project, "created", "item", f"Item '{item.sparepart or '(tanpa nama)'}' (ID Barang: {item.id_barang}) ditambahkan ke '{project.name}'", after=item.to_dict())
    project.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(item.to_dict()), 201


@item_bp.route("/api/projects/<int:project_id>/items/<path:id_barang>", methods=["PUT"])
def api_update_item(project_id, id_barang):
    item = db.session.get(Item, (project_id, id_barang))
    if item is None:
        return jsonify({"error": "Item tidak ditemukan"}), 404
    project = item.project
    before = item.to_dict()
    data = request.get_json(force=True)

    if "sparepart" in data:
        item.sparepart = data.get("sparepart", "")
    if "deskripsi" in data:
        item.deskripsi = data.get("deskripsi", "")
    if "qty" in data:
        item.qty = _to_float(data.get("qty"), item.qty)
    if "satuan" in data:
        item.satuan = data.get("satuan", item.satuan)
    if "harga_pcs" in data:
        item.harga_pcs = _to_float(data.get("harga_pcs"), item.harga_pcs)
    if "ppn_percent" in data:
        item.ppn_percent = _to_float(data.get("ppn_percent"), item.ppn_percent)
    if "extra_data" in data and isinstance(data.get("extra_data"), dict):
        item.extra_data = json.dumps(data.get("extra_data"), ensure_ascii=False)

    # ID Barang adalah primary key -> boleh diganti, tapi harus tetap unik di dalam tabel ini
    new_id_barang = (data.get("id_barang") or "").strip() if "id_barang" in data else None
    if new_id_barang and new_id_barang != item.id_barang:
        clash = db.session.get(Item, (project_id, new_id_barang))
        if clash is not None:
            return jsonify({"error": f"ID Barang '{new_id_barang}' sudah dipakai di tabel ini. Gunakan ID Barang lain."}), 400
        item.id_barang = new_id_barang

    log_history(project, "updated", "item", f"Item '{item.sparepart or '(tanpa nama)'}' (ID Barang: {item.id_barang}) di '{project.name}' diperbarui", before=before, after=item.to_dict())
    project.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(item.to_dict())


@item_bp.route("/api/projects/<int:project_id>/items/<path:id_barang>", methods=["DELETE"])
def api_delete_item(project_id, id_barang):
    item = db.session.get(Item, (project_id, id_barang))
    if item is None:
        return jsonify({"error": "Item tidak ditemukan"}), 404
    project = item.project
    before = item.to_dict()
    name = item.sparepart or "(tanpa nama)"
    _delete_image_file(item.gambar)
    db.session.delete(item)
    log_history(project, "deleted", "item", f"Item '{name}' (ID Barang: {id_barang}) dihapus dari '{project.name}'", before=before)
    project.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({"ok": True})


@item_bp.route("/api/projects/<int:project_id>/items/<path:id_barang>/gambar", methods=["POST"])
def api_upload_item_image(project_id, id_barang):
    item = db.session.get(Item, (project_id, id_barang))
    if item is None:
        return jsonify({"error": "Item tidak ditemukan"}), 404

    file = request.files.get("file")
    if not file or file.filename == "":
        return jsonify({"error": "Tidak ada file yang diupload"}), 400
    if not _allowed_image_filename(file.filename):
        return jsonify({"error": "Format file tidak didukung. Gunakan JPG, PNG, WEBP, atau GIF."}), 400

    try:
        new_path = _save_standardized_image(file, project_id, id_barang)
    except Exception:
        return jsonify({"error": "Gagal memproses gambar. Pastikan file yang diupload benar-benar file gambar."}), 400

    _delete_image_file(item.gambar)
    item.gambar = new_path
    project = item.project
    project.updated_at = datetime.utcnow()
    log_history(project, "updated", "item", f"Gambar item '{item.sparepart or item.id_barang}' di '{project.name}' diperbarui")
    db.session.commit()
    return jsonify(item.to_dict())


@item_bp.route("/api/projects/<int:project_id>/items/<path:id_barang>/gambar", methods=["DELETE"])
def api_delete_item_image(project_id, id_barang):
    item = db.session.get(Item, (project_id, id_barang))
    if item is None:
        return jsonify({"error": "Item tidak ditemukan"}), 404

    _delete_image_file(item.gambar)
    item.gambar = ""
    project = item.project
    project.updated_at = datetime.utcnow()
    log_history(project, "updated", "item", f"Gambar item '{item.sparepart or item.id_barang}' di '{project.name}' dihapus")
    db.session.commit()
    return jsonify(item.to_dict())
