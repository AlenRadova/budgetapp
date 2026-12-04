"""API CRUD untuk CustomColumn (kolom dinamis per project)."""
from flask import Blueprint, request, jsonify

from extensions import db
from models import Project, CustomColumn
from services.history_service import log_history

custom_column_bp = Blueprint("custom_column", __name__)


@custom_column_bp.route("/api/projects/<int:project_id>/columns", methods=["GET"])
def api_list_columns(project_id):
    Project.query.get_or_404(project_id)
    cols = CustomColumn.query.filter_by(project_id=project_id).order_by(CustomColumn.position).all()
    return jsonify([c.to_dict() for c in cols])


@custom_column_bp.route("/api/projects/<int:project_id>/columns", methods=["POST"])
def api_create_column(project_id):
    project = Project.query.get_or_404(project_id)
    data = request.get_json(force=True)
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Nama kolom wajib diisi"}), 400

    max_pos = db.session.query(db.func.max(CustomColumn.position)).filter_by(project_id=project.id).scalar() or 0
    col = CustomColumn(project_id=project.id, name=name, position=max_pos + 1)
    db.session.add(col)
    log_history(project, "created", "column", f"Kolom '{name}' ditambahkan ke tabel '{project.name}'")
    db.session.commit()
    return jsonify(col.to_dict()), 201


@custom_column_bp.route("/api/columns/<int:column_id>", methods=["PUT"])
def api_rename_column(column_id):
    col = CustomColumn.query.get_or_404(column_id)
    project = Project.query.get(col.project_id)
    data = request.get_json(force=True)
    old_name = col.name
    new_name = (data.get("name") or "").strip()
    if not new_name:
        return jsonify({"error": "Nama kolom wajib diisi"}), 400
    col.name = new_name
    if project:
        log_history(project, "renamed", "column", f"Kolom '{old_name}' di tabel '{project.name}' diganti nama menjadi '{new_name}'")
    db.session.commit()
    return jsonify(col.to_dict())


@custom_column_bp.route("/api/columns/<int:column_id>", methods=["DELETE"])
def api_delete_column(column_id):
    col = CustomColumn.query.get_or_404(column_id)
    project = Project.query.get(col.project_id)
    name = col.name
    db.session.delete(col)
    if project:
        log_history(project, "deleted", "column", f"Kolom '{name}' dihapus dari tabel '{project.name}'")
    db.session.commit()
    return jsonify({"ok": True})
