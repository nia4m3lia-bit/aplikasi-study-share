#!/usr/bin/env python3
"""Study Share - versi SATU FILE (Python + Flask + MySQL).

Cukup file ini saja untuk semuanya:
  * otomatis membuat database & tabel MySQL kalau belum ada,
  * REST API untuk ruang (kode kelas), catatan, dan komentar,
  * seluruh tampilan web (HTML + CSS + JS) tertanam di dalam file ini.

Jalankan:  python app.py   lalu buka http://localhost:5000
"""

import datetime
import os
import random

import mysql.connector
from mysql.connector import pooling
from flask import Flask, jsonify, request, Response
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
try:
    app.json.ensure_ascii = False
except Exception:
    pass

# =========================== KONFIGURASI ===========================
# Ubah di sini kalau perlu. Bisa juga dioverride lewat environment variable
# dengan nama yang sama (mis. DB_PASSWORD).
CONFIG = {
    "HOST": "0.0.0.0",            # 0.0.0.0 = bisa diakses dari device lain
    "PORT": 5000,                 # port web
    "DB_HOST": "127.0.0.1",       # host MySQL
    "DB_PORT": 3306,              # port MySQL
    "DB_USER": "root",            # user MySQL
    "DB_PASSWORD": "",            # password MySQL (kosongkan kalau tidak ada)
    "DB_NAME": "study_share_py",  # database (dibuat otomatis kalau belum ada)
}

for _key in list(CONFIG):
    if os.environ.get(_key):
        CONFIG[_key] = os.environ[_key]
CONFIG["PORT"] = int(CONFIG["PORT"])
CONFIG["DB_PORT"] = int(CONFIG["DB_PORT"])
CONFIG["DB_NAME"] = "".join(c for c in str(CONFIG["DB_NAME"]) if c.isalnum() or c == "_") or "study_share"

CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_pool = None


# ============================= DATABASE =============================
def init_db():
    """Buat database + tabel kalau belum ada, lalu siapkan connection pool."""
    global _pool

    # 1. koneksi tanpa database dulu -> buat database kalau belum ada
    conn = mysql.connector.connect(
        host=CONFIG["DB_HOST"], port=CONFIG["DB_PORT"],
        user=CONFIG["DB_USER"], password=CONFIG["DB_PASSWORD"],
        charset="utf8mb4", use_unicode=True,
    )
    cur = conn.cursor()
    cur.execute(
        f"CREATE DATABASE IF NOT EXISTS `{CONFIG['DB_NAME']}` "
        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
    )
    conn.commit()
    cur.close()
    conn.close()

    # 2. connection pool ke database tsb
    _pool = pooling.MySQLConnectionPool(
        pool_name="study_share_pool", pool_size=10,
        host=CONFIG["DB_HOST"], port=CONFIG["DB_PORT"],
        user=CONFIG["DB_USER"], password=CONFIG["DB_PASSWORD"],
        database=CONFIG["DB_NAME"], charset="utf8mb4", use_unicode=True,
    )

    # 3. buat tabel-tabel
    conn = _pool.get_connection()
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS rooms (
        id INT AUTO_INCREMENT PRIMARY KEY,
        code VARCHAR(12) NOT NULL UNIQUE,
        name VARCHAR(80) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) CHARACTER SET utf8mb4""")
    cur.execute("""CREATE TABLE IF NOT EXISTS notes (
        id INT AUTO_INCREMENT PRIMARY KEY,
        room_id INT NOT NULL,
        title VARCHAR(150) NOT NULL,
        subject VARCHAR(50) NOT NULL DEFAULT 'Umum',
        content TEXT NOT NULL,
        author VARCHAR(40) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        INDEX idx_room (room_id),
        FOREIGN KEY (room_id) REFERENCES rooms(id) ON DELETE CASCADE
    ) CHARACTER SET utf8mb4""")
    cur.execute("""CREATE TABLE IF NOT EXISTS comments (
        id INT AUTO_INCREMENT PRIMARY KEY,
        note_id INT NOT NULL,
        author VARCHAR(40) NOT NULL,
        content VARCHAR(500) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_note (note_id),
        FOREIGN KEY (note_id) REFERENCES notes(id) ON DELETE CASCADE
    ) CHARACTER SET utf8mb4""")
    conn.commit()
    cur.close()
    conn.close()
    print('Database "%s" siap dipakai' % CONFIG["DB_NAME"])


def db():
    return _pool.get_connection()


def _clean_row(row):
    out = {}
    for key, val in row.items():
        out[key] = val.isoformat() if isinstance(val, (datetime.datetime, datetime.date)) else val
    return out


def fetch_all(sql, params=()):
    conn = db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        return [_clean_row(r) for r in cur.fetchall()]
    finally:
        cur.close()
        conn.close()


def fetch_one(sql, params=()):
    conn = db()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        row = cur.fetchone()
        return _clean_row(row) if row else None
    finally:
        cur.close()
        conn.close()


def execute(sql, params=()):
    conn = db()
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid, cur.rowcount
    finally:
        cur.close()
        conn.close()


# ============================== HELPERS ==============================
def clean(value, maxlen):
    return str(value if value is not None else "").strip()[:maxlen]


def norm_code(code):
    return "".join(ch for ch in str(code or "").upper() if ch.isalnum())


def to_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def random_code():
    return "".join(random.choice(CHARS) for _ in range(6))


def body():
    return request.get_json(silent=True) or {}


def get_room(code):
    return fetch_one("SELECT * FROM rooms WHERE code = %s", (norm_code(code),))


def get_note_in_room(note_id, code):
    note_id = to_int(note_id)
    room = get_room(code)
    if not room or not note_id:
        return None
    return fetch_one("SELECT * FROM notes WHERE id = %s AND room_id = %s", (note_id, room["id"]))


# ============================== ROUTES ==============================
@app.route("/")
def index():
    return Response(HTML, mimetype="text/html")


@app.route("/api/rooms", methods=["POST"])
def create_room():
    name = clean(body().get("name"), 80)
    if not name:
        return jsonify(error="Nama ruang wajib diisi"), 400
    for _ in range(10):
        code = random_code()
        try:
            execute("INSERT INTO rooms (code, name) VALUES (%s, %s)", (code, name))
            return jsonify(code=code, name=name), 201
        except mysql.connector.IntegrityError:
            continue
    return jsonify(error="Gagal membuat kode ruang, coba lagi"), 500


@app.route("/api/rooms/<code>")
def api_get_room(code):
    room = get_room(code)
    if not room:
        return jsonify(error="Kode ruang tidak ditemukan"), 404
    return jsonify(code=room["code"], name=room["name"], created_at=room["created_at"])


@app.route("/api/rooms/<code>/notes")
def api_list_notes(code):
    room = get_room(code)
    if not room:
        return jsonify(error="Kode ruang tidak ditemukan"), 404
    rows = fetch_all(
        """SELECT n.*,
                  (SELECT COUNT(*) FROM comments c WHERE c.note_id = n.id) AS comment_count
           FROM notes n WHERE n.room_id = %s ORDER BY n.created_at DESC""",
        (room["id"],),
    )
    return jsonify(rows)


@app.route("/api/rooms/<code>/notes", methods=["POST"])
def api_add_note(code):
    room = get_room(code)
    if not room:
        return jsonify(error="Kode ruang tidak ditemukan"), 404
    data = body()
    title = clean(data.get("title"), 150)
    subject = clean(data.get("subject"), 50) or "Umum"
    content = clean(data.get("content"), 20000)
    author = clean(data.get("author"), 40)
    if not (title and content and author):
        return jsonify(error="Judul, isi, dan nama wajib diisi"), 400
    new_id, _ = execute(
        "INSERT INTO notes (room_id, title, subject, content, author) VALUES (%s, %s, %s, %s, %s)",
        (room["id"], title, subject, content, author),
    )
    return jsonify(id=new_id), 201


@app.route("/api/notes/<note_id>")
def api_read_note(note_id):
    note = get_note_in_room(note_id, request.headers.get("x-room-code"))
    if not note:
        return jsonify(error="Catatan tidak ditemukan"), 404
    note["comments"] = fetch_all(
        "SELECT * FROM comments WHERE note_id = %s ORDER BY created_at ASC",
        (note["id"],),
    )
    return jsonify(note)


@app.route("/api/notes/<note_id>", methods=["PUT"])
def api_update_note(note_id):
    note = get_note_in_room(note_id, request.headers.get("x-room-code"))
    if not note:
        return jsonify(error="Catatan tidak ditemukan"), 404
    data = body()
    title = clean(data.get("title"), 150)
    subject = clean(data.get("subject"), 50) or "Umum"
    content = clean(data.get("content"), 20000)
    if not (title and content):
        return jsonify(error="Judul dan isi wajib diisi"), 400
    execute(
        "UPDATE notes SET title = %s, subject = %s, content = %s WHERE id = %s",
        (title, subject, content, note["id"]),
    )
    return jsonify(ok=True)


@app.route("/api/notes/<note_id>", methods=["DELETE"])
def api_delete_note(note_id):
    note = get_note_in_room(note_id, request.headers.get("x-room-code"))
    if not note:
        return jsonify(error="Catatan tidak ditemukan"), 404
    execute("DELETE FROM notes WHERE id = %s", (note["id"],))
    return jsonify(ok=True)


@app.route("/api/notes/<note_id>/comments", methods=["POST"])
def api_add_comment(note_id):
    note = get_note_in_room(note_id, request.headers.get("x-room-code"))
    if not note:
        return jsonify(error="Catatan tidak ditemukan"), 404
    data = body()
    author = clean(data.get("author"), 40)
    content = clean(data.get("content"), 500)
    if not (author and content):
        return jsonify(error="Nama dan komentar wajib diisi"), 400
    new_id, _ = execute(
        "INSERT INTO comments (note_id, author, content) VALUES (%s, %s, %s)",
        (note["id"], author, content),
    )
    return jsonify(id=new_id), 201


@app.route("/api/comments/<comment_id>", methods=["DELETE"])
def api_delete_comment(comment_id):
    cid = to_int(comment_id)
    room = get_room(request.headers.get("x-room-code"))
    if not room or not cid:
        return jsonify(error="Ruang tidak ditemukan"), 404
    _, affected = execute(
        """DELETE c FROM comments c
           JOIN notes n ON n.id = c.note_id
           WHERE c.id = %s AND n.room_id = %s""",
        (cid, room["id"]),
    )
    if not affected:
        return jsonify(error="Komentar tidak ditemukan"), 404
    return jsonify(ok=True)


@app.errorhandler(Exception)
def handle_error(err):
    if isinstance(err, HTTPException):
        return err
    app.logger.exception(err)
    return jsonify(error="Server error, coba lagi nanti"), 500


# =========================== TAMPILAN WEB ===========================
# HTML + CSS + JS sudah tertanam lengkap di dalam file ini (siap jalan).
HTML = r"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Study Share 🦉</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link href="https://fonts.googleapis.com/css2?family=Baloo+2:wght@500;700;800&family=Nunito:wght@400;600;700;800&display=swap" rel="stylesheet" />
<style>
:root {
  --cream: #fff4e0;
  --cream-2: #ffe9c7;
  --orange: #ff8a3d;
  --orange-d: #f0701c;
  --purple: #7c4dff;
  --purple-d: #5b34d6;
  --purple-l: #ece4ff;
  --ink: #2f2147;
  --white: #fffdf9;
  --radius: 18px;
  --shadow: 4px 4px 0 var(--ink);
}

* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { height: 100%; }
body {
  font-family: 'Nunito', system-ui, sans-serif;
  color: var(--ink);
  background-color: var(--cream);
  background-image: radial-gradient(var(--cream-2) 2px, transparent 2px);
  background-size: 26px 26px;
}
h1, h2, h3, .brand { font-family: 'Baloo 2', 'Nunito', sans-serif; }
.hidden { display: none !important; }
button { font-family: inherit; cursor: pointer; }
input, textarea, select { font-family: inherit; font-size: 1rem; color: var(--ink); }

/* ---------- tombol & input ---------- */
.btn {
  border: 2px solid var(--ink);
  background: var(--white);
  color: var(--ink);
  padding: 9px 16px;
  border-radius: 14px;
  font-weight: 800;
  box-shadow: 3px 3px 0 var(--ink);
  transition: transform .1s, box-shadow .1s;
}
.btn:hover { transform: translate(-1px, -1px); box-shadow: 4px 4px 0 var(--ink); }
.btn:active { transform: translate(3px, 3px); box-shadow: 0 0 0 var(--ink); }
.btn.primary { background: var(--orange); }
.btn.purple { background: var(--purple); color: #fff; }
.btn.danger { background: #ffd3d3; }
.btn.big { width: 100%; padding: 13px; font-size: 1.05rem; }
.btn.small { padding: 5px 12px; font-size: .85rem; box-shadow: 2px 2px 0 var(--ink); }

input, textarea, select {
  width: 100%;
  border: 2px solid var(--ink);
  background: var(--white);
  border-radius: 12px;
  padding: 10px 12px;
  outline: none;
}
input:focus, textarea:focus { box-shadow: 0 0 0 4px var(--purple-l); border-color: var(--purple); }
textarea { resize: vertical; min-height: 160px; line-height: 1.5; }
label { display: block; font-weight: 800; font-size: .9rem; margin-bottom: 12px; }
label input, label textarea { margin-top: 5px; font-weight: 600; }
.error { color: #d12b2b; font-weight: 800; margin-top: 10px; min-height: 1.2em; text-align: center; }

/* ---------- gerbang ---------- */
.gate { min-height: 100%; display: grid; place-items: center; padding: 20px; }
.gate-card {
  width: 100%; max-width: 440px;
  background: var(--white);
  border: 3px solid var(--ink);
  border-radius: 28px;
  box-shadow: 8px 8px 0 var(--purple);
  padding: 30px 26px;
  text-align: center;
}
.owl { font-size: 4rem; display: inline-block; animation: wiggle 2.4s ease-in-out infinite; }
@keyframes wiggle { 0%,100% { transform: rotate(-6deg); } 50% { transform: rotate(6deg) translateY(-4px); } }
.gate h1 { font-size: 2.4rem; line-height: 1; color: var(--purple); }
.tagline { margin: 8px 0 18px; font-weight: 600; opacity: .8; }
.tabs { display: flex; gap: 8px; margin-bottom: 18px; background: var(--cream-2); padding: 5px; border-radius: 16px; border: 2px solid var(--ink); }
.tab { flex: 1; border: 0; background: transparent; padding: 9px; border-radius: 11px; font-weight: 800; color: var(--ink); }
.tab.active { background: var(--purple); color: #fff; }
.form { text-align: left; }
.code-input { text-transform: uppercase; letter-spacing: 4px; font-weight: 800; text-align: center; font-size: 1.2rem; }

/* ---------- layout aplikasi ---------- */
.app { display: flex; min-height: 100vh; }
.sidebar {
  width: 250px; flex-shrink: 0;
  background: var(--purple);
  color: #fff;
  padding: 22px 16px;
  display: flex; flex-direction: column; gap: 20px;
  position: sticky; top: 0; height: 100vh;
  border-right: 3px solid var(--ink);
}
.brand { display: flex; align-items: center; gap: 10px; font-size: 1.5rem; font-weight: 800; line-height: .95; }
.brand-owl { font-size: 2.2rem; background: var(--cream); border: 2px solid var(--ink); border-radius: 50%; width: 54px; height: 54px; display: grid; place-items: center; box-shadow: 3px 3px 0 var(--ink); }

.room-card { background: var(--cream); color: var(--ink); border: 2px solid var(--ink); border-radius: var(--radius); padding: 12px; box-shadow: 3px 3px 0 var(--ink); }
.room-card small { display: block; opacity: .6; font-weight: 700; }
.room-card strong { display: block; font-family: 'Baloo 2'; font-size: 1.1rem; margin-bottom: 6px; word-break: break-word; }
.code-chip { width: 100%; border: 2px dashed var(--ink); background: var(--orange); border-radius: 10px; padding: 6px; font-weight: 800; letter-spacing: 3px; color: var(--ink); }

.nav { display: flex; flex-direction: column; gap: 8px; }
.nav-item {
  display: flex; align-items: center; gap: 12px;
  background: transparent; border: 2px solid transparent; color: #fff;
  padding: 11px 14px; border-radius: 14px; font-weight: 800; font-size: 1rem; text-align: left;
}
.nav-item em { font-style: normal; }
.nav-item:hover { background: rgba(255,255,255,.15); }
.nav-item.active { background: var(--orange); color: var(--ink); border-color: var(--ink); box-shadow: 3px 3px 0 var(--ink); }

.me { margin-top: auto; display: flex; align-items: center; gap: 10px; background: rgba(255,255,255,.14); padding: 10px; border-radius: 16px; }
.me small { display: block; opacity: .75; font-size: .75rem; }
.me strong { display: block; max-width: 100px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.avatar { width: 40px; height: 40px; border-radius: 50%; background: var(--orange); color: var(--ink); border: 2px solid var(--ink); display: grid; place-items: center; font-weight: 800; font-family: 'Baloo 2'; flex-shrink: 0; }
.icon-btn { margin-left: auto; background: transparent; border: 0; color: #fff; font-size: 1.4rem; }

.main { flex: 1; min-width: 0; padding: 24px 28px 40px; }
.topbar { display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap; margin-bottom: 22px; }
.topbar h2 { font-size: 2rem; color: var(--purple-d); }
.search { display: flex; align-items: center; gap: 8px; background: var(--white); border: 2px solid var(--ink); border-radius: 999px; padding: 4px 14px; box-shadow: 3px 3px 0 var(--ink); min-width: 240px; }
.search input { border: 0; box-shadow: none !important; background: transparent; padding: 7px 0; }

/* ---------- beranda ---------- */
.hero {
  background: linear-gradient(120deg, var(--orange), #ffb26b);
  border: 3px solid var(--ink); border-radius: 24px; box-shadow: var(--shadow);
  padding: 22px 24px; display: flex; align-items: center; gap: 18px; margin-bottom: 22px;
}
.hero .big { font-size: 3.4rem; animation: wiggle 3s ease-in-out infinite; }
.hero h3 { font-size: 1.6rem; line-height: 1.1; }
.hero p { font-weight: 700; margin-top: 4px; }
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 16px; margin-bottom: 26px; }
.stat { background: var(--white); border: 3px solid var(--ink); border-radius: var(--radius); padding: 14px 16px; box-shadow: var(--shadow); }
.stat:nth-child(1) { background: var(--purple-l); }
.stat:nth-child(2) { background: #ffe0c7; }
.stat:nth-child(3) { background: #fff0b8; }
.stat .ico { font-size: 1.6rem; }
.stat b { display: block; font-family: 'Baloo 2'; font-size: 2.2rem; line-height: 1.1; }
.stat span { font-weight: 700; opacity: .75; }
.section-title { display: flex; align-items: center; justify-content: space-between; margin: 0 0 14px; }
.section-title h3 { font-size: 1.4rem; color: var(--purple-d); }

/* ---------- kartu catatan ---------- */
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 18px; }
.note {
  background: var(--white); border: 3px solid var(--ink); border-radius: 20px; box-shadow: var(--shadow);
  padding: 16px; cursor: pointer; display: flex; flex-direction: column; gap: 8px;
  transition: transform .12s, box-shadow .12s;
}
.note:hover { transform: translate(-2px, -3px) rotate(-.4deg); box-shadow: 7px 7px 0 var(--ink); }
.note h4 { font-family: 'Baloo 2'; font-size: 1.2rem; line-height: 1.15; word-break: break-word; }
.note p { font-weight: 600; opacity: .8; font-size: .92rem; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; white-space: pre-wrap; }
.note .meta { margin-top: auto; display: flex; justify-content: space-between; align-items: center; font-size: .82rem; font-weight: 700; opacity: .85; padding-top: 6px; }
.chip { align-self: flex-start; border: 2px solid var(--ink); border-radius: 999px; padding: 2px 11px; font-size: .78rem; font-weight: 800; }
.filters { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 18px; }
.filter { border: 2px solid var(--ink); background: var(--white); border-radius: 999px; padding: 4px 14px; font-weight: 800; font-size: .88rem; color: var(--ink); }
.filter.active { background: var(--purple); color: #fff; }

.empty { text-align: center; padding: 40px 16px; background: var(--white); border: 3px dashed var(--ink); border-radius: 24px; }
.empty .big { font-size: 3.4rem; }
.empty h3 { font-size: 1.4rem; margin: 6px 0; }
.empty p { font-weight: 600; margin-bottom: 14px; opacity: .8; }

/* ---------- info ruang ---------- */
.panel { background: var(--white); border: 3px solid var(--ink); border-radius: 22px; box-shadow: var(--shadow); padding: 24px; max-width: 520px; text-align: center; }
.panel .bigcode { font-family: 'Baloo 2'; font-size: 3rem; letter-spacing: 8px; color: var(--purple); margin: 6px 0 12px; }
.panel p { font-weight: 600; margin-bottom: 14px; }

/* ---------- modal ---------- */
.modal { position: fixed; inset: 0; background: rgba(47,33,71,.55); display: grid; place-items: center; padding: 16px; z-index: 50; overflow-y: auto; }
.modal-box { background: var(--cream); border: 3px solid var(--ink); border-radius: 24px; box-shadow: 8px 8px 0 var(--orange); width: 100%; max-width: 640px; max-height: 92vh; overflow-y: auto; padding: 24px; animation: pop .18s ease-out; }
@keyframes pop { from { transform: scale(.92); opacity: 0; } to { transform: none; opacity: 1; } }
.modal-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; margin-bottom: 10px; }
.modal-head h3 { font-size: 1.7rem; line-height: 1.1; word-break: break-word; }
.close { border: 2px solid var(--ink); background: var(--white); width: 36px; height: 36px; border-radius: 50%; font-weight: 800; flex-shrink: 0; }
.note-body { background: var(--white); border: 2px solid var(--ink); border-radius: 16px; padding: 14px; margin: 14px 0; white-space: pre-wrap; word-break: break-word; font-weight: 600; line-height: 1.55; }
.actions { display: flex; gap: 10px; flex-wrap: wrap; }
.comments h4 { font-family: 'Baloo 2'; font-size: 1.2rem; margin: 18px 0 8px; color: var(--purple-d); }
.comment { background: var(--purple-l); border: 2px solid var(--ink); border-radius: 14px; padding: 8px 12px; margin-bottom: 8px; position: relative; }
.comment b { font-size: .88rem; }
.comment small { opacity: .65; margin-left: 6px; font-weight: 700; }
.comment p { font-weight: 600; margin-top: 2px; word-break: break-word; }
.comment .del { position: absolute; top: 6px; right: 8px; border: 0; background: transparent; opacity: .55; font-size: .95rem; }
.comment .del:hover { opacity: 1; }
.comment-form { display: flex; gap: 8px; margin-top: 10px; }

/* ---------- toast ---------- */
.toast { position: fixed; bottom: 24px; left: 50%; transform: translate(-50%, 90px); background: var(--ink); color: #fff; padding: 11px 22px; border-radius: 999px; font-weight: 800; transition: transform .25s; z-index: 99; box-shadow: 0 6px 0 rgba(0,0,0,.2); }
.toast.show { transform: translate(-50%, 0); }

/* ---------- HP / tablet ---------- */
@media (max-width: 800px) {
  .app { flex-direction: column; }
  .sidebar { position: fixed; bottom: 0; top: auto; left: 0; right: 0; width: 100%; height: auto; flex-direction: row; padding: 8px 10px; border-right: 0; border-top: 3px solid var(--ink); z-index: 40; gap: 0; }
  .brand, .room-card, .me { display: none; }
  .nav { flex-direction: row; width: 100%; justify-content: space-around; }
  .nav-item { flex-direction: column; gap: 0; padding: 6px 10px; font-size: .7rem; text-align: center; }
  .nav-item span { font-size: 1.4rem; }
  .main { padding: 16px 14px 100px; }
  .topbar h2 { font-size: 1.6rem; }
  .search { min-width: 0; width: 100%; }
  .hero { flex-direction: column; text-align: center; }
  .comment-form { flex-direction: column; }
}

</style>
</head>
<body>

<section id="gate" class="gate">
  <div class="gate-card">
    <div class="owl">🦉</div>
    <h1>Study Share</h1>
    <p class="tagline">Tempat bagi-bagi catatan sekelas, biar nggak ada yang ketinggalan materi ✨</p>
    <div class="tabs">
      <button class="tab active" data-tab="join">Gabung Ruang</button>
      <button class="tab" data-tab="create">Buat Ruang</button>
    </div>
    <form id="joinForm" class="form">
      <label>Nama panggilanmu
        <input name="name" maxlength="40" placeholder="cth: Dinda" required />
      </label>
      <label>Kode ruang
        <input name="code" maxlength="12" placeholder="cth: K7M2PQ" class="code-input" required />
      </label>
      <button class="btn primary big" type="submit">Masuk Ruang 🚪</button>
    </form>
    <form id="createForm" class="form hidden">
      <label>Nama panggilanmu
        <input name="name" maxlength="40" placeholder="cth: Dinda" required />
      </label>
      <label>Nama ruang / kelas
        <input name="room" maxlength="80" placeholder="cth: XII IPA 2" required />
      </label>
      <button class="btn primary big" type="submit">Buat &amp; Dapatkan Kode 🎉</button>
    </form>
    <p id="gateError" class="error"></p>
  </div>
</section>

<div id="app" class="app hidden">
  <aside class="sidebar">
    <div class="brand"><span class="brand-owl">🦉</span><span>Study<br />Share</span></div>
    <div class="room-card">
      <small>Ruang</small>
      <strong id="roomName">-</strong>
      <button id="copyCode" class="code-chip" title="Klik untuk salin kode">
        <span id="roomCode">------</span> 📋
      </button>
    </div>
    <nav class="nav">
      <button class="nav-item active" data-view="home"><span>🏠</span><em>Beranda</em></button>
      <button class="nav-item" data-view="notes"><span>📚</span><em>Semua Catatan</em></button>
      <button class="nav-item" id="navNew"><span>✏️</span><em>Tulis Catatan</em></button>
      <button class="nav-item" data-view="room"><span>🔑</span><em>Info Ruang</em></button>
    </nav>
    <div class="me">
      <div class="avatar" id="meAvatar">?</div>
      <div><small>Masuk sebagai</small><strong id="meName">-</strong></div>
      <button id="logout" class="icon-btn" title="Keluar ruang">⎋</button>
    </div>
  </aside>
  <main class="main">
    <header class="topbar">
      <h2 id="viewTitle">Beranda</h2>
      <div class="search" id="searchBox">
        <span>🔍</span>
        <input id="search" placeholder="Cari catatan..." />
      </div>
    </header>
    <div id="view" class="view"></div>
  </main>
</div>

<div id="modal" class="modal hidden">
  <div class="modal-box" id="modalBox"></div>
</div>
<div id="toast" class="toast"></div>

<script>
/* ===== Study Share – frontend (versi Python/Flask) ===== */
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

const state = {
  code: localStorage.getItem('ss_code') || '',
  name: localStorage.getItem('ss_name') || '',
  roomName: localStorage.getItem('ss_room') || '',
  notes: [],
  view: 'home',
  q: '',
  subject: '',
};

const COLORS = ['#ffd6a8', '#d9c8ff', '#fff0a8', '#c8f0d8', '#ffc8d9', '#c8e4ff'];
const colorFor = (s) => {
  let h = 0;
  for (const c of s) h = (h * 31 + c.charCodeAt(0)) >>> 0;
  return COLORS[h % COLORS.length];
};

/* ---------- util ---------- */
const esc = (v) =>
  String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function timeAgo(d) {
  const s = Math.floor((Date.now() - new Date(d).getTime()) / 1000);
  if (s < 60) return 'baru saja';
  if (s < 3600) return Math.floor(s / 60) + ' menit lalu';
  if (s < 86400) return Math.floor(s / 3600) + ' jam lalu';
  if (s < 86400 * 7) return Math.floor(s / 86400) + ' hari lalu';
  return new Date(d).toLocaleDateString('id-ID', { day: 'numeric', month: 'short', year: 'numeric' });
}

let toastTimer;
function toast(msg) {
  const t = $('#toast');
  t.textContent = msg;
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), 2200);
}

async function api(path, { method = 'GET', body } = {}) {
  const res = await fetch('/api' + path, {
    method,
    headers: { 'Content-Type': 'application/json', 'x-room-code': state.code },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || 'Terjadi kesalahan');
  return data;
}

/* ---------- gerbang ---------- */
$$('.tab').forEach((t) =>
  t.addEventListener('click', () => {
    $$('.tab').forEach((x) => x.classList.toggle('active', x === t));
    $('#joinForm').classList.toggle('hidden', t.dataset.tab !== 'join');
    $('#createForm').classList.toggle('hidden', t.dataset.tab !== 'create');
    $('#gateError').textContent = '';
  })
);

$('#joinForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  try {
    const code = String(f.get('code')).trim().toUpperCase();
    const room = await api('/rooms/' + encodeURIComponent(code));
    enter(room.code, room.name, String(f.get('name')).trim());
  } catch (err) {
    $('#gateError').textContent = err.message;
  }
});

$('#createForm').addEventListener('submit', async (e) => {
  e.preventDefault();
  const f = new FormData(e.target);
  try {
    const room = await api('/rooms', { method: 'POST', body: { name: f.get('room') } });
    enter(room.code, room.name, String(f.get('name')).trim());
    toast('Ruang dibuat! Bagikan kodenya ke teman 🎉');
    setView('room');
  } catch (err) {
    $('#gateError').textContent = err.message;
  }
});

function enter(code, roomName, name) {
  state.code = code;
  state.roomName = roomName;
  state.name = name;
  localStorage.setItem('ss_code', code);
  localStorage.setItem('ss_room', roomName);
  localStorage.setItem('ss_name', name);
  $('#gate').classList.add('hidden');
  $('#app').classList.remove('hidden');
  $('#roomName').textContent = roomName;
  $('#roomCode').textContent = code;
  $('#meName').textContent = name;
  $('#meAvatar').textContent = name.charAt(0).toUpperCase();
  setView('home');
  loadNotes();
}

function leave() {
  if (!confirm('Keluar dari ruang ini? Catatan tetap aman, kamu bisa masuk lagi pakai kode.')) return;
  ['ss_code', 'ss_room', 'ss_name'].forEach((k) => localStorage.removeItem(k));
  location.reload();
}

/* ---------- data ---------- */
async function loadNotes(silent = true) {
  try {
    state.notes = await api(`/rooms/${state.code}/notes`);
    render();
  } catch (err) {
    if (!silent) toast(err.message);
  }
}
// segarkan otomatis supaya perangkat lain ikut update
setInterval(() => {
  if (state.code && $('#modal').classList.contains('hidden') && document.visibilityState === 'visible') loadNotes();
}, 15000);

/* ---------- navigasi ---------- */
function setView(v) {
  state.view = v;
  $$('.nav-item[data-view]').forEach((b) => b.classList.toggle('active', b.dataset.view === v));
  render();
}
$$('.nav-item[data-view]').forEach((b) => b.addEventListener('click', () => setView(b.dataset.view)));
$('#navNew').addEventListener('click', () => openForm());
$('#logout').addEventListener('click', leave);
$('#copyCode').addEventListener('click', copyCode);
$('#search').addEventListener('input', (e) => {
  state.q = e.target.value.trim().toLowerCase();
  if (state.view !== 'notes') setView('notes');
  else render();
});

function copyCode() {
  const done = () => toast('Kode ' + state.code + ' disalin ✅');
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(state.code).then(done);
  else {
    const t = document.createElement('textarea');
    t.value = state.code;
    document.body.appendChild(t);
    t.select();
    document.execCommand('copy');
    t.remove();
    done();
  }
}

/* ---------- render ---------- */
const TITLES = { home: 'Beranda', notes: 'Semua Catatan', room: 'Info Ruang' };

function render() {
  $('#viewTitle').textContent = TITLES[state.view] || '';
  $('#searchBox').style.visibility = state.view === 'room' ? 'hidden' : 'visible';
  const el = $('#view');
  if (state.view === 'home') el.innerHTML = homeHTML();
  else if (state.view === 'notes') el.innerHTML = notesHTML();
  else el.innerHTML = roomHTML();
  bindView();
}

function noteCard(n) {
  return `
    <article class="note" data-id="${n.id}">
      <span class="chip" style="background:${colorFor(n.subject)}">${esc(n.subject)}</span>
      <h4>${esc(n.title)}</h4>
      <p>${esc(n.content)}</p>
      <div class="meta"><span>👤 ${esc(n.author)} · ${timeAgo(n.created_at)}</span><span>💬 ${n.comment_count}</span></div>
    </article>`;
}

function emptyHTML() {
  return `
    <div class="empty">
      <div class="big">📭</div>
      <h3>Belum ada catatan nih</h3>
      <p>Jadi yang pertama bagi catatan ke teman sekelas yuk!</p>
      <button class="btn primary" data-act="new">✏️ Tulis Catatan</button>
    </div>`;
}

function homeHTML() {
  const notes = state.notes;
  const people = new Set(notes.map((n) => n.author.toLowerCase())).size;
  const comments = notes.reduce((a, n) => a + Number(n.comment_count), 0);
  const recent = notes.slice(0, 6);
  return `
    <div class="hero">
      <div class="big">🦉</div>
      <div>
        <h3>Halo, ${esc(state.name)}!</h3>
        <p>Yuk belajar bareng di ruang <b>${esc(state.roomName)}</b> ✨</p>
      </div>
      <button class="btn" data-act="new" style="margin-left:auto">✏️ Tulis Catatan</button>
    </div>
    <div class="stats">
      <div class="stat"><div class="ico">📚</div><b>${notes.length}</b><span>Catatan</span></div>
      <div class="stat"><div class="ico">🧑‍🎓</div><b>${people}</b><span>Kontributor</span></div>
      <div class="stat"><div class="ico">💬</div><b>${comments}</b><span>Komentar</span></div>
    </div>
    <div class="section-title"><h3>🔥 Catatan Terbaru</h3>
      ${notes.length > 6 ? '<button class="btn small" data-act="all">Lihat semua</button>' : ''}</div>
    ${recent.length ? `<div class="grid">${recent.map(noteCard).join('')}</div>` : emptyHTML()}`;
}

function notesHTML() {
  const subjects = [...new Set(state.notes.map((n) => n.subject))];
  let list = state.notes;
  if (state.subject) list = list.filter((n) => n.subject === state.subject);
  if (state.q)
    list = list.filter((n) => (n.title + ' ' + n.content + ' ' + n.author + ' ' + n.subject).toLowerCase().includes(state.q));
  const filters = subjects.length
    ? `<div class="filters">
        <button class="filter ${state.subject ? '' : 'active'}" data-subject="">Semua</button>
        ${subjects.map((s) => `<button class="filter ${state.subject === s ? 'active' : ''}" data-subject="${esc(s)}">${esc(s)}</button>`).join('')}
      </div>`
    : '';
  let body;
  if (!state.notes.length) body = emptyHTML();
  else if (!list.length)
    body = `<div class="empty"><div class="big">🔎</div><h3>Nggak ketemu</h3><p>Coba kata kunci lain ya.</p></div>`;
  else body = `<div class="grid">${list.map(noteCard).join('')}</div>`;
  return filters + body;
}

function roomHTML() {
  return `
    <div class="panel">
      <div style="font-size:3rem">🔑</div>
      <h3 style="font-size:1.5rem">${esc(state.roomName)}</h3>
      <p>Bagikan kode ini ke teman sekelasmu supaya mereka bisa gabung ke ruang ini:</p>
      <div class="bigcode">${esc(state.code)}</div>
      <div class="actions" style="justify-content:center">
        <button class="btn primary" data-act="copy">📋 Salin Kode</button>
        <button class="btn danger" data-act="leave">⎋ Keluar Ruang</button>
      </div>
    </div>`;
}

function bindView() {
  $$('#view .note').forEach((c) => c.addEventListener('click', () => openNote(c.dataset.id)));
  $$('#view [data-subject]').forEach((b) =>
    b.addEventListener('click', () => {
      state.subject = b.dataset.subject;
      render();
    })
  );
  $$('#view [data-act]').forEach((b) =>
    b.addEventListener('click', () => {
      const a = b.dataset.act;
      if (a === 'new') openForm();
      else if (a === 'all') setView('notes');
      else if (a === 'copy') copyCode();
      else if (a === 'leave') leave();
    })
  );
}

/* ---------- modal ---------- */
function showModal(html) {
  $('#modalBox').innerHTML = html;
  $('#modal').classList.remove('hidden');
  const close = $('#modalBox .close');
  if (close) close.addEventListener('click', closeModal);
}
function closeModal() {
  $('#modal').classList.add('hidden');
  $('#modalBox').innerHTML = '';
}
$('#modal').addEventListener('mousedown', (e) => {
  if (e.target.id === 'modal') closeModal();
});
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape') closeModal();
});

/* form tulis / edit */
function openForm(note) {
  const editing = !!note;
  const subjects = [...new Set(state.notes.map((n) => n.subject))];
  showModal(`
    <div class="modal-head"><h3>${editing ? '✏️ Edit Catatan' : '📝 Catatan Baru'}</h3><button class="close">✕</button></div>
    <form id="noteForm">
      <label>Judul
        <input name="title" maxlength="150" placeholder="cth: Rangkuman Bab Termokimia" value="${esc(note?.title || '')}" required />
      </label>
      <label>Mata pelajaran
        <input name="subject" list="subjList" maxlength="50" placeholder="cth: Kimia" value="${esc(note?.subject || '')}" />
        <datalist id="subjList">${subjects.map((s) => `<option value="${esc(s)}">`).join('')}</datalist>
      </label>
      <label>Isi catatan
        <textarea name="content" placeholder="Tulis ringkasan, rumus, atau tips belajarmu di sini..." required>${esc(note?.content || '')}</textarea>
      </label>
      <button class="btn primary big" type="submit">${editing ? 'Simpan Perubahan 💾' : 'Bagikan Catatan 🚀'}</button>
    </form>`);
  $('#noteForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.target));
    try {
      if (editing) {
        await api('/notes/' + note.id, { method: 'PUT', body: f });
        toast('Catatan diperbarui ✅');
        await loadNotes();
        openNote(note.id);
      } else {
        await api(`/rooms/${state.code}/notes`, { method: 'POST', body: { ...f, author: state.name } });
        toast('Catatan dibagikan 🎉');
        closeModal();
        await loadNotes();
      }
    } catch (err) {
      toast(err.message);
    }
  });
}

/* baca catatan + komentar */
async function openNote(id) {
  let n;
  try {
    n = await api('/notes/' + id);
  } catch (err) {
    toast(err.message);
    return loadNotes();
  }
  const edited = new Date(n.updated_at) - new Date(n.created_at) > 1500;
  showModal(`
    <div class="modal-head">
      <div>
        <span class="chip" style="background:${colorFor(n.subject)}">${esc(n.subject)}</span>
        <h3 style="margin-top:6px">${esc(n.title)}</h3>
        <small style="font-weight:700;opacity:.75">👤 ${esc(n.author)} · ${timeAgo(n.created_at)}${edited ? ' · diedit' : ''}</small>
      </div>
      <button class="close">✕</button>
    </div>
    <div class="note-body">${esc(n.content)}</div>
    <div class="actions">
      <button class="btn small purple" id="editBtn">✏️ Edit</button>
      <button class="btn small danger" id="delBtn">🗑️ Hapus</button>
    </div>
    <div class="comments">
      <h4>💬 Komentar (${n.comments.length})</h4>
      <div id="commentList">
        ${
          n.comments.length
            ? n.comments
                .map(
                  (c) => `
          <div class="comment">
            <b>${esc(c.author)}</b><small>${timeAgo(c.created_at)}</small>
            <button class="del" data-cid="${c.id}" title="Hapus komentar">✕</button>
            <p>${esc(c.content)}</p>
          </div>`
                )
                .join('')
            : '<p style="font-weight:600;opacity:.7">Belum ada komentar. Yuk kasih semangat atau tanya sesuatu!</p>'
        }
      </div>
      <form class="comment-form" id="commentForm">
        <input name="content" maxlength="500" placeholder="Tulis komentar sebagai ${esc(state.name)}..." required />
        <button class="btn primary" type="submit">Kirim</button>
      </form>
    </div>`);

  $('#editBtn').addEventListener('click', () => openForm(n));
  $('#delBtn').addEventListener('click', async () => {
    if (!confirm('Hapus catatan ini beserta komentarnya?')) return;
    try {
      await api('/notes/' + n.id, { method: 'DELETE' });
      toast('Catatan dihapus 🗑️');
      closeModal();
      loadNotes();
    } catch (err) {
      toast(err.message);
    }
  });
  $('#commentForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const content = new FormData(e.target).get('content');
    try {
      await api(`/notes/${n.id}/comments`, { method: 'POST', body: { author: state.name, content } });
      await loadNotes();
      openNote(n.id);
    } catch (err) {
      toast(err.message);
    }
  });
  $$('.comment .del').forEach((b) =>
    b.addEventListener('click', async () => {
      if (!confirm('Hapus komentar ini?')) return;
      try {
        await api('/comments/' + b.dataset.cid, { method: 'DELETE' });
        await loadNotes();
        openNote(n.id);
      } catch (err) {
        toast(err.message);
      }
    })
  );
}

/* ---------- mulai ---------- */
(async function init() {
  if (state.code && state.name) {
    try {
      const room = await api('/rooms/' + state.code);
      enter(room.code, room.name, state.name);
      return;
    } catch (e) {
      ['ss_code', 'ss_room', 'ss_name'].forEach((k) => localStorage.removeItem(k));
    }
  }
})();

</script>
</body>
</html>
"""


# =============================== MAIN ===============================
if __name__ == "__main__":
    try:
        init_db()
    except mysql.connector.Error as exc:
        print("Gagal konek ke MySQL:", exc)
        print("  -> cek bagian CONFIG di file ini & pastikan MySQL menyala.")
        raise SystemExit(1)
    print("Study Share (1 file) jalan di http://localhost:%s" % CONFIG["PORT"])
    app.run(host=CONFIG["HOST"], port=CONFIG["PORT"], debug=False)
