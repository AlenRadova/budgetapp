"""
Tempat deklarasi Flask extension (saat ini hanya SQLAlchemy).

Kenapa file ini ada:
Sebelumnya `db = SQLAlchemy(app)` dibuat langsung terikat ke object `app` di
app.py. Begitu model (Project, Item, dst) dipindah ke file terpisah, mereka
butuh `db` tanpa harus import app.py -- kalau import app.py, sementara
app.py sendiri nanti perlu import model untuk membuat tabel, itu jadi
circular import.

Solusinya: `db` dibuat di sini TANPA app (SQLAlchemy()), lalu baru
"ditempelkan" ke app lewat db.init_app(app) di app.py. Model cukup:

    from extensions import db

PENTING: file ini tidak boleh import apapun dari models/, routes/, atau
services/ -- kalau sampai terjadi, circular import akan muncul lagi dari
arah sebaliknya.
"""
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
