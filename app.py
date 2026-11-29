"""PrintDrop - customers scan a QR code, upload their files, and you print them
from the counter screen with one tap. No WhatsApp, no email, no downloading.

Run:  start.bat   (Windows)   or   python app.py
"""
import configparser
import json
import os
import re
import secrets
import socket
import sqlite3
import subprocess
import threading
import time
import webbrowser
from functools import wraps
from pathlib import Path

import qrcode
import qrcode.image.svg
from flask import (Flask, abort, jsonify, redirect, render_template, request,
                   send_file, session, url_for)
from markupsafe import Markup
from pypdf import PdfReader
from werkzeug.utils import secure_filename

# --------------------------------------------------------------------------
# Paths and configuration
# --------------------------------------------------------------------------
BASE = Path(__file__).resolve().parent
DATA = BASE / "data"
UPLOADS = DATA / "uploads"
DB_PATH = DATA / "printdrop.db"
SETTINGS_PATH = DATA / "settings.json"
SECRET_PATH = DATA / "secret.key"
UPLOADS.mkdir(parents=True, exist_ok=True)

_cfg = configparser.ConfigParser()
_cfg.read(BASE / "config.ini", encoding="utf-8")


def cfg(section, key, default=""):
    return _cfg.get(section, key, fallback=default).strip()


def cfg_bool(section, key, default="no"):
    return cfg(section, key, default).lower() in ("1", "yes", "true", "on")


SHOP_NAME = cfg("shop", "name", "Print Shop")
PORT = int(os.environ.get("PRINTDROP_PORT") or cfg("shop", "port", "8080"))
COUNTER_PIN = cfg("shop", "counter_pin", "1234")
WIFI_NAME = cfg("shop", "wifi_name")
WIFI_PASSWORD = cfg("shop", "wifi_password")
PUBLIC_URL = cfg("shop", "public_url").rstrip("/")

MAX_UPLOAD_MB = int(cfg("limits", "max_upload_mb", "50"))
MAX_FILES = int(cfg("limits", "max_files_per_job", "10"))
MAX_COPIES = int(cfg("limits", "max_copies", "50"))
UPLOADS_PER_10_MIN = int(cfg("limits", "uploads_per_10_min", "15"))

DELETE_ALL_AFTER_H = float(cfg("privacy", "delete_all_after_hours", "24"))
DELETE_DONE_AFTER_H = float(cfg("privacy", "delete_printed_after_hours", "2"))

DRY_RUN = os.environ.get("PRINTDROP_DRY_RUN") == "1" or cfg_bool("printing", "dry_run")
SUMATRA_PATH = cfg("printing", "sumatra_path")
OPEN_BROWSER = cfg_bool("printing", "open_counter_on_start", "yes")

IS_WINDOWS = os.name == "nt"
NO_WINDOW = 0x08000000 if IS_WINDOWS else 0  # hide console windows on Windows

PDF_EXT = {".pdf"}
IMAGE_EXT = {".jpg", ".jpeg", ".png"}
OFFICE_EXT = {".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx"}
ALLOWED_EXT = PDF_EXT | IMAGE_EXT | OFFICE_EXT

# First bytes each file type must start with, so a renamed .exe can't get in.
_OLE = [b"\xd0\xcf\x11\xe0"]
_ZIP = [b"PK\x03\x04"]
MAGIC = {
    ".jpg": [b"\xff\xd8\xff"], ".jpeg": [b"\xff\xd8\xff"], ".png": [b"\x89PNG"],
    ".doc": _OLE, ".xls": _OLE, ".ppt": _OLE,
    ".docx": _ZIP, ".xlsx": _ZIP, ".pptx": _ZIP,
}

STATUSES = ("pending", "printing", "printed", "failed", "rejected")
SIDES = {"single": "One side", "long": "Both sides (book)", "short": "Both sides (flip up)"}
PAGES_RE = re.compile(r"^\d+(-\d+)?(,\d+(-\d+)?)*$")
CODE_CHARS = "ACDEFGHJKLMNPQRTUVWXY34679"  # no 0/O, 1/I, 5/S, 8/B mix-ups

# --------------------------------------------------------------------------
# App
# --------------------------------------------------------------------------
app = Flask(__name__)
if not SECRET_PATH.exists():
    SECRET_PATH.write_text(secrets.token_hex(32))
app.secret_key = SECRET_PATH.read_text().strip()
app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_MB * 1024 * 1024
app.config["SESSION_COOKIE_SAMESITE"] = "Strict"
app.config["PERMANENT_SESSION_LIFETIME"] = 60 * 60 * 24 * 30


@app.context_processor
def inject_globals():
    return {"shop_name": SHOP_NAME, "dry_run": DRY_RUN}


# --------------------------------------------------------------------------
# Database
# --------------------------------------------------------------------------
def db():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT NOT NULL,
            token TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            phone TEXT,
            note TEXT,
            copies INTEGER NOT NULL DEFAULT 1,
            color INTEGER NOT NULL DEFAULT 0,
            sides TEXT NOT NULL DEFAULT 'single',
            pages TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            message TEXT,
            ip TEXT,
            created REAL NOT NULL,
            updated REAL NOT NULL,
            files_deleted INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL REFERENCES jobs(id),
            stored TEXT NOT NULL,
            original TEXT NOT NULL,
            size INTEGER NOT NULL,
            page_count INTEGER
        );
        """)
        # A crash mid-print leaves jobs stuck on "printing"; put them back.
        conn.execute("UPDATE jobs SET status='pending', message='Restarted - please print again' "
                     "WHERE status='printing'")


def load_settings():
    try:
        return json.loads(SETTINGS_PATH.read_text())
    except Exception:
        return {}


def save_settings(data):
    SETTINGS_PATH.write_text(json.dumps(data, indent=2))


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------
def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packet is sent; picks the LAN interface
        return s.getsockname()[0]
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


def upload_url():
    return PUBLIC_URL or f"http://{lan_ip()}:{PORT}"


def qr_svg(data):
    img = qrcode.make(data, image_factory=qrcode.image.svg.SvgPathImage, box_size=12, border=2)
    return Markup(img.to_string(encoding="unicode"))


def wifi_qr_payload():
    def esc(v):
        return re.sub(r'([\\;,:"])', r"\\\1", v)
    kind = "WPA" if WIFI_PASSWORD else "nopass"
    return f"WIFI:T:{kind};S:{esc(WIFI_NAME)};P:{esc(WIFI_PASSWORD)};;"


def new_code(conn):
    since = time.time() - 86400
    for _ in range(50):
        code = "".join(secrets.choice(CODE_CHARS) for _ in range(4))
        if not conn.execute("SELECT 1 FROM jobs WHERE code=? AND created>?", (code, since)).fetchone():
            return code
    return "".join(secrets.choice(CODE_CHARS) for _ in range(6))


def count_pages(path):
    ext = path.suffix.lower()
    if ext in IMAGE_EXT:
        return 1
    if ext in PDF_EXT:
        try:
            return len(PdfReader(str(path)).pages)
        except Exception:
            return None
    return None


def looks_valid(path, ext):
    with open(path, "rb") as f:
        head = f.read(1024)
    if ext == ".pdf":
        return b"%PDF" in head
    return any(head.startswith(m) for m in MAGIC.get(ext, []))


def client_ip():
    return request.remote_addr or "?"


_rate = {}
_rate_lock = threading.Lock()


def rate_limited(bucket, limit, window):
    """True if this IP has hit `limit` events within `window` seconds."""
    now = time.time()
    key = (bucket, client_ip())
    with _rate_lock:
        hits = [t for t in _rate.get(key, []) if now - t < window]
        _rate[key] = hits
        return len(hits) >= limit


def record_hit(bucket):
    with _rate_lock:
        _rate.setdefault((bucket, client_ip()), []).append(time.time())


def job_dict(conn, row):
    files = conn.execute("SELECT * FROM files WHERE job_id=? ORDER BY id", (row["id"],)).fetchall()
    d = dict(row)
    d.pop("token", None)
    d.pop("ip", None)
    d["files"] = [{"id": f["id"], "name": f["original"], "size": f["size"],
                   "pages": f["page_count"], "kind": Path(f["stored"]).suffix.lower().lstrip(".")}
                  for f in files]
    known = [f["page_count"] for f in files if f["page_count"]]
    d["total_pages"] = sum(known) if len(known) == len(files) and files else None
    return d


def delete_job_files(conn, job_id):
    for f in conn.execute("SELECT stored FROM files WHERE job_id=?", (job_id,)).fetchall():
        try:
            (UPLOADS / f["stored"]).unlink(missing_ok=True)
        except OSError:
            pass
    conn.execute("UPDATE jobs SET files_deleted=1 WHERE id=?", (job_id,))


# --------------------------------------------------------------------------
# Printing
# --------------------------------------------------------------------------
_print_lock = threading.Lock()


def find_sumatra():
    candidates = [SUMATRA_PATH] if SUMATRA_PATH else []
    candidates += [
        str(BASE / "tools" / "SumatraPDF.exe"),
        str(BASE / "SumatraPDF.exe"),
        r"C:\Program Files\SumatraPDF\SumatraPDF.exe",
        r"C:\Program Files (x86)\SumatraPDF\SumatraPDF.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\SumatraPDF\SumatraPDF.exe"),
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    return None


def list_printers():
    try:
        if IS_WINDOWS:
            cmd = ["powershell", "-NoProfile", "-Command",
                   "Get-Printer | Select-Object -ExpandProperty Name"]
        else:
            cmd = ["lpstat", "-e"]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20,
                             creationflags=NO_WINDOW).stdout
        return [line.strip() for line in out.splitlines() if line.strip()]
    except Exception:
        return []


def print_one(path, printer, copies, color, sides, pages):
    """Send one file to the printer. Returns (ok, message)."""
    ext = path.suffix.lower()
    if DRY_RUN:
        time.sleep(1)
        return True, (f"TEST MODE - not printed ({copies}x, {'colour' if color else 'B&W'}, "
                      f"{SIDES[sides]}, pages {pages or 'all'}, printer {printer or 'default'})")

    if IS_WINDOWS:
        sumatra = find_sumatra()
        if sumatra and ext in PDF_EXT | IMAGE_EXT:
            opts = []
            if pages:
                opts.append(pages)
            opts += [f"{copies}x", "color" if color else "monochrome",
                     {"single": "simplex", "long": "duplexlong", "short": "duplexshort"}[sides], "fit"]
            target = ["-print-to", printer] if printer else ["-print-to-default"]
            cmd = [sumatra, *target, "-print-settings", ",".join(opts), "-silent", "-exit-when-done", str(path)]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=600, creationflags=NO_WINDOW)
            if r.returncode != 0:
                return False, f"SumatraPDF error {r.returncode}: {(r.stderr or r.stdout).strip()[:200]}"
            return True, "Sent to printer"
        # Word/Excel/PowerPoint (or no SumatraPDF): let Windows print with the file's own app.
        try:
            for _ in range(copies):
                if printer:
                    os.startfile(str(path), "printto", f'"{printer}"')
                else:
                    os.startfile(str(path), "print")
                time.sleep(2)
        except OSError as e:
            return False, f"Windows could not print this file type: {e}"
        note = "" if sumatra else " (install SumatraPDF for colour/duplex control)"
        return True, "Sent using the file's own app - colour/sides use printer defaults" + note

    # macOS / Linux (CUPS)
    cmd = ["lp", "-n", str(copies), "-o", "fit-to-page",
           "-o", "sides=" + {"single": "one-sided", "long": "two-sided-long-edge",
                             "short": "two-sided-short-edge"}[sides]]
    if not color:
        cmd += ["-o", "print-color-mode=monochrome", "-o", "ColorModel=Gray"]
    if printer:
        cmd += ["-d", printer]
    if pages:
        cmd += ["-P", pages]
    cmd.append(str(path))
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        return False, f"lp error: {(r.stderr or r.stdout).strip()[:200]}"
    return True, "Sent to printer"


def run_print_job(job_id):
    with _print_lock:
        with db() as conn:
            job = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            files = conn.execute("SELECT * FROM files WHERE job_id=? ORDER BY id", (job_id,)).fetchall()
        printer = load_settings().get("printer", "")
        results, ok_all = [], True
        for f in files:
            try:
                ok, msg = print_one(UPLOADS / f["stored"], printer, job["copies"], bool(job["color"]),
                                    job["sides"], job["pages"])
            except Exception as e:  # noqa: BLE001 - report anything to the counter screen
                ok, msg = False, f"{type(e).__name__}: {e}"
            ok_all &= ok
            results.append(msg if ok else f"{f['original']}: {msg}")
        status = "printed" if ok_all else "failed"
        message = results[0] if ok_all and len(set(results)) == 1 else " | ".join(results)
        with db() as conn:
            conn.execute("UPDATE jobs SET status=?, message=?, updated=? WHERE id=?",
                         (status, message[:500], time.time(), job_id))


# --------------------------------------------------------------------------
# Cleanup (privacy): delete customer files automatically
# --------------------------------------------------------------------------
def cleanup_loop():
    while True:
        try:
            now = time.time()
            with db() as conn:
                rows = conn.execute(
                    "SELECT id FROM jobs WHERE files_deleted=0 AND ("
                    " created < ? OR (status IN ('printed','rejected') AND updated < ?))",
                    (now - DELETE_ALL_AFTER_H * 3600, now - DELETE_DONE_AFTER_H * 3600)).fetchall()
                for r in rows:
                    delete_job_files(conn, r["id"])
                # Forget old job records after 7 days.
                old = now - 7 * 86400
                conn.execute("DELETE FROM files WHERE job_id IN (SELECT id FROM jobs WHERE created < ?)", (old,))
                conn.execute("DELETE FROM jobs WHERE created < ?", (old,))
        except Exception as e:  # noqa: BLE001
            print("cleanup error:", e)
        time.sleep(600)


# --------------------------------------------------------------------------
# Customer pages
# --------------------------------------------------------------------------
@app.get("/")
def index():
    return render_template("index.html", max_mb=MAX_UPLOAD_MB, max_files=MAX_FILES,
                           max_copies=MAX_COPIES, sides=SIDES,
                           accept=",".join(sorted(ALLOWED_EXT)), error=request.args.get("error"))


@app.post("/upload")
def upload():
    def fail(msg):
        return redirect(url_for("index", error=msg))

    if rate_limited("upload", UPLOADS_PER_10_MIN, 600):
        return fail("Too many uploads from this phone. Please ask at the counter.")

    name = (request.form.get("name") or "").strip()[:60]
    phone = re.sub(r"[^\d+ ]", "", request.form.get("phone") or "")[:20]
    note = (request.form.get("note") or "").strip()[:300]
    pages = re.sub(r"\s", "", request.form.get("pages") or "")[:60]
    sides = request.form.get("sides", "single")
    color = 1 if request.form.get("color") == "1" else 0
    try:
        copies = max(1, min(MAX_COPIES, int(request.form.get("copies", 1))))
    except ValueError:
        copies = 1

    if not name:
        return fail("Please enter your name.")
    if sides not in SIDES:
        sides = "single"
    if pages and not PAGES_RE.match(pages):
        return fail("Pages must look like 1-3,5 - or leave it empty to print everything.")

    uploads = [f for f in request.files.getlist("files") if f and f.filename]
    if not uploads:
        return fail("Please choose at least one file.")
    if len(uploads) > MAX_FILES:
        return fail(f"Maximum {MAX_FILES} files at a time.")
    for f in uploads:
        if Path(f.filename).suffix.lower() not in ALLOWED_EXT:
            return fail(f"'{f.filename}' is not supported. Send PDF, photos (JPG/PNG) or Word/Excel/PowerPoint.")

    now = time.time()
    with db() as conn:
        code = new_code(conn)
        cur = conn.execute(
            "INSERT INTO jobs (code, token, name, phone, note, copies, color, sides, pages, status, ip, created, updated)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (code, secrets.token_urlsafe(16), name, phone, note, copies, color, sides, pages or None,
             "pending", client_ip(), now, now))
        job_id = cur.lastrowid
        saved = []
        try:
            for i, f in enumerate(uploads, 1):
                ext = Path(f.filename).suffix.lower()
                stored = f"{job_id}_{i}_{secrets.token_hex(4)}{ext}"
                path = UPLOADS / stored
                f.save(path)
                saved.append(path)
                if not looks_valid(path, ext):
                    raise ValueError(f"'{f.filename}' looks damaged or is not really a {ext} file.")
                original = secure_filename(f.filename) or f"file{i}{ext}"
                conn.execute("INSERT INTO files (job_id, stored, original, size, page_count) VALUES (?,?,?,?,?)",
                             (job_id, stored, original, path.stat().st_size, count_pages(path)))
        except ValueError as e:
            conn.rollback()
            for p in saved:
                p.unlink(missing_ok=True)
            return fail(str(e))
        token = conn.execute("SELECT token FROM jobs WHERE id=?", (job_id,)).fetchone()["token"]
    record_hit("upload")
    return redirect(url_for("job_status", token=token))


@app.get("/job/<token>")
def job_status(token):
    with db() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE token=?", (token,)).fetchone()
        if not row:
            abort(404)
        job = job_dict(conn, row)
    return render_template("status.html", job=job, sides=SIDES)


@app.errorhandler(413)
def too_large(_e):
    return redirect(url_for("index", error=f"Files are too big. Maximum {MAX_UPLOAD_MB} MB in total."))


# --------------------------------------------------------------------------
# Counter (shop owner) pages
# --------------------------------------------------------------------------
def counter_required(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not session.get("counter"):
            if request.path.startswith("/api/"):
                return jsonify(error="login required"), 401
            return redirect(url_for("counter_login"))
        return fn(*a, **kw)
    return wrapper


@app.route("/counter/login", methods=["GET", "POST"])
def counter_login():
    error = None
    if request.method == "POST":
        if rate_limited("login", 5, 300):
            error = "Too many wrong tries. Wait 5 minutes."
        elif secrets.compare_digest(request.form.get("pin", ""), COUNTER_PIN):
            session.permanent = True
            session["counter"] = True
            return redirect(url_for("counter"))
        else:
            record_hit("login")
            error = "Wrong PIN."
    return render_template("login.html", error=error)


@app.get("/counter/logout")
def counter_logout():
    session.clear()
    return redirect(url_for("counter_login"))


@app.get("/counter")
@counter_required
def counter():
    return render_template("counter.html", sides=SIDES, max_copies=MAX_COPIES, upload_url=upload_url(),
                           default_pin=(COUNTER_PIN == "1234"))


@app.get("/counter/poster")
@counter_required
def poster():
    url = upload_url()
    return render_template("poster.html", url=url, upload_qr=qr_svg(url),
                           wifi_name=WIFI_NAME, wifi_password=WIFI_PASSWORD,
                           wifi_qr=qr_svg(wifi_qr_payload()) if WIFI_NAME else None)


@app.get("/counter/file/<int:file_id>")
@counter_required
def counter_file(file_id):
    with db() as conn:
        f = conn.execute("SELECT * FROM files WHERE id=?", (file_id,)).fetchone()
    if not f or not (UPLOADS / f["stored"]).is_file():
        abort(404)
    ext = Path(f["stored"]).suffix.lower()
    inline = ext in PDF_EXT | IMAGE_EXT
    return send_file(UPLOADS / f["stored"], as_attachment=not inline, download_name=f["original"])


@app.get("/api/jobs")
@counter_required
def api_jobs():
    since = time.time() - 86400
    with db() as conn:
        rows = conn.execute("SELECT * FROM jobs WHERE created > ? OR status IN ('pending','printing') "
                            "ORDER BY id DESC", (since,)).fetchall()
        jobs = [job_dict(conn, r) for r in rows]
    return jsonify(jobs=jobs, now=time.time())


def _get_job(conn, job_id):
    row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not row:
        abort(404)
    return row


@app.post("/api/jobs/<int:job_id>/print")
@counter_required
def api_print(job_id):
    body = request.get_json(silent=True) or {}
    with db() as conn:
        job = _get_job(conn, job_id)
        if job["files_deleted"]:
            return jsonify(error="Files were already deleted."), 400
        if job["status"] == "printing":
            return jsonify(error="Already printing."), 400
        try:
            copies = max(1, min(MAX_COPIES, int(body.get("copies", job["copies"]))))
        except (TypeError, ValueError):
            copies = job["copies"]
        color = 1 if str(body.get("color", job["color"])) in ("1", "true", "True") else 0
        sides = body.get("sides", job["sides"])
        sides = sides if sides in SIDES else "single"
        pages = re.sub(r"\s", "", str(body.get("pages") or ""))
        if pages and not PAGES_RE.match(pages):
            return jsonify(error="Pages must look like 1-3,5"), 400
        conn.execute("UPDATE jobs SET status='printing', message='Printing...', copies=?, color=?, sides=?, "
                     "pages=?, updated=? WHERE id=?", (copies, color, sides, pages or None, time.time(), job_id))
    threading.Thread(target=run_print_job, args=(job_id,), daemon=True).start()
    return jsonify(ok=True)


@app.post("/api/jobs/<int:job_id>/reject")
@counter_required
def api_reject(job_id):
    with db() as conn:
        _get_job(conn, job_id)
        conn.execute("UPDATE jobs SET status='rejected', message='Cancelled by shop', updated=? WHERE id=?",
                     (time.time(), job_id))
    return jsonify(ok=True)


@app.post("/api/jobs/<int:job_id>/done")
@counter_required
def api_done(job_id):
    """Mark as printed without printing (e.g. printed manually)."""
    with db() as conn:
        _get_job(conn, job_id)
        conn.execute("UPDATE jobs SET status='printed', message='Marked done', updated=? WHERE id=?",
                     (time.time(), job_id))
    return jsonify(ok=True)


@app.post("/api/jobs/<int:job_id>/delete")
@counter_required
def api_delete(job_id):
    with db() as conn:
        job = _get_job(conn, job_id)
        delete_job_files(conn, job_id)
        if job["status"] == "pending":
            conn.execute("UPDATE jobs SET status='rejected', message='Files deleted', updated=? WHERE id=?",
                         (time.time(), job_id))
    return jsonify(ok=True)


@app.route("/api/printer", methods=["GET", "POST"])
@counter_required
def api_printer():
    settings = load_settings()
    if request.method == "POST":
        settings["printer"] = str((request.get_json(silent=True) or {}).get("printer", ""))[:200]
        save_settings(settings)
        return jsonify(ok=True)
    return jsonify(printers=list_printers(), selected=settings.get("printer", ""),
                   sumatra=bool(find_sumatra()) if IS_WINDOWS else None, windows=IS_WINDOWS)


# --------------------------------------------------------------------------
# Start
# --------------------------------------------------------------------------
def main():
    init_db()
    threading.Thread(target=cleanup_loop, daemon=True).start()
    url = upload_url()
    print("=" * 60)
    print(f"  PrintDrop is running for {SHOP_NAME}")
    print(f"  Customer upload page : {url}")
    print(f"  Counter screen (you) : http://localhost:{PORT}/counter")
    print(f"  QR poster to print   : http://localhost:{PORT}/counter/poster")
    if DRY_RUN:
        print("  TEST MODE: nothing will really print (dry_run = yes in config.ini)")
    if IS_WINDOWS and not find_sumatra():
        print("  TIP: put SumatraPDF.exe in the 'tools' folder for best PDF printing.")
    print("  Keep this window open. Close it to stop.")
    print("=" * 60)
    if OPEN_BROWSER and not os.environ.get("PRINTDROP_NO_BROWSER"):
        threading.Timer(1.5, lambda: webbrowser.open(f"http://localhost:{PORT}/counter")).start()
    from waitress import serve
    serve(app, host="0.0.0.0", port=PORT, threads=8, max_request_body_size=MAX_UPLOAD_MB * 1024 * 1024 + 65536)


if __name__ == "__main__":
    main()
