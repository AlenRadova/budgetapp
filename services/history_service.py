"""Pencatatan history/audit trail. Reusable, dipanggil dari banyak route
(project, item, custom_column, history/restore)."""
import json

from extensions import db
from models import History


def log_history(project, action, entity, detail, before=None, after=None):
    """Dipindah apa adanya dari app.py (lewat lokasi sementara di
    models/history.py) -- tidak ada perubahan logic.

    Catatan penting yang TIDAK berubah:
    - project_id disimpan sebagai Integer biasa (History.project_id BUKAN
      ForeignKey), supaya baris history tetap ada walau project sudah dihapus.
    - project_name disalin sebagai teks pada saat pencatatan, supaya nama
      project tetap terbaca di history meski project itu sendiri sudah hilang.
    """
    h = History(
        project_id=project.id if project else None,
        project_name=project.name if project else "",
        action=action,
        entity=entity,
        detail=detail,
        before=json.dumps(before, ensure_ascii=False) if before is not None else "",
        after=json.dumps(after, ensure_ascii=False) if after is not None else "",
    )
    db.session.add(h)
