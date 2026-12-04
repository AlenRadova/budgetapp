from datetime import datetime

from extensions import db


class History(db.Model):
    """Log riwayat semua perubahan data (audit trail)."""
    __tablename__ = "history"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    project_id = db.Column(db.Integer, nullable=True)   # disimpan meski project sudah dihapus
    project_name = db.Column(db.String(255), default="")
    action = db.Column(db.String(50))       # created/updated/deleted/renamed
    entity = db.Column(db.String(50))       # project/item
    detail = db.Column(db.Text, default="")  # deskripsi human readable
    before = db.Column(db.Text, default="")  # json snapshot sebelum (opsional)
    after = db.Column(db.Text, default="")   # json snapshot sesudah (opsional)

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.strftime("%Y-%m-%d %H:%M:%S") if self.timestamp else "",
            "timestamp_display": self.timestamp.strftime("%d-%m-%Y %H:%M") if self.timestamp else "",
            "project_id": self.project_id,
            "project_name": self.project_name,
            "action": self.action,
            "entity": self.entity,
            "detail": self.detail,
            "before": self.before,
            "after": self.after,
        }
