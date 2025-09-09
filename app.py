
import os
import sqlite3
import uuid
from flask import Flask, redirect, abort, send_file, request, render_template, url_for, jsonify
import qrcode

# -------- Configuration --------
TARGET = os.getenv("TARGET_WHATSAPP_INVITE", "https://chat.whatsapp.com/DhfAVvF57lZI3x50lH8uIc?mode=ems_copy_c")
DB_PATH = os.getenv("DB_PATH", "codes.db")
QR_DIR = os.getenv("QR_DIR", "qrcodes")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "nxSb1FvwTDfA8R8clucISJqf")

app = Flask(__name__)

# -------- Helpers --------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS codes (
        code TEXT PRIMARY KEY,
        used INTEGER DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        used_at DATETIME
    )""")
    return conn

def base_url():
    # Compute base URL dynamically from the request, e.g. https://yourdomain.com
    # Avoid trailing slash
    root = request.url_root.rstrip('/')
    return root

def invite_url_for(code):
    return f"{base_url()}{url_for('invite', code=code)}"

def ensure_dirs():
    if not os.path.exists(QR_DIR):
        os.makedirs(QR_DIR, exist_ok=True)

# -------- Routes --------
@app.route('/')
def home():
    # Simple status page
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM codes WHERE used=0")
    unused = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM codes WHERE used=1")
    used = cur.fetchone()[0]
    conn.close()
    return render_template('home.html', unused=unused, used=used)

@app.route('/invite/<code>')
def invite(code):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT used FROM codes WHERE code=?", (code,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return render_template('invalid.html'), 404
    if row[0] == 1:
        conn.close()
        return render_template('used.html'), 404

    # Mark as used and redirect
    cur.execute("UPDATE codes SET used=1, used_at=CURRENT_TIMESTAMP WHERE code=?", (code,))
    conn.commit()
    conn.close()
    return redirect(TARGET, code=302)

@app.route('/admin/generate', methods=['POST', 'GET'])
def admin_generate():
    token = request.args.get('token') or request.form.get('token')
    if token != ADMIN_TOKEN:
        return abort(403, "Forbidden")

    n = int(request.args.get('n', request.form.get('n', 100)))
    ensure_dirs()
    conn = get_db()
    cur = conn.cursor()

    created = []
    for _ in range(n):
        # 8-char code; retry on collision
        for _retry in range(5):
            code = str(uuid.uuid4())[:8]
            try:
                cur.execute("INSERT INTO codes (code, used) VALUES (?, 0)", (code,))
                break
            except sqlite3.IntegrityError:
                continue
        link = invite_url_for(code)
        # Create QR
        img = qrcode.make(link)
        img.save(os.path.join(QR_DIR, f"{code}.png"))
        created.append({"code": code, "link": link, "file": f"{code}.png"})

    conn.commit()
    conn.close()

    return jsonify({"created": created, "count": len(created)})

@app.route('/admin/download', methods=['GET'])
def admin_download():
    token = request.args.get('token')
    if token != ADMIN_TOKEN:
        return abort(403, "Forbidden")

    import io, zipfile
    ensure_dirs()
    # Create a zip in-memory
    mem = io.BytesIO()
    with zipfile.ZipFile(mem, 'w', zipfile.ZIP_DEFLATED) as zf:
        # include a CSV manifest
        manifest_lines = ["code,link,filename,used"]
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT code, used FROM codes ORDER BY created_at")
        rows = cur.fetchall()
        for code, used in rows:
            link = invite_url_for(code)
            filename = f"{code}.png"
            manifest_lines.append(f"{code},{link},{filename},{used}")
            # add QR file if present
            filepath = os.path.join(QR_DIR, filename)
            if os.path.exists(filepath):
                zf.write(filepath, arcname=f"qrcodes/{filename}")
        conn.close()

        zf.writestr("manifest.csv", "\n".join(manifest_lines))

        # include a README quick note
        zf.writestr("README.txt", "This archive contains QR codes and a manifest.csv mapping codes to links.\n")

    mem.seek(0)
    return send_file(mem, mimetype='application/zip', as_attachment=True, download_name='qrcodes_bundle.zip')

@app.route('/admin/reset', methods=['POST'])
def admin_reset():
    token = request.args.get('token') or request.form.get('token')
    if token != ADMIN_TOKEN:
        return abort(403, "Forbidden")
    conn = get_db()
    conn.execute("DELETE FROM codes")
    conn.commit()
    conn.close()
    # Clean QR directory
    if os.path.exists(QR_DIR):
        for f in os.listdir(QR_DIR):
            try:
                os.remove(os.path.join(QR_DIR, f))
            except Exception:
                pass
    return jsonify({"status": "reset-done"})

# Health check
@app.route('/healthz')
def healthz():
    return "ok", 200

if __name__ == "__main__":
    # Local run support
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
