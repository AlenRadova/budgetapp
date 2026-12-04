from datetime import datetime

from extensions import db


class Project(db.Model):
    """Satu 'tabel' / sheet, mis. 'PT Hisamitsu 1', bersifat dinamis (CRUD bebas)."""
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.String(500), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    items = db.relationship(
        "Item", backref="project", cascade="all, delete-orphan",
        order_by="Item.position"
    )
    custom_columns = db.relationship(
        "CustomColumn", backref="project", cascade="all, delete-orphan",
        order_by="CustomColumn.position"
    )

    @property
    def item_count(self):
        return len(self.items)

    @property
    def grand_total(self):
        return sum(i.harga_jual_total for i in self.items)

    def to_dict(self, with_items=False):
        data = {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M") if self.created_at else "",
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M") if self.updated_at else "",
            "item_count": self.item_count,
            "grand_total": self.grand_total,
        }
        if with_items:
            data["items"] = [i.to_dict() for i in self.items]
        return data
