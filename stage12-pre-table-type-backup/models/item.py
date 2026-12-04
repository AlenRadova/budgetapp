import json
from datetime import datetime

from extensions import db


class Item(db.Model):
    """Satu baris item di dalam sebuah Project (tabel).

    Primary key komposit (project_id, id_barang): ID Barang diinput manual oleh
    user dan jadi primary key di database, tapi digabung dengan project_id supaya
    ID Barang yang sama tetap boleh dipakai di tabel/klien yang berbeda (mis. sparepart
    yang sama dibeli untuk 2 project berbeda) - hanya harus unik DI DALAM 1 tabel."""
    __tablename__ = "items"

    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), primary_key=True)
    id_barang = db.Column(db.String(100), primary_key=True)   # ID/kode barang - primary key, diinput user sendiri
    position = db.Column(db.Integer, default=0)  # urutan baris

    sparepart = db.Column(db.String(500), default="")   # nama barang / sparepart
    deskripsi = db.Column(db.Text, default="")            # keterangan/deskripsi tambahan (kolom terpisah)
    qty = db.Column(db.Float, default=1)
    satuan = db.Column(db.String(50), default="Unit")
    harga_pcs = db.Column(db.Float, default=0)      # harga per pcs sebelum ppn
    ppn_percent = db.Column(db.Float, default=0)     # persen ppn/pajak yang diinput user
    gambar = db.Column(db.String(300), default="")   # path relatif file gambar di folder static/
    extra_data = db.Column(db.Text, default="{}")     # nilai kolom custom, format JSON {"<column_id>": "value"}

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # ---- perhitungan turunan ----
    @property
    def ppn_per_pcs(self):
        return round(self.harga_pcs * (self.ppn_percent / 100.0), 2)

    @property
    def harga_final_pcs(self):
        """Harga per pcs setelah ditambah ppn."""
        return round(self.harga_pcs + self.ppn_per_pcs, 2)

    @property
    def harga_total_sebelum_ppn(self):
        return round(self.harga_pcs * self.qty, 2)

    @property
    def harga_jual_total(self):
        """Total harga jual (sudah termasuk ppn) = harga_final_pcs * qty."""
        return round(self.harga_final_pcs * self.qty, 2)

    @property
    def extra_data_dict(self):
        try:
            return json.loads(self.extra_data) if self.extra_data else {}
        except (TypeError, ValueError):
            return {}

    def to_dict(self):
        return {
            "project_id": self.project_id,
            "id_barang": self.id_barang,
            "position": self.position,
            "sparepart": self.sparepart or "",
            "deskripsi": self.deskripsi or "",
            "qty": self.qty,
            "satuan": self.satuan,
            "harga_pcs": self.harga_pcs,
            "ppn_percent": self.ppn_percent,
            "ppn_per_pcs": self.ppn_per_pcs,
            "harga_final_pcs": self.harga_final_pcs,
            "harga_total_sebelum_ppn": self.harga_total_sebelum_ppn,
            "harga_jual_total": self.harga_jual_total,
            "gambar_url": f"/static/{self.gambar}" if self.gambar else None,
            "extra_data": self.extra_data_dict,
            "tanggal_input": self.created_at.strftime("%d-%m-%Y") if self.created_at else "",
            "tanggal_input_iso": self.created_at.strftime("%Y-%m-%d") if self.created_at else "",
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M") if self.updated_at else "",
        }
