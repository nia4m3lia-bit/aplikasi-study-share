"""Menambahkan fitur lampiran file ke app.py (Study Share).
Taruh di folder yang sama dengan app.py, lalu jalankan: python tambah_upload.py
"""
import shutil
import sys
from pathlib import Path

target = Path(sys.argv[1] if len(sys.argv) > 1 else "app.py")
src = target.read_text(encoding="utf-8")
if "UPLOAD_DIR" in src:
    sys.exit("Fitur upload sudah terpasang.")


def ganti(lama, baru):
    global src
    if src.count(lama) != 1:
        sys.exit("Gagal, bagian ini tidak cocok (app.py tidak diubah):\n" + lama)
    src = src.replace(lama, baru)


# ---------- Python ----------
ganti('import random\n', 'import random\nimport uuid\n')
ganti('from flask import Flask, jsonify, request, Response\n',
      'from flask import Flask, jsonify, request, Response, send_from_directory\n')

ganti('_pool = None\n', '''_pool = None

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
ALLOWED = {"pdf", "doc", "docx", "ppt", "pptx", "xls", "xlsx", "txt",
           "png", "jpg", "jpeg", "zip", "rar"}
MAX_MB = 10
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024
os.makedirs(UPLOAD_DIR, exist_ok=True)


def file_error(f):
    """Pesan error kalau jenis file tidak diizinkan, selain itu None."""
    if f and f.filename:
        ext = f.filename.rsplit(".", 1)[-1].lower()
        if "." not in f.filename or ext not in ALLOWED:
            return "Jenis file tidak didukung"
    return None


def save_file(f):
    """Simpan dengan nama acak, kembalikan (nama_asli, nama_simpan)."""
    if not f or not f.filename:
        return None, None
    ext = f.filename.rsplit(".", 1)[-1].lower()
    stored = uuid.uuid4().hex + "." + ext
    f.save(os.path.join(UPLOAD_DIR, stored))
    name = f.filename.replace("\\\\", "/").split("/")[-1]
    return name[-200:], stored


def remove_file(stored):
    if stored:
        try:
            os.remove(os.path.join(UPLOAD_DIR, stored))
        except OSError:
            pass
''')

# kolom baru, juga untuk tabel yang sudah terlanjur ada
ganti('''    cur.execute("""CREATE TABLE IF NOT EXISTS comments (''',
      '''    cur.execute("SHOW COLUMNS FROM notes LIKE 'file_name'")
    if not cur.fetchall():
        cur.execute("ALTER TABLE notes ADD file_name VARCHAR(200), ADD file_path VARCHAR(80)")
    cur.execute("""CREATE TABLE IF NOT EXISTS comments (''')

# tambah catatan
ganti('''    data = body()
    title = clean(data.get("title"), 150)
    subject = clean(data.get("subject"), 50) or "Umum"
    content = clean(data.get("content"), 20000)
    author''', '''    data = request.form or body()
    f = request.files.get("file")
    title = clean(data.get("title"), 150)
    subject = clean(data.get("subject"), 50) or "Umum"
    content = clean(data.get("content"), 20000)
    author''')

ganti('''    new_id, _ = execute(
        "INSERT INTO notes (room_id, title, subject, content, author) VALUES (%s, %s, %s, %s, %s)",
        (room["id"], title, subject, content, author),
    )''', '''    if file_error(f):
        return jsonify(error=file_error(f)), 400
    file_name, file_path = save_file(f)
    new_id, _ = execute(
        "INSERT INTO notes (room_id, title, subject, content, author, file_name, file_path) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (room["id"], title, subject, content, author, file_name, file_path),
    )''')

# edit catatan: bisa ganti atau hapus file
ganti('''    data = body()
    title = clean(data.get("title"), 150)
    subject = clean(data.get("subject"), 50) or "Umum"
    content = clean(data.get("content"), 20000)
    if not''', '''    data = request.form or body()
    f = request.files.get("file")
    title = clean(data.get("title"), 150)
    subject = clean(data.get("subject"), 50) or "Umum"
    content = clean(data.get("content"), 20000)
    if not''')

ganti('''    execute(
        "UPDATE notes SET title = %s, subject = %s, content = %s WHERE id = %s",
        (title, subject, content, note["id"]),
    )''', '''    if file_error(f):
        return jsonify(error=file_error(f)), 400
    file_name, file_path = note["file_name"], note["file_path"]
    if f and f.filename:
        file_name, file_path = save_file(f)
    elif data.get("remove_file"):
        file_name = file_path = None
    execute(
        "UPDATE notes SET title = %s, subject = %s, content = %s, "
        "file_name = %s, file_path = %s WHERE id = %s",
        (title, subject, content, file_name, file_path, note["id"]),
    )
    if file_path != note["file_path"]:
        remove_file(note["file_path"])''')

# hapus + unduh
ganti('''    execute("DELETE FROM notes WHERE id = %s", (note["id"],))
''', '''    execute("DELETE FROM notes WHERE id = %s", (note["id"],))
    remove_file(note["file_path"])
''')

ganti('''@app.errorhandler(Exception)''', '''@app.route("/api/notes/<note_id>/file")
def api_download_file(note_id):
    note = get_note_in_room(note_id, request.args.get("code"))
    if not note or not note["file_path"]:
        return jsonify(error="File tidak ditemukan"), 404
    return send_from_directory(UPLOAD_DIR, note["file_path"],
                               as_attachment=True, download_name=note["file_name"])


@app.errorhandler(413)
def too_large(err):
    return jsonify(error=f"Ukuran file maksimal {MAX_MB} MB"), 413


@app.errorhandler(Exception)''')

# ---------- Tampilan (JS) ----------
ganti("headers: { 'Content-Type': 'application/json', 'x-room-code': state.code },",
      "headers: body instanceof FormData\n"
      "      ? { 'x-room-code': state.code }\n"
      "      : { 'Content-Type': 'application/json', 'x-room-code': state.code },")
ganti("body: body ? JSON.stringify(body) : undefined,",
      "body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined,")

ganti('''      <button class="btn primary big" type="submit">${editing''',
      '''      <label>Lampiran file (opsional, maks. 10 MB)
        <input type="file" name="file" accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt,.png,.jpg,.jpeg,.zip,.rar" />
      </label>
      ${note?.file_name ? `<label><input type="checkbox" name="remove_file" value="1" style="width:auto" /> Hapus lampiran: ${esc(note.file_name)}</label>` : ''}
      <button class="btn primary big" type="submit">${editing''')

ganti("const f = Object.fromEntries(new FormData(e.target));",
      "const f = new FormData(e.target);\n"
      "    const file = f.get('file');\n"
      "    if (file && file.size > 10 * 1024 * 1024) return toast('Ukuran file maksimal 10 MB');")
ganti("body: { ...f, author: state.name } });",
      "body: (f.append('author', state.name), f) });")

ganti('''    <div class="note-body">${esc(n.content)}</div>''',
      '''    <div class="note-body">${esc(n.content)}</div>
    ${n.file_name ? `<p style="margin-bottom:12px"><a class="btn small" style="text-decoration:none;display:inline-block" href="/api/notes/${n.id}/file?code=${encodeURIComponent(state.code)}">📎 Unduh ${esc(n.file_name)}</a></p>` : ''}''')

ganti("<span>💬 ${n.comment_count}</span>",
      "<span>${n.file_name ? '📎 ' : ''}💬 ${n.comment_count}</span>")

shutil.copy(target, str(target) + ".bak")
target.write_text(src, encoding="utf-8")
print("Berhasil! Cadangan file lama:", str(target) + ".bak")