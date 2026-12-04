from datetime import datetime

from extensions import db


class CustomColumn(db.Model):
    """Kolom tambahan yang didefinisikan bebas oleh user untuk satu tabel/project
    tertentu (mis. 'Lokasi Gudang', 'Supplier', dll). Nilainya disimpan di
    Item.extra_data sebagai JSON, dikunci pakai id kolom ini (bukan nama), supaya
    tetap konsisten walau kolomnya nanti diganti nama."""
    __tablename__ = "custom_columns"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    position = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {"id": self.id, "project_id": self.project_id, "name": self.name, "position": self.position}
