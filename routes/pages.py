"""
Route yang HANYA merender halaman (bukan API). Data sebenarnya diambil
frontend lewat fetch ke endpoint /api/... setelah halaman dimuat -- route
di sini cuma menyiapkan "shell" HTML-nya.
"""
from flask import Blueprint, render_template

from models import Project

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def index():
    projects = Project.query.order_by(Project.updated_at.desc()).all()
    return render_template("index.html", projects=projects)


@pages_bp.route("/project/<int:project_id>")
def project_detail(project_id):
    project = Project.query.get_or_404(project_id)
    return render_template("project.html", project=project)


@pages_bp.route("/history")
def history_page():
    return render_template("history.html")


@pages_bp.route("/laporan")
def laporan_page():
    return render_template("laporan.html")
