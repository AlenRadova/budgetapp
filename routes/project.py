"""API CRUD untuk Project (tabel/sheet)."""
from flask import Blueprint, request, jsonify

from extensions import db
from models import Project
from services.history_service import log_history

project_bp = Blueprint("project", __name__)


@project_bp.route("/api/projects", methods=["GET"])
def api_list_projects():
    projects = Project.query.order_by(Project.updated_at.desc()).all()
    return jsonify([p.to_dict() for p in projects])


@project_bp.route("/api/projects", methods=["POST"])
def api_create_project():
    data = request.get_json(force=True)
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "Nama tabel wajib diisi"}), 400

    table_type = (data.get("table_type") or "sparepart").strip().lower()
    if table_type not in ("mesin", "sparepart"):
        table_type = "sparepart"

    project = Project(name=name, description=data.get("description", ""), table_type=table_type)
    db.session.add(project)
    db.session.flush()
    log_history(project, "created", "project", f"Tabel '{project.name}' dibuat")
    db.session.commit()
    return jsonify(project.to_dict()), 201


@project_bp.route("/api/projects/<int:project_id>", methods=["PUT"])
def api_update_project(project_id):
    project = Project.query.get_or_404(project_id)
    data = request.get_json(force=True)
    old_name = project.name

    new_name = (data.get("name") or "").strip()
    if new_name:
        project.name = new_name
    if "description" in data:
        project.description = data.get("description", "")

    if old_name != project.name:
        log_history(project, "renamed", "project", f"Tabel '{old_name}' diganti nama menjadi '{project.name}'")
    else:
        log_history(project, "updated", "project", f"Tabel '{project.name}' diperbarui")

    db.session.commit()
    return jsonify(project.to_dict())


@project_bp.route("/api/projects/<int:project_id>", methods=["DELETE"])
def api_delete_project(project_id):
    project = Project.query.get_or_404(project_id)
    name = project.name
    log_history(project, "deleted", "project", f"Tabel '{name}' beserta {len(project.items)} item dihapus")
    db.session.delete(project)
    db.session.commit()
    return jsonify({"ok": True})
