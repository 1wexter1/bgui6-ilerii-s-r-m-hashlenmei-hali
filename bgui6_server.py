from flask import (
    Flask, render_template, request, redirect,
    url_for, send_file, flash, jsonify, session
)

from pathlib import Path
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from contextlib import contextmanager
import sqlite3
from recovery import ensure_reset_schema, install_recovery
from datetime import datetime, timezone
from functools import lru_cache
import click
from contextlib import closing
import io
import uuid
import os
import secrets
import json
import pymupdf
import reader_cache
import time
import hmac
import hashlib
import re
import smtplib
import ssl
from email.message import EmailMessage
from dotenv import load_dotenv


# ==========================================
# 1. DOSYA VE KLASOR AYARLARI
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env")

DATABASE_DIR = BASE_DIR / "database"
BOOKS_DIR = BASE_DIR / "books"

DB_PATH = DATABASE_DIR / "books.db"
SECRET_PATH = BASE_DIR / ".flask_secret_key"

DATABASE_DIR.mkdir(exist_ok=True)
BOOKS_DIR.mkdir(exist_ok=True)


# ==========================================
# 2. FLASK AYARLARI
# ==========================================

app = Flask(__name__)

# Gizli anahtarı dosyada sakla.
# Böylece sunucu yeniden başlatıldığında oturumlar bozulmaz.
if os.environ.get("FLASK_SECRET_KEY"):
    app.secret_key = os.environ["FLASK_SECRET_KEY"]
else:
    if not SECRET_PATH.exists():
        SECRET_PATH.write_text(
            secrets.token_hex(32),
            encoding="utf-8"
        )

    app.secret_key = SECRET_PATH.read_text(
        encoding="utf-8"
    ).strip()

app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # Diğer istekler
PDF_LIMIT = 1024 ** 3
UPLOAD_LIMIT = PDF_LIMIT + 1024 ** 2
app.config["MAX_FORM_PARTS"] = 100
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = 60 * 60 * 24 * 30

from flask.sessions import SecureCookieSessionInterface
from urllib.parse import urlsplit


class ReaderSessionInterface(SecureCookieSessionInterface):
    def get_cookie_secure(self, app):
        if super().get_cookie_secure(app) or request.is_secure:
            return True
        # HTTPS tünelinde Flask tarafındaki bağlantı yerel HTTP olabilir.
        # İstemciden gelen yönlendirme başlıklarını yetki kaynağı olarak kullanma.
        public = urlsplit(app.config.get("PUBLIC_BASE_URL", ""))
        host = urlsplit("//" + request.host).hostname or ""
        return host.endswith(".trycloudflare.com") or (
            public.scheme == "https" and host == public.hostname
        )


app.session_interface = ReaderSessionInterface()
app.config["SESSION_REFRESH_EACH_REQUEST"] = False


@app.before_request
def protect_browser_writes():
    if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
        return
    if request.headers.get("Sec-Fetch-Site") in {"cross-site", "same-site"}:
        message = "İşlemi Bibliotheca sayfasından tekrar dene."
        if request.path.startswith("/api/"):
            return jsonify(error=message), 403
        return message, 403


ALLOWED_EXTENSIONS = {"pdf"}


# ==========================================
# 3. VERITABANI BAGLANTISI
# ==========================================

@contextmanager
def get_db():

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# ==========================================
# 4. VERITABANI TABLOLARI
# ==========================================

def ensure_account_schema(db):
    ensure_reset_schema(db)
    if "session_version" not in {row[1] for row in db.execute("PRAGMA table_info(profiles)")}:
        db.execute("ALTER TABLE profiles ADD COLUMN session_version INTEGER NOT NULL DEFAULT 0")
    db.execute("""CREATE TABLE IF NOT EXISTS email_changes (
        profile_id INTEGER PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
        email TEXT NOT NULL COLLATE NOCASE, owner TEXT NOT NULL, digest TEXT NOT NULL,
        sent_at INTEGER NOT NULL, expires_at INTEGER NOT NULL, attempts INTEGER NOT NULL DEFAULT 0
    )""")


def migrate_bookmark_names():
    if not DB_PATH.exists():
        return
    with get_db() as db:
        columns = {row["name"] for row in db.execute("PRAGMA table_info(bookmarks)")}
        if not columns or "label" in columns:
            return
        db.execute("BEGIN IMMEDIATE")
        if any(row["name"] == "label" for row in db.execute("PRAGMA table_info(bookmarks)")):
            return
        backup = DB_PATH.with_name("bgui6-yer-imi-oncesi-" + uuid.uuid4().hex + ".db")
        with closing(sqlite3.connect(DB_PATH)) as source, closing(sqlite3.connect(backup)) as target:
            source.backup(target)
            if target.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise RuntimeError("SQLite yedeği doğrulanamadı.")
        db.execute("ALTER TABLE bookmarks ADD COLUMN label TEXT NOT NULL DEFAULT ''")


def migrate_devices():
    if not DB_PATH.exists():
        return
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "profiles" not in tables or {"device_sessions", "account_events", "annotation_requests"} <= tables:
            return
        backup = DB_PATH.with_name(f"bgui6-esitleme-oncesi-{uuid.uuid4().hex}.db")
        with closing(sqlite3.connect(DB_PATH)) as src, closing(sqlite3.connect(backup)) as dst:
            src.backup(dst)
            if dst.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise RuntimeError("Oturum geçişi öncesi yedek doğrulanamadı.")
        ensure_devices(db)


def account_event(db, uid, event, target=None):
    now = int(time.time())
    db.execute("UPDATE device_sessions SET login_ip=NULL WHERE created<=? AND login_ip IS NOT NULL",
               (now - 30*86400,))
    db.execute("DELETE FROM account_events WHERE created <= ?", (now - 30*86400,))
    db.execute("""INSERT INTO account_events(profile_id, event, target_id, ip, device, created)
                  VALUES (?,?,?,?,?,?)""",
               (uid, event, target, request.remote_addr or "—", device_label(request.user_agent.string), now))


def ensure_devices(db):
    # Silinen notun tekrar gönderilmesi onu yeniden oluşturmamalı.
    db.execute("""CREATE TABLE IF NOT EXISTS annotation_requests (
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        owner TEXT NOT NULL, request_id TEXT NOT NULL, annotation_id INTEGER NOT NULL,
        PRIMARY KEY(book_id,owner,request_id)
    )""")
    db.execute("""CREATE TABLE IF NOT EXISTS account_events (
        id INTEGER PRIMARY KEY, profile_id INTEGER REFERENCES profiles(id) ON DELETE SET NULL,
        event TEXT NOT NULL, target_id INTEGER REFERENCES profiles(id) ON DELETE SET NULL,
        ip TEXT NOT NULL, device TEXT NOT NULL, created INTEGER NOT NULL
    )""")
    db.execute("CREATE INDEX IF NOT EXISTS event_date ON account_events(created)")
    db.execute("""CREATE TABLE IF NOT EXISTS device_sessions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
        digest TEXT UNIQUE NOT NULL, device TEXT NOT NULL,
        created INTEGER NOT NULL, seen INTEGER NOT NULL, expires INTEGER NOT NULL
    )""")
    if "login_ip" not in {r[1] for r in db.execute("PRAGMA table_info(device_sessions)")}:
        db.execute("ALTER TABLE device_sessions ADD COLUMN login_ip TEXT")
    db.execute("""CREATE TABLE IF NOT EXISTS account_suspensions (
        profile_id INTEGER PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
        until_ts INTEGER NOT NULL CHECK(until_ts>=0))""")
    db.execute("CREATE INDEX IF NOT EXISTS device_owner ON device_sessions(profile_id, expires)")
    db.execute("""CREATE TRIGGER IF NOT EXISTS drop_old_sessions
        AFTER UPDATE OF session_version ON profiles
        WHEN NEW.session_version != OLD.session_version
        BEGIN DELETE FROM device_sessions WHERE profile_id=NEW.id; END""")


def device_label(agent):
    browser = next((name for key, name in (
        ("Edg", "Edge"), ("SamsungBrowser/", "Samsung Internet"), ("OPR/", "Opera"),
        ("Firefox/", "Firefox"), ("FxiOS/", "Firefox"), ("Chrome/", "Chrome"),
        ("CriOS/", "Chrome"), ("Safari/", "Safari")) if key in agent), "Tarayıcı")
    system = next((name for key, name in (
        ("Android", "Android"), ("iPhone", "iPhone"), ("iPad", "iPad"),
        ("Windows", "Windows"), ("Macintosh", "macOS"), ("Linux", "Linux"))
        if key in agent), "Bilinmeyen cihaz")
    return f"{browser} · {system}"


def device_digest(state):
    return hashlib.sha256(state.get("device_key", "").encode()).hexdigest()


def start_device(db, state, uid, version, agent):
    now = int(time.time())
    db.execute("DELETE FROM device_sessions WHERE expires<=? OR digest=?", (now, device_digest(state)))
    state.clear()
    state.update(profile_id=uid, session_version=version, device_key=secrets.token_urlsafe(32))
    state.permanent = True
    from flask import has_request_context
    ip = request.remote_addr if has_request_context() else None
    db.execute("""INSERT INTO device_sessions(profile_id,digest,device,created,seen,expires,login_ip)
                  VALUES (?,?,?,?,?,?,?)""",
               (uid, device_digest(state), device_label(agent), now, now,
                now + int(app.permanent_session_lifetime.total_seconds()), ip))


def active_device(db, uid, now):
    return db.execute("""SELECT id,seen FROM device_sessions
        WHERE profile_id=? AND digest=? AND expires>?""",
        (uid, device_digest(session), now)).fetchone()


READING_STATES = {
    "reading": "Okuyorum",
    "planned": "Okuyacağım",
    "finished": "Okudum",
    "abandoned": "Yarım bıraktım",
}


BOOK_FIELDS = {
    "publisher": ("Yayınevi", 160),
    "publication_year": ("Yayın yılı", 4),
    "translator": ("Çevirmen", 240),
    "language": ("Dil", 80),
    "isbn": ("ISBN", 32),
}


def ensure_book_fields(db):
    columns = {row[1] for row in db.execute("PRAGMA table_info(books)")}
    for field in BOOK_FIELDS:
        if field not in columns:
            db.execute(f"ALTER TABLE books ADD COLUMN {field} TEXT NOT NULL DEFAULT ''")


def publication_fields():
    values = {}
    for field, (label, limit) in BOOK_FIELDS.items():
        if field not in request.form:
            continue
        value = request.form[field].strip()
        if len(value) > limit or not value.isprintable() and value:
            raise ValueError(f"{label} alanına en fazla {limit} yazdırılabilir karakter gir.")
        values[field] = value
    year = values.get("publication_year")
    if year and not re.fullmatch(r"[1-9][0-9]{0,3}", year):
        raise ValueError("Yayın yılı 1 ile 9999 arasında olmalı.")
    if values.get("isbn"):
        code = re.sub(r"[- ]", "", values["isbn"]).upper()
        if re.fullmatch(r"[0-9]{9}[0-9X]", code):
            valid = sum((10-i)*(10 if c == "X" else int(c)) for i,c in enumerate(code)) % 11 == 0
        elif re.fullmatch(r"97[89][0-9]{10}", code):
            valid = sum(int(c)*(3 if i%2 else 1) for i,c in enumerate(code)) % 10 == 0
        else:
            valid = False
        if not valid:
            raise ValueError("ISBN-10 veya ISBN-13 numarasını kontrol et.")
        values["isbn"] = values["isbn"].upper()
    return values


def save_publication(db, book_id, fields):
    if fields:
        # Alan adları yalnızca BOOK_FIELDS sabitinden gelir.
        assignments = ", ".join(f"{key}=?" for key in fields)
        db.execute(f"UPDATE books SET {assignments} WHERE id=?", (*fields.values(), book_id))


def ensure_reading_summary(db):
    if "first_read_at" not in {row[1] for row in db.execute("PRAGMA table_info(reading_progress)")}:
        # Eski konumların ilk kayıt tarihi bilinmiyor.
        db.execute("ALTER TABLE reading_progress ADD COLUMN first_read_at TEXT")
    db.execute("CREATE INDEX IF NOT EXISTS annotations_owner_book_kind ON annotations(profile_id,book_id,kind)")


def ensure_statistics(db):
    db.execute("""CREATE TABLE IF NOT EXISTS reading_intervals (
        profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
        day TEXT NOT NULL, lo INTEGER NOT NULL, hi INTEGER NOT NULL,
        PRIMARY KEY(profile_id,day,lo))""")
    db.execute("""CREATE TABLE IF NOT EXISTS reading_daily (
        profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
        day TEXT NOT NULL, seconds INTEGER NOT NULL DEFAULT 0,
        last_tick INTEGER NOT NULL, PRIMARY KEY(profile_id,day))""")
    db.execute("""CREATE TABLE IF NOT EXISTS reading_page_days (
        profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
        day TEXT NOT NULL, book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        page INTEGER NOT NULL, PRIMARY KEY(profile_id,day,book_id,page))""")
    db.execute("""CREATE TABLE IF NOT EXISTS reading_goals (
        profile_id INTEGER PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
        minutes INTEGER NOT NULL, pages INTEGER NOT NULL)""")


# Günlük toplam zaten tek satırdır. Sayıları mevcut hesap ve gün anahtarından al.
DAILY_STATS_SQL = """SELECT d.day, d.seconds,
    (SELECT COUNT(*) FROM reading_page_days p
     WHERE p.profile_id=d.profile_id AND p.day=d.day) AS pages
    FROM reading_daily d
    WHERE d.profile_id=? AND d.day BETWEEN ? AND ?
    ORDER BY d.day"""


def statistics_data(db, uid, today):
    from datetime import timedelta
    week = today - timedelta(days=today.weekday())
    month = today.replace(day=1)
    start = min(week, month, today - timedelta(days=6))
    rows = db.execute(DAILY_STATS_SQL,(uid,start.isoformat(),today.isoformat())).fetchall()
    def totals(begin):
        days = [r for r in rows if r['day'] >= begin.isoformat()]
        return dict(seconds=sum(r['seconds'] for r in days),pages=sum(r['pages'] for r in days))
    goal = db.execute("SELECT minutes,pages FROM reading_goals WHERE profile_id=?", (uid,)).fetchone()
    daily = {r['day']:dict(r) for r in rows}
    chart = []
    for i in range(6,-1,-1):
        day = (today - timedelta(days=i)).isoformat()
        chart.append(daily.get(day, dict(day=day,seconds=0,pages=0)))
    return dict(today=totals(today),week=totals(week),month=totals(month),chart=chart,
                goals=dict(goal) if goal else dict(minutes=0,pages=0))


@app.route("/api/reading-stats", methods=["GET","POST"])
def reading_statistics():
    profile = current_profile()
    if not profile:
        return jsonify(error="Önce giriş yap."), 401
    token = session.get("reading_token")
    if not token or not hmac.compare_digest(token.encode(), request.headers.get("X-Reading-Token","").encode()):
        return jsonify(error="Kitaplığı yenileyip tekrar dene."), 403
    uid = profile["id"]
    request.max_content_length = 4096
    with get_db() as db:
        if request.method == "GET":
            return jsonify(statistics_data(db,uid,datetime.now().date()))
        data = request.get_json(silent=True)
        if not isinstance(data,dict):
            return jsonify(error="Geçersiz veri."), 400
        db.execute("BEGIN IMMEDIATE")
        now = int(time.time())
        today = datetime.fromtimestamp(now).date()
        if data.get("action") == "goals":
            minutes, pages = data.get("minutes"), data.get("pages")
            if type(minutes) is not int or type(pages) is not int or not 0 <= minutes <= 1440 or not 0 <= pages <= 8640:
                return jsonify(error="Hedefleri izin verilen aralıkta gir."), 400
            db.execute("""INSERT INTO reading_goals VALUES (?,?,?)
                ON CONFLICT(profile_id) DO UPDATE SET minutes=excluded.minutes,pages=excluded.pages""",
                (uid,minutes,pages))
            return jsonify(statistics_data(db,uid,today))
        bid, elapsed, page = data.get("book"),data.get("seconds"),data.get("page")
        if (data.get("action") != "tick" or type(bid) is not int or not 0 < bid < 2**63
                or type(elapsed) is not int or not 1 <= elapsed <= 15
                or type(page) is not int or not 0 <= page <= 2147483647):
            return jsonify(error="Geçersiz okuma kaydı."), 400
        if not book_exists(db,bid):
            return jsonify(error="Kitap bulunamadı."), 404
        if page and page > (book_length(db,bid) or 0):
            return jsonify(error="Sayfa bulunamadı."), 400
        # Eski tarayıcılar zaman göndermediğinde alınma anını kullan.
        ended = data.get("ended", now)
        if type(ended) is not int or ended < 946684800 or ended > now + 60:
            return jsonify(error="Okuma zamanı geçersiz."), 400
        if ended > now:
            return jsonify(error="Okuma zamanı henüz gelmedi."), 429
        today = datetime.fromtimestamp(ended).date()
        midnight = int(datetime.combine(today,datetime.min.time()).timestamp())
        for start,end in ((ended-elapsed,min(midnight,ended)), (max(ended-elapsed,midnight),ended)):
            if start >= end:
                continue
            day = datetime.fromtimestamp(start).date().isoformat()
            # Eski toplamların hangi saniyelere ait olduğu bilinmiyor.
            # İlk geçişte önceki son kaydı sınır olarak koru.
            old = db.execute("""SELECT last_tick FROM reading_daily WHERE profile_id=? AND day=?
                AND NOT EXISTS (SELECT 1 FROM reading_intervals WHERE profile_id=? AND day=?)""",
                (uid,day,uid,day)).fetchone()
            if old:
                start = max(start,old[0])
                if start >= end:
                    continue
                floor = int(datetime.combine(datetime.fromtimestamp(start).date(),datetime.min.time()).timestamp())
                if old[0] > floor:
                    db.execute("INSERT INTO reading_intervals VALUES (?,?,?,?)",(uid,day,floor,old[0]))
            # Aralıklar ayrık kalır. Gecikmiş kayıt iki aralığı birleştirebilir.
            rows = db.execute("""SELECT lo,hi FROM reading_intervals
                WHERE profile_id=? AND day=? AND lo<=? AND hi>=?""",(uid,day,end,start)).fetchall()
            lo,hi = start,end
            for left,right in rows:
                lo,hi = min(lo,left),max(hi,right)
            delta = hi-lo-sum(right-left for left,right in rows)
            if delta:
                db.execute("""DELETE FROM reading_intervals WHERE profile_id=? AND day=?
                    AND lo<=? AND hi>=?""",(uid,day,end,start))
                db.execute("INSERT INTO reading_intervals VALUES (?,?,?,?)",(uid,day,lo,hi))
                db.execute("""INSERT INTO reading_daily VALUES (?,?,?,?)
                    ON CONFLICT(profile_id,day) DO UPDATE SET seconds=seconds+excluded.seconds,
                    last_tick=max(last_tick,excluded.last_tick)""",(uid,day,delta,end))
        if page:
            db.execute("INSERT OR IGNORE INTO reading_page_days VALUES (?,?,?,?)",
                       (uid,datetime.fromtimestamp(ended-1).date().isoformat(),bid,page))
        return jsonify(success=True)


def ensure_collections(db):
    db.execute("""CREATE TABLE IF NOT EXISTS collections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
        name TEXT NOT NULL CHECK(length(name) BETWEEN 1 AND 60),
        name_key TEXT NOT NULL, UNIQUE(profile_id,name_key))""")
    db.execute("""CREATE TABLE IF NOT EXISTS collection_books (
        collection_id INTEGER NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
        PRIMARY KEY(collection_id,book_id))""")
    db.execute("CREATE INDEX IF NOT EXISTS collection_by_book ON collection_books(book_id)")


def personal_collections(db, uid):
    items = {}
    for row in db.execute("""SELECT c.id,c.name,b.book_id FROM collections c
            LEFT JOIN collection_books b ON c.id=b.collection_id
            WHERE c.profile_id=? ORDER BY c.id,b.book_id""", (uid,)):
        item = items.setdefault(row["id"], dict(id=row["id"], name=row["name"], books=[]))
        if row["book_id"] is not None:
            item["books"].append(row["book_id"])
    return list(items.values())


@app.post("/api/collections")
def change_collection():
    profile = current_profile()
    if not profile:
        return jsonify(error="Önce giriş yap."), 401
    token = session.get("reading_token")
    if not token or not hmac.compare_digest(token.encode(), request.headers.get("X-Reading-Token", "").encode()):
        return jsonify(error="Oturum değişti. Kitaplığı yenile."), 403
    request.max_content_length = 4096
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="Geçersiz veri."), 400
    op, cid, bid = data.get("action"), data.get("id"), data.get("book")
    uid = profile["id"]
    if op not in ("create","rename","delete","add","remove"):
        return jsonify(error="Geçersiz işlem."), 400
    if op in ("create","rename"):
        name = data.get("name")
        if not isinstance(name,str) or not 1 <= len(name.strip()) <= 60 or not name.strip().isprintable():
            return jsonify(error="Koleksiyon adı 1–60 karakter olmalı."), 400
        name = " ".join(name.split())
        key = name.replace("İ","i").replace("I","ı").casefold()
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        if op != "create" and (type(cid) is not int or not 0 < cid < 2**63 or not db.execute(
                "SELECT 1 FROM collections WHERE id=? AND profile_id=?", (cid,uid)).fetchone()):
            return jsonify(error="Koleksiyon bulunamadı."), 404
        if op in ("create","rename"):
            if db.execute("SELECT 1 FROM collections WHERE profile_id=? AND name_key=? AND id<>?",
                          (uid,key,cid if op=="rename" else 0)).fetchone():
                return jsonify(error="Bu isimde bir koleksiyonun var."), 409
            if op=="create":
                cid = db.execute("INSERT INTO collections(profile_id,name,name_key) VALUES (?,?,?)",
                                 (uid,name,key)).lastrowid
            else:
                db.execute("UPDATE collections SET name=?,name_key=? WHERE id=?", (name,key,cid))
        elif op=="delete":
            db.execute("DELETE FROM collections WHERE id=?", (cid,))
        else:
            if type(bid) is not int or not 0 < bid < 2**63 or not book_exists(db,bid):
                return jsonify(error="Kitap bulunamadı."), 404
            if op=="add":
                db.execute("INSERT OR IGNORE INTO collection_books VALUES (?,?)", (cid,bid))
            else:
                db.execute("DELETE FROM collection_books WHERE collection_id=? AND book_id=?", (cid,bid))
        return jsonify(collections=personal_collections(db,uid))


def init_db():
    migrate_bookmark_names()
    migrate_devices()

    with get_db() as db:

        # Kitaplar
        db.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                author TEXT DEFAULT 'Bilinmiyor',
                description TEXT DEFAULT '',
                filename TEXT NOT NULL,
                category TEXT DEFAULT 'Genel',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        book_columns = [
            row["name"]
            for row in db.execute(
                "PRAGMA table_info(books)"
            ).fetchall()
        ]

        if "category" not in book_columns:
            db.execute("""
                ALTER TABLE books
                ADD COLUMN category TEXT DEFAULT 'Genel'
            """)

        if "description" not in book_columns:
            db.execute("""
                ALTER TABLE books
                ADD COLUMN description TEXT DEFAULT ''
            """)

        if "created_at" not in book_columns:
            db.execute("""
                ALTER TABLE books
                ADD COLUMN created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP
            """)

        ensure_book_fields(db)

        # PDF sayfa metinleri
        db.execute("""
            CREATE TABLE IF NOT EXISTS book_pages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                book_id INTEGER NOT NULL,
                page_number INTEGER NOT NULL,
                text TEXT DEFAULT '',
                FOREIGN KEY (book_id)
                    REFERENCES books(id)
                    ON DELETE CASCADE,
                UNIQUE (book_id, page_number)
            )
        """)

        # Kullanıcı profilleri
        db.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                password_hash TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Eski profiles tablosuna şifre sütunu ekle
        profile_columns = [
            row["name"]
            for row in db.execute(
                "PRAGMA table_info(profiles)"
            ).fetchall()
        ]

        if "password_hash" not in profile_columns:
            db.execute("""
                ALTER TABLE profiles
                ADD COLUMN password_hash TEXT
            """)

        for column, definition in (
            ("email", "TEXT COLLATE NOCASE"),
            ("email_verified", "INTEGER NOT NULL DEFAULT 0"),
            ("role", "TEXT NOT NULL DEFAULT 'member'"),
            ("display_name", "TEXT NOT NULL DEFAULT ''"),
            ("bio", "TEXT NOT NULL DEFAULT ''"),
            ("avatar_png", "BLOB"),
        ):
            if column not in profile_columns:
                db.execute(f"ALTER TABLE profiles ADD COLUMN {column} {definition}")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS profiles_email_unique ON profiles(email COLLATE NOCASE)")
        db.execute("""CREATE TABLE IF NOT EXISTS email_verifications (
            email TEXT PRIMARY KEY COLLATE NOCASE,
            owner TEXT NOT NULL, digest TEXT NOT NULL,
            sent_at INTEGER NOT NULL, expires_at INTEGER NOT NULL,
            attempts INTEGER NOT NULL DEFAULT 0,
            verified INTEGER NOT NULL DEFAULT 0
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS auth_limits (
            key TEXT PRIMARY KEY, window_start INTEGER NOT NULL, count INTEGER NOT NULL
        )""")

        ensure_account_schema(db)
        ensure_devices(db)

        # Okuma konumları
        db.execute("""
            CREATE TABLE IF NOT EXISTS reading_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                page_number INTEGER NOT NULL DEFAULT 1,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (profile_id)
                    REFERENCES profiles(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (book_id)
                    REFERENCES books(id)
                    ON DELETE CASCADE,

                UNIQUE (profile_id, book_id)
            )
        """)

        # Yer imleri
        db.execute("""
            CREATE TABLE IF NOT EXISTS bookmarks (
                label TEXT NOT NULL DEFAULT '',
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER NOT NULL,
                book_id INTEGER NOT NULL,
                page_number INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (profile_id)
                    REFERENCES profiles(id)
                    ON DELETE CASCADE,

                FOREIGN KEY (book_id)
                    REFERENCES books(id)
                    ON DELETE CASCADE,

                UNIQUE (profile_id, book_id, page_number)
            )
        """)

        # Metin vurguları ve okuma notları. profile_id NULL ise yerel/anonim kullanım.
        db.execute("""
            CREATE TABLE IF NOT EXISTS annotations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                profile_id INTEGER,
                guest_key TEXT,
                book_id INTEGER NOT NULL,
                page_number INTEGER NOT NULL,
                kind TEXT NOT NULL CHECK(kind IN ('highlight', 'note')),
                selected_text TEXT NOT NULL DEFAULT '',
                note_text TEXT NOT NULL DEFAULT '',
                rects_json TEXT NOT NULL DEFAULT '[]',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (profile_id) REFERENCES profiles(id) ON DELETE CASCADE,
                FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE
            )
        """)

        db.execute("""CREATE TABLE IF NOT EXISTS reading_states (
            book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
            profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            state TEXT NOT NULL CHECK(state IN ('reading','planned','finished','abandoned')),
            PRIMARY KEY(book_id,profile_id))""")
        db.execute("""CREATE TABLE IF NOT EXISTS book_views (
            book_id INTEGER PRIMARY KEY REFERENCES books(id) ON DELETE CASCADE,
            views INTEGER NOT NULL DEFAULT 0)""")
        db.execute("""CREATE TABLE IF NOT EXISTS book_marks (
            book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE CASCADE,
            profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            kind TEXT NOT NULL CHECK(kind IN ('liked','saved')),
            PRIMARY KEY(book_id,profile_id,kind))""")
        ensure_reading_summary(db)
        ensure_collections(db)
        ensure_statistics(db)
        db.execute("CREATE INDEX IF NOT EXISTS progress_by_book ON reading_progress(book_id)")
        annotation_columns = [row["name"] for row in db.execute("PRAGMA table_info(annotations)").fetchall()]
        if "guest_key" not in annotation_columns:
            db.execute("ALTER TABLE annotations ADD COLUMN guest_key TEXT")


# ==========================================
# 5. YARDIMCI FONKSIYONLAR
# ==========================================

def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def current_profile():

    profile_id = session.get("profile_id")

    if not profile_id:
        return None

    with get_db() as db:
        profile = db.execute("""
            SELECT id, name, email, email_verified, role, session_version, display_name, bio, avatar_png IS NOT NULL AS has_avatar
            FROM profiles
            WHERE id = ?
        """, (profile_id,)).fetchone()

        now = int(time.time())
        device = active_device(db, profile_id, now)
        if not device or not profile or profile["session_version"] != session.get("session_version"):
            session.clear()
            return None
        if now - device["seen"] >= 60:
            session.modified = True
            db.execute("UPDATE device_sessions SET seen=?, expires=? WHERE id=?",
                       (now, now + int(app.permanent_session_lifetime.total_seconds()), device["id"]))
    return profile


def profile_required():

    return current_profile()


def book_exists(db, book_id):

    return db.execute("""
        SELECT id
        FROM books
        WHERE id = ?
    """, (book_id,)).fetchone() is not None


def valid_username(name):

    if not 3 <= len(name) <= 24:
        return False

    return all(
        char.isalnum() or char in "_.-"
        for char in name
    )


# ==========================================
# 6. ANA SAYFA
# ==========================================

@app.route("/")
def index():
    profile = current_profile()
    with get_db() as db:
        fields = "books.*" if profile and profile["role"]=="admin" else "books.id,books.title,books.author,books.category"
        books = db.execute(f"""
            SELECT {fields},
            (SELECT MAX(page_number) FROM book_pages WHERE book_id=books.id) AS pages,
            EXISTS (
                SELECT 1 FROM book_marks m WHERE m.book_id=books.id
                AND m.profile_id=?1 AND m.kind='saved'
            ) AS saved,
            (SELECT state FROM reading_states WHERE book_id=books.id AND profile_id=?1) AS reading_state
            FROM books
            ORDER BY created_at DESC, id DESC
        """, (profile["id"] if profile else None,)).fetchall()

        # Eski, sayfa indeksi eksik kitaplarda mevcut PDF uzunluk önbelleğini kullan.
        shelves = personal_collections(db, profile["id"]) if profile else []
        recent = recent_books(db, profile["id"]) if profile else []
        books = [row if row["pages"] else dict(row, pages=book_length(db, row["id"]))
                 for row in books]

    session.setdefault("reading_token", secrets.token_urlsafe(32))
    if not profile:
        session.setdefault("guest_annotation_key", secrets.token_urlsafe(24))
    if profile and "profile_csrf" not in session:
        session["profile_csrf"] = secrets.token_urlsafe(32)
    if profile and profile["role"] == "admin" and "library_csrf" not in session:
        session["library_csrf"] = secrets.token_urlsafe(32)

    identity = "user:"+str(profile["id"]) if profile else "guest:"+session["guest_annotation_key"]
    queue_secret = hmac.new(app.secret_key.encode(), ("reading-queue:"+identity).encode(),
                            hashlib.sha512).hexdigest()[:88]
    return render_template(
        "index.html", server_epoch=int(time.time()), queue_secret=queue_secret, reading_states=READING_STATES, book_fields=BOOK_FIELDS, collections=shelves,
        books=books,
        recent=recent,
        pdf_limit=PDF_LIMIT,
        profile=profile
    )


# ==========================================
# 7. HESAP OLUSTURMA
# ==========================================

def auth_limit(key, maximum, seconds):
    now = int(time.time())
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM auth_limits WHERE key=?", (key,)).fetchone()
        if row and now - row["window_start"] < seconds:
            if row["count"] >= maximum:
                return False
            db.execute("UPDATE auth_limits SET count=count+1 WHERE key=?", (key,))
        else:
            db.execute("INSERT OR REPLACE INTO auth_limits VALUES (?, ?, 1)", (key, now))
    return True


def code_digest(email, owner, code):
    return hmac.new(app.secret_key.encode(), f"{email}:{owner}:{code}".encode(), hashlib.sha256).hexdigest()


def send_mail(email, subject, body):
    sender = os.getenv("MAIL_USERNAME")
    password = os.getenv("MAIL_PASSWORD")
    if not sender or not password:
        raise RuntimeError("SMTP ayarları eksik")
    message = EmailMessage()
    message["From"] = sender
    message["To"] = email
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP("smtp.gmail.com", 587, timeout=30) as smtp:
        smtp.starttls(context=ssl.create_default_context())
        smtp.login(sender, password)
        smtp.send_message(message)


def send_verification(email, code):
    send_mail(email, "Bibliotheca - E-posta doğrulama",
              f"Doğrulama kodunuz: {code}\nKod 5 dakika geçerlidir.")


app.config["PUBLIC_BASE_URL"] = os.getenv("PUBLIC_BASE_URL", "http://127.0.0.1:5000")
install_recovery(app, get_db, auth_limit, send_mail, current_profile,
                 generate_password_hash, check_password_hash)


@app.before_request
def limit_auth_forms():
    if request.method == "POST" and request.path.startswith(("/api/register", "/api/login", "/api/profile/logout")):
        request.max_content_length = 16384
        if not request.is_json or not isinstance(request.get_json(silent=True), dict):
            return jsonify(error="Geçersiz istek."), 400


@app.post("/api/register/send-code")
def send_code():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    if len(email) > 254 or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}", email):
        return jsonify(error="Geçerli bir e-posta adresi gir."), 400
    if not auth_limit("mail-ip:" + (request.remote_addr or ""), 10, 3600):
        return jsonify(error="Çok fazla istek. Daha sonra tekrar dene."), 429
    owner = session.setdefault("verification_owner", secrets.token_urlsafe(32))
    now = int(time.time())
    code = f"{secrets.randbelow(1000000):06d}"
    digest = code_digest(email, owner, code)
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM profiles WHERE email=?", (email,)).fetchone():
            return jsonify(error="Bu e-posta zaten kayıtlı."), 409
        row = db.execute("SELECT sent_at FROM email_verifications WHERE email=?", (email,)).fetchone()
        if row and now - row["sent_at"] < 60:
            return jsonify(error="Yeni kod için 60 saniye bekle."), 429
        db.execute("DELETE FROM email_verifications WHERE expires_at < ?", (now,))
        db.execute("INSERT OR REPLACE INTO email_verifications VALUES (?, ?, ?, ?, ?, 0, 0)", (email, owner, digest, now, now+300))
    try:
        send_verification(email, code)
    except Exception:
        with get_db() as db:
            db.execute("DELETE FROM email_verifications WHERE email=? AND digest=?", (email, digest))
        return jsonify(error="E-posta gönderilemedi. SMTP ayarlarını kontrol et."), 503
    return jsonify(success=True)


@app.post("/api/register/verify-code")
def verify_code():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    code = str(data.get("code", ""))
    owner = session.get("verification_owner", "")
    now = int(time.time())
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT * FROM email_verifications WHERE email=? AND owner=?", (email, owner)).fetchone()
        if not row or row["expires_at"] <= now or row["attempts"] >= 5 or row["verified"]:
            return jsonify(error="Kod geçersiz. Yeni kod iste."), 400
        if not hmac.compare_digest(row["digest"], code_digest(email, owner, code)):
            db.execute("UPDATE email_verifications SET attempts=attempts+1 WHERE email=?", (email,))
            return jsonify(error="Doğrulama kodu yanlış."), 400
        db.execute("UPDATE email_verifications SET verified=1, expires_at=? WHERE email=?", (now+600, email))
    return jsonify(success=True)


@app.post("/api/register")
def register():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    name = str(data.get("name", "")).strip()
    password = str(data.get("password", ""))
    if not valid_username(name) or not 8 <= len(password) <= 128:
        return jsonify(error="Kullanıcı adı 3-24, şifre 8-128 karakter olmalı."), 400
    owner = session.get("verification_owner", "")
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        row = db.execute("SELECT 1 FROM email_verifications WHERE email=? AND owner=? AND verified=1 AND expires_at>?", (email, owner, int(time.time()))).fetchone()
        if not row:
            return jsonify(error="Önce e-posta adresini doğrula."), 403
        if db.execute("SELECT 1 FROM profiles WHERE name=? COLLATE NOCASE OR email=?", (name, email)).fetchone():
            return jsonify(error="Kullanıcı adı veya e-posta zaten kayıtlı."), 409
        cursor = db.execute("INSERT INTO profiles(name,password_hash,email,email_verified,role) VALUES (?,?,?,1,'member')", (name,password, email))
        profile_id = cursor.lastrowid
        db.execute("DELETE FROM email_verifications WHERE email=?", (email,))
        start_device(db, session, profile_id, 0, request.user_agent.string)
        account_event(db, profile_id, "Hesap oluşturuldu")
    return jsonify(success=True, profile={"id":profile_id,"name":name,"role":"member"})


# ==========================================
# 8. HESABA GIRIS
# ==========================================

@app.errorhandler(sqlite3.OperationalError)
def database_error(error):
    code = getattr(error, "sqlite_errorcode", 0) & 255
    if code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
        message = "Veritabanı meşgul. DB Browser açıksa veritabanını kapatıp tekrar dene."
        body = jsonify(error=message) if request.path.startswith("/api/") else message
        return body, 503, {"Retry-After":"5", "Cache-Control":"no-store"}
    app.logger.exception("SQLite işlemi tamamlanamadı.")
    if request.path.startswith("/api/"):
        return jsonify(error="Veritabanı işlemi tamamlanamadı."), 500
    return "Veritabanı işlemi tamamlanamadı.", 500


@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    password = str(data.get("password", ""))

    if not name or not password:
        return jsonify({
            "error": "Kullanıcı adı ve şifre gerekli."
        }), 400

    if not auth_limit("login-ip:" + (request.remote_addr or ""), 30, 900):
        return jsonify(error="Çok fazla giriş denemesi."), 429

    with get_db() as db:

        profile = db.execute("""
            SELECT id, name, password_hash, role, session_version
            FROM profiles
            WHERE name = ? COLLATE NOCASE OR (email = ? COLLATE NOCASE AND email_verified = 1)
        """, (name, name)).fetchone()

    if (
        profile is None
        or not profile["password_hash"]
        or not(profile["password_hash"] == password)
    ):
        with get_db() as db:
            account_event(db, profile["id"] if profile else None, "Başarısız giriş")
        return jsonify({
            "error": "Kullanıcı adı veya şifre hatalı."
        }), 401

    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM profiles WHERE id=? AND session_version=?",
                          (profile["id"], profile["session_version"])).fetchone():
            return jsonify(error="Hesap değişti. Tekrar giriş yap."), 403
        if db.execute("""SELECT 1 FROM account_suspensions WHERE profile_id=?
                         AND (until_ts=0 OR until_ts>?)""", (profile["id"], int(time.time()))).fetchone():
            account_event(db, profile["id"], "Askı nedeniyle giriş reddedildi")
            return jsonify(error="Hesabın askıya alındı. Yöneticiyle iletişime geç."), 403
        start_device(db, session, profile["id"], profile["session_version"], request.user_agent.string)
        account_event(db, profile["id"], "Giriş yapıldı")

    return jsonify({
        "success": True,
        "profile": {
            "id": profile["id"],
            "name": profile["name"],
            "role": profile["role"]
        }
    })


# ==========================================
# 9. OTURUM BILGISI VE CIKIS
# ==========================================

@app.route("/api/profile", methods=["GET"])
def get_profile():

    profile = current_profile()

    if profile is None:
        return jsonify({
            "profile": None
        })

    return jsonify({
        "profile": {
            "id": profile["id"],
            "name": profile["name"],
            "role": profile["role"]
        }
    })


# Hesap güvenliği ve yönetici paneli
@app.after_request
def private_account_data(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    if request.path.startswith("/api/") or request.endpoint in {
        "index", "settings", "management", "account_action", "save_profile", "profile_photo"
    }:
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Frame-Options"] = "DENY"
    return response


def account_result(message, success=False, admin=False):
    flash(message, "success" if success else "error")
    return redirect(url_for("management" if admin else "settings"), code=303)


@app.template_filter("session_date")
def session_date(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).strftime("%d.%m.%Y %H:%M UTC")


@app.get("/hesap")
def settings():
    profile = current_profile()
    if not profile:
        return redirect(url_for("index"))
    token = session.setdefault("profile_csrf", secrets.token_urlsafe(32))
    now = int(time.time())
    with get_db() as db:
        pending = db.execute("""SELECT email, sent_at, expires_at, attempts FROM email_changes
            WHERE profile_id=? AND owner=? AND expires_at>? AND attempts<5""",
            (profile["id"], token, now)).fetchone()
        devices = db.execute("""SELECT id, device, created, seen, digest=? AS here
            FROM device_sessions WHERE profile_id=? AND expires>?
            ORDER BY here DESC, seen DESC, id DESC""",
            (device_digest(session), profile["id"], now)).fetchall()
    return render_template("settings.html", profile=profile, pending=pending, devices=devices,
                           remaining=max(0, pending["sent_at"]+60-now) if pending else 0,
                           management=False)


@app.get("/yonetim")
def management():
    profile = current_profile()
    if not profile or profile["role"] != "admin":
        return "Bu sayfayı yalnızca yöneticiler açabilir.", 403
    session.setdefault("profile_csrf", secrets.token_urlsafe(32))
    with get_db() as db:
        now = int(time.time())
        members = db.execute("""SELECT p.id, name, display_name, email, email_verified, role, s.until_ts
            FROM profiles p LEFT JOIN account_suspensions s
            ON s.profile_id=p.id AND (s.until_ts=0 OR s.until_ts>?)
            ORDER BY role, name COLLATE NOCASE""", (now,)).fetchall()
        sessions = {}
        for row in db.execute("""SELECT id, profile_id, device, created, seen,
                                 CASE WHEN created>? THEN login_ip END AS login_ip,
                                 digest=? AS here FROM device_sessions
                                 WHERE expires>? ORDER BY seen DESC""", (now-30*86400, device_digest(session), now)):
            sessions.setdefault(row["profile_id"], []).append(row)
        books = db.execute("SELECT count(*) FROM books").fetchone()[0]
        events = db.execute("""SELECT e.event,e.ip,e.device,e.created,p.name AS actor,t.name AS target
            FROM account_events e LEFT JOIN profiles p ON p.id=e.profile_id
            LEFT JOIN profiles t ON t.id=e.target_id
            WHERE e.created>? ORDER BY e.id DESC LIMIT 100""", (int(time.time())-30*86400,)).fetchall()
    return render_template("settings.html", profile=profile, management=True, members=members, events=events, sessions=sessions,
                           admins=sum(m["role"] == "admin" for m in members), books=books)


def request_email_change(profile, token):
    email = request.form.get("email", "").strip().lower()
    if len(email) > 254 or not re.fullmatch(r"[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}", email):
        return account_result("Geçerli bir e-posta adresi gir.")
    uid = profile["id"]
    if not auth_limit("change-mail:" + str(uid), 10, 3600):
        return account_result("Saatlik kod gönderme sınırına ulaştın.")
    now = int(time.time())
    code = f"{secrets.randbelow(1000000):06d}"
    digest = code_digest(email, "change:" + token, code)
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM profiles WHERE id=? AND session_version=?",
                          (uid, profile["session_version"])).fetchone():
            return "Lütfen tekrar giriş yap.", 403
        if db.execute("SELECT 1 FROM profiles WHERE email=?", (email,)).fetchone():
            return account_result("Bu adres zaten kullanılıyor.")
        db.execute("DELETE FROM email_changes WHERE expires_at<=?", (now,))
        if db.execute("SELECT 1 FROM email_changes WHERE (profile_id=? OR email=?) AND sent_at>?",
                      (uid, email, now-60)).fetchone():
            return account_result("Yeni kod için önceki gönderimden itibaren 60 saniye bekle.")
        db.execute("""INSERT OR REPLACE INTO email_changes
            (profile_id, email, owner, digest, sent_at, expires_at, attempts) VALUES(?,?,?,?,?,?,0)""",
            (uid, email, token, digest, now, now+300))
    try:
        send_verification(email, code)
    except Exception:
        with get_db() as db:
            db.execute("DELETE FROM email_changes WHERE profile_id=? AND digest=?", (uid, digest))
        return account_result("Kod gönderilemedi. Adresini kontrol edip tekrar dene.")
    return account_result("Yeni e-posta adresine doğrulama kodu gönderildi.", True)


def verify_new_email(db, uid, token):
    row = db.execute("SELECT * FROM email_changes WHERE profile_id=? AND owner=?", (uid, token)).fetchone()
    if not row or row["expires_at"] <= int(time.time()) or row["attempts"] >= 5:
        return account_result("Kod geçersiz veya süresi dolmuş. Yeni kod iste.")
    code = request.form.get("code", "").strip()
    if not hmac.compare_digest(row["digest"], code_digest(row["email"], "change:" + token, code)):
        db.execute("UPDATE email_changes SET attempts=attempts+1 WHERE profile_id=?", (uid,))
        left = 4-row["attempts"]
        return account_result(f"Kod hatalı. Kalan deneme hakkı {left}." if left else "Deneme hakkın bitti. Yeni kod iste.")
    if db.execute("SELECT 1 FROM profiles WHERE email=?", (row["email"],)).fetchone():
        db.execute("DELETE FROM email_changes WHERE profile_id=?", (uid,))
        return account_result("Bu adres artık kullanılıyor. Başka bir adres seç.")
    db.execute("UPDATE profiles SET email=?, email_verified=1 WHERE id=?", (row["email"], uid))
    db.execute("DELETE FROM email_verifications WHERE email=?", (row["email"],))


def update_role(db, uid):
    target = request.form.get("target", type=int)
    role = request.form.get("role")
    if not target or target == uid or role not in ("admin", "member") or not 0 < target < 2**63:
        return account_result("Bu rol değişikliğine izin verilmiyor.", admin=True)
    row = db.execute("SELECT name,role,email_verified FROM profiles WHERE id=?", (target,)).fetchone()
    if not row or row["role"] == role or (role == "admin" and not row["email_verified"]):
        return account_result("Kullanıcıyı ve doğrulama durumunu kontrol et.", admin=True)
    db.execute("UPDATE profiles SET role=?,session_version=session_version+1 WHERE id=?", (role, target))
    db.execute("DELETE FROM email_changes WHERE profile_id=?", (target,))
    account_event(db, uid, "Yönetici yapıldı" if role=="admin" else "Yönetici yetkisi kaldırıldı", target)
    return account_result(f"{row['name']} için rol güncellendi. Kullanıcı yeniden giriş yapmalı.", True, True)


def moderate_account(db, uid):
    target = request.form.get("target", type=int)
    op = request.form.get("operation")
    now = int(time.time())
    if not target or not 0 < target < 2**63 or target == uid:
        return "Geçersiz hesap.", 400
    member = db.execute("SELECT name FROM profiles WHERE id=?", (target,)).fetchone()
    if not member:
        return "Hesap bulunamadı.", 404
    if op == "single":
        sid = request.form.get("device", type=int)
        if not sid or not 0 < sid < 2**63:
            return "Geçersiz oturum.", 400
        if not db.execute("DELETE FROM device_sessions WHERE id=? AND profile_id=? AND expires>?",
                          (sid, target, now)).rowcount:
            return account_result("Bu hesapta böyle bir açık oturum yok.", admin=True)
        event = "Yönetici bir oturumu kapattı"
    elif op == "all":
        db.execute("DELETE FROM device_sessions WHERE profile_id=?", (target,))
        event = "Yönetici tüm oturumları kapattı"
    elif op == "suspend":
        duration = request.form.get("duration")
        options = {"hour": (3600, "1 saat"), "day": (86400, "1 gün"),
                   "week": (604800, "7 gün"), "month": (2592000, "30 gün"),
                   "permanent": (0, "süresiz")}
        if duration not in options:
            return "Geçersiz askı süresi.", 400
        seconds, label = options[duration]
        if not db.execute("""INSERT INTO account_suspensions(profile_id,until_ts) VALUES (?,?)
                ON CONFLICT(profile_id) DO UPDATE SET until_ts=excluded.until_ts
                WHERE until_ts>0 AND until_ts<=?""", (target, now+seconds if seconds else 0, now)).rowcount:
            return account_result("Hesap zaten askıda. Önce askıyı kaldır.", admin=True)
        # drop_old_sessions tetikleyicisi tüm cihazları aynı işlemde kapatır.
        db.execute("UPDATE profiles SET session_version=session_version+1 WHERE id=?", (target,))
        db.execute("DELETE FROM email_changes WHERE profile_id=?", (target,))
        event = "Hesap askıya alındı · " + label
    elif op == "restore":
        if not db.execute("DELETE FROM account_suspensions WHERE profile_id=?", (target,)).rowcount:
            return account_result("Hesap askıda değil.", admin=True)
        event = "Hesap askısı kaldırıldı"
    else:
        return "Geçersiz işlem.", 400
    account_event(db, uid, event, target)
    return account_result(f"@{member['name']} · {event}.", True, True)


@app.post("/hesap/<action>")
def account_action(action):
    request.max_content_length = 16384
    profile = current_profile()
    admin = action in ("rol", "moderasyon")
    if not profile or (admin and profile["role"] != "admin"):
        return "Bu işlem için yetkin yok.", 403
    token = session.get("profile_csrf")
    if not token or not hmac.compare_digest(token.encode(), request.form.get("csrf", "").encode()):
        return "Sayfayı yenileyip tekrar dene.", 403
    uid = profile["id"]
    if action not in ("moderasyon", "rol", "sifre", "kod", "dogrula", "oturumlar", "oturum-kapat"):
        return "İşlem bulunamadı.", 404
    if action != "dogrula":
        if not auth_limit("reauth:" + str(uid), 15, 900):
            return account_result("Çok fazla deneme yaptın. 15 dakika sonra tekrar dene.", admin=admin)
        password = request.form.get("current", "")
        with get_db() as db:
            auth = db.execute("SELECT password_hash FROM profiles WHERE id=?", (uid,)).fetchone()
        if not auth or not auth[0] or not 1 <= len(password) <= 128 or not check_password_hash(auth[0], password):
            return account_result("Mevcut şifre hatalı.", admin=admin)
    if action == "kod":
        return request_email_change(profile, token)
    if action == "sifre":
        new = request.form.get("new", "")
        if not 8 <= len(new) <= 128 or new == password or new != request.form.get("repeat"):
            return account_result("Yeni şifreler eşleşmeli, 8–128 karakter olmalı ve eski şifreden farklı olmalı.")
        password_hash = new
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        live = db.execute("SELECT role FROM profiles WHERE id=? AND session_version=?",
                          (uid, profile["session_version"])).fetchone()
        device = active_device(db, uid, int(time.time()))
        if not device or not live or (admin and live[0] != "admin"):
            return "Oturum değişti. Tekrar giriş yap.", 403
        if action == "moderasyon":
            return moderate_account(db, uid)
        if action == "oturumlar":
            db.execute("DELETE FROM device_sessions WHERE profile_id=? AND id<>?",
                       (uid, device["id"]))
            account_event(db, uid, "Diğer oturumlar kapatıldı")
            return account_result("Diğer oturumlar kapatıldı. Bu cihaz açık kaldı.", True)
        if action == "oturum-kapat":
            target = request.form.get("target", "")
            if not re.fullmatch(r"[1-9][0-9]{0,17}", target) or int(target) == device["id"]:
                return "Geçersiz oturum seçimi.", 400
            deleted = db.execute("DELETE FROM device_sessions WHERE id=? AND profile_id=?",
                                 (int(target), uid))
            if not deleted.rowcount:
                return account_result("Bu oturum artık açık değil.")
            account_event(db, uid, "Tek oturum kapatıldı")
            return account_result("Seçilen oturum kapatıldı.", True)
        if admin:
            return update_role(db, uid)
        if action == "dogrula":
            error = verify_new_email(db, uid, token)
            if error is not None:
                return error
        elif action == "sifre":
            db.execute("UPDATE profiles SET password_hash=? WHERE id=?", (password_hash, uid))
        db.execute("UPDATE profiles SET session_version=session_version+1 WHERE id=?", (uid,))
        db.execute("DELETE FROM email_changes WHERE profile_id=?", (uid,))
        start_device(db, session, uid, profile["session_version"] + 1, request.user_agent.string)
        account_event(db, uid, "Şifre değiştirildi" if action=="sifre" else "E-posta değiştirildi")
    message = {"sifre":"Şifren değiştirildi. ", "dogrula":"E-posta adresin güncellendi. "}
    return account_result(message[action] + "Diğer oturumlar kapatıldı.", True)



@app.get("/profil/fotograf")
def profile_photo():
    profile = current_profile()
    if not profile:
        return "", 401
    with get_db() as db:
        row = db.execute("SELECT avatar_png FROM profiles WHERE id=?", (profile["id"],)).fetchone()
    if not row or not row["avatar_png"]:
        return "", 404
    return row["avatar_png"], 200, {
        "Content-Type": "image/png",
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff"
    }


@app.post("/profil")
def save_profile():
    request.max_content_length = 512 * 1024
    profile = current_profile()
    token = session.get("profile_csrf")
    if not profile or not token or not hmac.compare_digest(token.encode(), request.form.get("profile_csrf", "").encode()):
        return "Oturumu yenileyip tekrar dene.", 403
    display = request.form.get("display_name", "").strip()
    bio = request.form.get("bio", "").strip()
    if len(display) > 48 or len(bio) > 300:
        return "Görünen ad 48, biyografi 300 karakteri geçemez.", 400
    action = request.form.get("photo_action", "keep")
    if action not in ("keep", "replace", "remove"):
        return "Geçersiz fotoğraf işlemi.", 400
    photo = None
    if action == "replace":
        # Tarayıcı yalnızca kırpılmış RGB piksellerini gönderir.
        size = 256 * 256 * 3
        upload = request.files.get("pixels")
        raw = upload.stream.read(size + 1) if upload else b""
        if len(raw) != size:
            return "Fotoğraf alınamadı. Lütfen yeniden seç.", 400
        photo = pymupdf.Pixmap(pymupdf.csRGB, 256, 256, raw, False).tobytes("png")
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        if not active_device(db, profile["id"], int(time.time())):
            return "Oturum değişti. Tekrar giriş yap.", 403
        updated = db.execute("UPDATE profiles SET display_name=?, bio=? WHERE id=? AND session_version=?",
                             (display, bio, profile["id"], profile["session_version"]))
        if updated.rowcount != 1:
            return "Oturum değişti. Tekrar giriş yap.", 403
        if action != "keep":
            db.execute("UPDATE profiles SET avatar_png=? WHERE id=?", (photo, profile["id"]))
    flash("Profilin güncellendi.", "success")
    return redirect(url_for("index"))


@app.route("/api/profile/logout", methods=["POST"])
def logout_profile():
    token = session.get("reading_token")
    if not token or not hmac.compare_digest(token.encode(), request.headers.get("X-Reading-Token","").encode()):
        return jsonify(error="Sayfayı yenileyip tekrar dene."), 403
    with get_db() as db:
        if db.execute("DELETE FROM device_sessions WHERE digest=?", (device_digest(session),)).rowcount:
            account_event(db, session["profile_id"], "Çıkış yapıldı")
    session.clear()

    return jsonify({
        "success": True
    })


# ==========================================
# 10. OKUMA KONUMU
# ==========================================

READING_ENDPOINTS = {
    "get_book_state", "save_reading_progress", "get_bookmarks", "add_bookmark",
    "rename_bookmark", "edit_note", "delete_bookmark", "book_annotations", "delete_annotation", "recent_fragment"
}


@app.before_request
def check_reader_session():
    if request.endpoint not in READING_ENDPOINTS:
        return
    # Oturum başka sekmede değişmişse eski sayfa yeni hesap adına işlem yapamaz.
    current_profile()
    token = session.get("reading_token")
    if not token or not hmac.compare_digest(token.encode(), request.headers.get("X-Reading-Token", "").encode()):
        return jsonify(error="Oturum değişti. Kitaplığı yenile."), 403
    if request.method == "PATCH":
        request.max_content_length = 64 * 1024
    if request.method == "POST":
        request.max_content_length = 256 * 1024
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Geçersiz veri."), 400
        key = "page_number" if request.endpoint == "book_annotations" else "page"
        page = data.get(key)
        if type(page) is not int or not 1 <= page <= 2147483647:
            return jsonify(error="Geçersiz sayfa."), 400
        with get_db() as db:
            total = book_length(db, request.view_args["book_id"])
        if total and page > total:
            return jsonify(error="Bu sayfa kitapta yok."), 400


@app.after_request
def private_reader(response):
    if request.endpoint in READING_ENDPOINTS:
        response.headers["Cache-Control"] = "private, no-store"
    return response


@lru_cache(maxsize=256)
def pdf_length(path, modified):
    with pymupdf.open(str(path)) as pdf:
        return pdf.page_count


def book_length(db, book_id):
    count = db.execute("SELECT MAX(page_number) FROM book_pages WHERE book_id=?", (book_id,)).fetchone()[0]
    if count:
        return count
    row = db.execute("SELECT filename FROM books WHERE id=?", (book_id,)).fetchone()
    if row:
        path = BOOKS_DIR / row["filename"]
        try:
            return pdf_length(path, path.stat().st_mtime_ns)
        except (OSError, RuntimeError, ValueError):
            pass
    return None


def reading_summary(db, uid, book_id):
    if uid is None:
        return None
    row = db.execute("""
        SELECT p.first_read_at, p.updated_at AS last_read_at,
               (SELECT COUNT(*) FROM bookmarks WHERE profile_id=:uid AND book_id=:book) AS bookmarks,
               (SELECT COUNT(*) FROM annotations WHERE profile_id=:uid AND book_id=:book AND kind='note') AS notes,
               (SELECT COUNT(*) FROM annotations WHERE profile_id=:uid AND book_id=:book AND kind='highlight') AS highlights
        FROM (SELECT 1) AS base LEFT JOIN reading_progress p
        ON p.profile_id=:uid AND p.book_id=:book
    """, {"uid": uid, "book": book_id}).fetchone()
    return dict(row)


@app.post("/api/book/<int:book_id>/details")
def book_details(book_id):
    profile = current_profile()
    uid = profile["id"] if profile else None
    token = session.get("reading_token")
    if not token or not hmac.compare_digest(token.encode(), request.headers.get("X-Reading-Token", "").encode()):
        return jsonify(error="Kitaplığı yenile ve tekrar dene."), 403
    action = request.args.get("action", "view")
    if action not in ("view", "liked", "saved", "state"):
        return jsonify(error="Geçersiz işlem."), 400
    if action != "view" and not uid:
        return jsonify(error="Önce giriş yapmalısın."), 401
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        book = db.execute("SELECT description,filename,publisher,publication_year,translator,language,isbn FROM books WHERE id=?", (book_id,)).fetchone()
        if not book:
            return jsonify(error="Kitap bulunamadı."), 404
        if action == "view":
            db.execute("""INSERT INTO book_views(book_id,views) VALUES (?,1)
                ON CONFLICT(book_id) DO UPDATE SET views=views+1""", (book_id,))
        elif action == "state":
            state = request.args.get("value")
            if state == "":
                db.execute("DELETE FROM reading_states WHERE book_id=? AND profile_id=?", (book_id, uid))
            elif state in READING_STATES:
                db.execute("""INSERT INTO reading_states(book_id,profile_id,state) VALUES (?,?,?)
                    ON CONFLICT(book_id,profile_id) DO UPDATE SET state=excluded.state""",
                    (book_id, uid, state))
            else:
                return jsonify(error="Geçersiz okuma durumu."), 400
        elif request.args.get("value") == "1":
            db.execute("INSERT OR IGNORE INTO book_marks VALUES (?,?,?)", (book_id,uid,action))
        elif request.args.get("value") == "0":
            db.execute("DELETE FROM book_marks WHERE book_id=? AND profile_id=? AND kind=?", (book_id,uid,action))
        else:
            return jsonify(error="Geçersiz seçim."), 400
        counts = db.execute("""SELECT
            (SELECT state FROM reading_states WHERE book_id=:b AND profile_id=:u) AS reading_state,
            (SELECT views FROM book_views WHERE book_id=:b) AS views,
            (SELECT count(*) FROM book_marks WHERE book_id=:b AND kind='liked') AS likes,
            (SELECT count(*) FROM reading_progress WHERE book_id=:b) AS readers,
            (SELECT page_number FROM reading_progress WHERE book_id=:b AND profile_id=:u) AS page""",
            {"b":book_id,"u":uid}).fetchone()
        marks = [row[0] for row in db.execute("SELECT kind FROM book_marks WHERE book_id=? AND profile_id=?", (book_id,uid))]
        summary = reading_summary(db, uid, book_id)
        db.commit()
        try:
            size = (BOOKS_DIR / book["filename"]).stat().st_size
        except OSError:
            size = None
        return jsonify(**dict(counts), marks=marks, description=book["description"],
                       total=book_length(db,book_id), file_bytes=size, summary=summary,
                       publication={key:book[key] for key in BOOK_FIELDS})


def recent_books(db, uid):
    rows = db.execute("""SELECT b.id, b.title, b.author, p.page_number, p.updated_at,
        (SELECT MAX(page_number) FROM book_pages WHERE book_id=b.id) AS total
        FROM reading_progress p JOIN books b ON b.id=p.book_id
        WHERE p.profile_id=? ORDER BY p.updated_at DESC, p.id DESC""", (uid,)).fetchall()
    return [row if row["total"] else dict(row, total=book_length(db,row["id"])) for row in rows]


@app.get("/api/okuma-gecmisi")
def recent_fragment():
    profile = current_profile()
    if not profile:
        return jsonify(error="Giriş yapmalısın."), 401
    with get_db() as db:
        recent = recent_books(db, profile["id"])
    return render_template("recent.html", recent=recent)


@app.route("/api/book/<int:book_id>/state", methods=["GET"])
def get_book_state(book_id):

    profile = profile_required()

    if profile is None:
        return jsonify({
            "error": "Önce hesabına giriş yapmalısın."
        }), 401

    with get_db() as db:

        if not book_exists(db, book_id):
            return jsonify({
                "error": "Kitap bulunamadı."
            }), 404

        progress = db.execute("""
            SELECT page_number, updated_at
            FROM reading_progress
            WHERE profile_id = ?
            AND book_id = ?
        """, (
            profile["id"],
            book_id
        )).fetchone()

        bookmarks = db.execute("""
            SELECT page_number, label
            FROM bookmarks
            WHERE profile_id = ?
            AND book_id = ?
            ORDER BY page_number ASC
        """, (
            profile["id"],
            book_id
        )).fetchall()

    return jsonify({
        "version": progress["updated_at"] if progress else None,
        "progress": progress["page_number"] if progress else 1,
        "labels": {str(r["page_number"]): r["label"] for r in bookmarks if r["label"]},
        "bookmarks": [
            item["page_number"]
            for item in bookmarks
        ]
    })


@app.route("/api/book/<int:book_id>/progress", methods=["POST"])
def save_reading_progress(book_id):

    profile = profile_required()

    if profile is None:
        return jsonify({
            "error": "Önce hesabına giriş yapmalısın."
        }), 401

    data = request.get_json(silent=True) or {}

    try:
        page_number = int(data.get("page"))
    except (TypeError, ValueError):
        return jsonify({
            "error": "Geçersiz sayfa numarası."
        }), 400

    if page_number < 1:
        return jsonify({
            "error": "Sayfa numarası geçersiz."
        }), 400

    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        if not book_exists(db, book_id):
            return jsonify(error="Kitap bulunamadı."), 404
        row = db.execute("SELECT updated_at FROM reading_progress WHERE profile_id=? AND book_id=?",
                         (profile["id"], book_id)).fetchone()
        if data.get("version") != (row["updated_at"] if row else None):
            return jsonify(error="Başka cihazda konum değişti. Kitabı yeniden aç."), 409
        version = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")
        db.execute("""INSERT INTO reading_progress (profile_id,book_id,page_number,updated_at,first_read_at)
            VALUES (?,?,?,?,?) ON CONFLICT(profile_id,book_id) DO UPDATE SET
            page_number=excluded.page_number, updated_at=excluded.updated_at""",
            (profile["id"], book_id, page_number, version, version))
    return jsonify(success=True, page=page_number, version=version)


# ==========================================
# 11. YER IMLERI
# ==========================================

@app.route("/api/book/<int:book_id>/bookmarks", methods=["GET"])
def get_bookmarks(book_id):

    profile = profile_required()

    if profile is None:
        return jsonify({
            "error": "Önce hesabına giriş yapmalısın."
        }), 401

    with get_db() as db:

        if not book_exists(db, book_id):
            return jsonify({
                "error": "Kitap bulunamadı."
            }), 404

        rows = db.execute("""
            SELECT page_number, label
            FROM bookmarks
            WHERE profile_id = ?
            AND book_id = ?
            ORDER BY page_number ASC
        """, (
            profile["id"],
            book_id
        )).fetchall()

    return jsonify({
        "labels": {str(r["page_number"]): r["label"] for r in rows if r["label"]},
        "bookmarks": [
            row["page_number"]
            for row in rows
        ]
    })


@app.route("/api/book/<int:book_id>/bookmarks", methods=["POST"])
def add_bookmark(book_id):

    profile = profile_required()

    if profile is None:
        return jsonify({
            "error": "Önce hesabına giriş yapmalısın."
        }), 401

    data = request.get_json(silent=True) or {}

    try:
        page_number = int(data.get("page"))
    except (TypeError, ValueError):
        return jsonify({
            "error": "Geçersiz sayfa numarası."
        }), 400

    if page_number < 1:
        return jsonify({
            "error": "Sayfa numarası geçersiz."
        }), 400

    with get_db() as db:

        if not book_exists(db, book_id):
            return jsonify({
                "error": "Kitap bulunamadı."
            }), 404

        db.execute("""
            INSERT OR IGNORE INTO bookmarks
                (profile_id, book_id, page_number)

            VALUES (?, ?, ?)
        """, (
            profile["id"],
            book_id,
            page_number
        ))

    return jsonify({
        "success": True,
        "page": page_number
    })


@app.route(
    "/api/book/<int:book_id>/bookmarks/<int:page_number>",
    methods=["DELETE"]
)
def delete_bookmark(book_id, page_number):

    profile = profile_required()

    if profile is None:
        return jsonify({
            "error": "Önce hesabına giriş yapmalısın."
        }), 401

    with get_db() as db:

        db.execute("""
            DELETE FROM bookmarks
            WHERE profile_id = ?
            AND book_id = ?
            AND page_number = ?
        """, (
            profile["id"],
            book_id,
            page_number
        ))

    return jsonify({
        "success": True
    })


# ==========================================
# 12. PDF YUKLEME
# ==========================================

def valid_annotation_rect(rect):
    if not isinstance(rect, dict):
        return False
    for name in ("x", "y", "w", "h"):
        value = rect.get(name)
        if type(value) not in (int, float) or not 0 <= value <= 1:
            return False
    color = rect.get("color", "#EF4444")
    return (rect["w"] > 0 and rect["h"] > 0 and isinstance(color, str)
            and re.fullmatch(r"#[a-fA-F0-9]{6}", color) is not None)


@app.route("/api/book/<int:book_id>/annotations", methods=["GET", "POST"])
def book_annotations(book_id):
    profile = current_profile()
    profile_id = profile["id"] if profile else None
    guest_key = None
    if profile_id is None:
        guest_key = session.setdefault("guest_annotation_key", secrets.token_urlsafe(24))
    with get_db() as db:
        if not book_exists(db, book_id):
            return jsonify({"error": "Kitap bulunamadı."}), 404
        if request.method == "GET":
            if profile_id is None:
                rows = db.execute("""SELECT id, page_number, kind, selected_text, note_text, rects_json, created_at
                    FROM annotations WHERE book_id = ? AND profile_id IS NULL AND guest_key = ? ORDER BY page_number, id""", (book_id, guest_key)).fetchall()
            else:
                rows = db.execute("""SELECT id, page_number, kind, selected_text, note_text, rects_json, created_at
                    FROM annotations WHERE book_id = ? AND profile_id = ? ORDER BY page_number, id""", (book_id, profile_id)).fetchall()
            items = []
            for row in rows:
                item = dict(row)
                try: item["rects"] = json.loads(item.pop("rects_json") or "[]")
                except Exception: item["rects"] = []
                rects = item["rects"]
                item["rects"] = [r for r in rects if valid_annotation_rect(r)] if isinstance(rects, list) else []
                items.append(item)
            return jsonify({"annotations": items})

        data = request.get_json(silent=True) or {}
        kind = str(data.get("kind", "")).strip()
        selected_text = str(data.get("selected_text", "")).strip()[:5000]
        note_text = str(data.get("note_text", "")).strip()[:5000]
        try: page_number = int(data.get("page_number", 0))
        except (TypeError, ValueError): page_number = 0
        rects = data.get("rects", [])
        if kind not in ("highlight", "note") or page_number < 1 or (not selected_text and not note_text):
            return jsonify({"error": "Not veya vurgulama bilgisi geçersiz."}), 400
        if not isinstance(rects, list) or not all(valid_annotation_rect(r) for r in rects):
            return jsonify(error="Vurgulama alanı geçersiz."), 400
        rects = rects[:100]
        rects_json = json.dumps(rects, ensure_ascii=False)
        request_id = data.get("request_id")
        if request_id is not None:
            if not isinstance(request_id,str) or not re.fullmatch("[a-f0-9]{32}",request_id):
                return jsonify(error="Geçersiz kayıt kimliği."), 400
            owner = "user:"+str(profile_id) if profile_id else "guest:"+hashlib.sha256(guest_key.encode()).hexdigest()
            db.execute("BEGIN IMMEDIATE")
            prior = db.execute("""SELECT annotation_id FROM annotation_requests
                WHERE book_id=? AND owner=? AND request_id=?""",(book_id,owner,request_id)).fetchone()
            if prior:
                return jsonify(success=True,id=prior[0],repeated=True)
        cursor = db.execute("""INSERT INTO annotations
            (profile_id, guest_key, book_id, page_number, kind, selected_text, note_text, rects_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (profile_id, guest_key, book_id, page_number, kind, selected_text, note_text, rects_json))
        new_id = cursor.lastrowid
        if request_id is not None:
            db.execute("INSERT INTO annotation_requests VALUES(?,?,?,?)",
                       (book_id,owner,request_id,new_id))
        return jsonify({"success": True, "id": new_id})


@app.patch("/api/book/<int:book_id>/bookmarks/<int:page_number>")
def rename_bookmark(book_id, page_number):
    owner = current_profile()
    if not owner:
        return jsonify(error="Önce giriş yapmalısın."), 401
    data = request.get_json(silent=True)
    label = data.get("label") if isinstance(data, dict) else None
    if not isinstance(label, str) or len(label) > 80 or len(label.splitlines()) > 1:
        return jsonify(error="Yer imi adı en fazla 80 karakter ve tek satır olmalı."), 400
    with get_db() as db:
        changed = db.execute("""UPDATE bookmarks SET label=?
            WHERE profile_id=? AND book_id=? AND page_number=?""",
            (label.strip(), owner["id"], book_id, page_number))
        if not changed.rowcount:
            return jsonify(error="Yer imi bulunamadı."), 404
    return jsonify(label=label.strip())


@app.patch("/api/annotations/<int:annotation_id>")
def edit_note(annotation_id):
    profile = current_profile()
    data = request.get_json(silent=True)
    note = data.get("note_text") if isinstance(data, dict) else None
    if not isinstance(note, str) or not note.strip() or len(note) > 5000:
        return jsonify(error="Not 1 ile 5000 karakter arasında olmalı."), 400
    if profile:
        owner, value = "profile_id = ?", profile["id"]
    else:
        owner, value = "profile_id IS NULL AND guest_key = ?", session.get("guest_annotation_key")
    with get_db() as db:
        changed = db.execute(f"""UPDATE annotations SET note_text=?
            WHERE id=? AND kind='note' AND {owner}""", (note.strip(), annotation_id, value))
        if not changed.rowcount:
            return jsonify(error="Not bulunamadı."), 404
    return jsonify(note_text=note.strip())


@app.route("/api/annotations/<int:annotation_id>", methods=["DELETE"])
def delete_annotation(annotation_id):
    profile = current_profile()
    profile_id = profile["id"] if profile else None
    guest_key = None
    if profile_id is None:
        guest_key = session.setdefault("guest_annotation_key", secrets.token_urlsafe(24))
    with get_db() as db:
        if profile_id is None:
            cursor = db.execute("DELETE FROM annotations WHERE id = ? AND profile_id IS NULL AND guest_key = ?", (annotation_id, guest_key))
        else:
            cursor = db.execute("DELETE FROM annotations WHERE id = ? AND profile_id = ?", (annotation_id, profile_id))
        if cursor.rowcount == 0:
            return jsonify({"error": "Kayıt bulunamadı."}), 404
    return jsonify({"success": True})


@app.cli.command("ilk-admin")
@click.option("--tek-hesap", is_flag=True, help="Yalnızca tek doğrulanmış hesap varsa ata.")
@click.option("--kullanici", help="Doğrulanmış kullanıcı adı")
@click.confirmation_option(prompt="İlk yönetici yetkisini vermek istiyor musun?")
def first_admin(tek_hesap, kullanici):
    """İlk yönetici atamasını yalnızca yerel terminalden yap."""
    if bool(tek_hesap) == bool(kullanici):
        raise click.ClickException("Tek bir hesap seçme yöntemi belirt.")
    with get_db() as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute("SELECT 1 FROM profiles WHERE role='admin'").fetchone():
            raise click.ClickException("Yönetici zaten var.")
        if tek_hesap and db.execute("SELECT COUNT(*) FROM profiles").fetchone()[0] != 1:
            raise click.ClickException("Tek bir hesap bulunmalı.")
        rows = db.execute("SELECT id FROM profiles WHERE email_verified=1 AND role='member' AND (? IS NULL OR name=?)", (kullanici,kullanici)).fetchall()
        if len(rows) != 1:
            raise click.ClickException("Doğrulanmış üye bulunamadı.")
        backup = DB_PATH.with_name("ilk-admin-oncesi-" + uuid.uuid4().hex + ".db")
        with closing(sqlite3.connect(DB_PATH)) as source, closing(sqlite3.connect(backup)) as target:
            source.backup(target)
            if target.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise click.ClickException("Yedek doğrulanamadı.")
        db.execute("UPDATE profiles SET role='admin' WHERE id=?", (rows[0]["id"],))
    click.echo("İlk yönetici atandı. Yedek: " + backup.name)


@app.before_request
def protect_library_changes():
    if request.endpoint not in {"upload_book", "edit_book", "delete_book"} or request.method != "POST":
        return
    profile = current_profile()
    if not profile or profile["role"] != "admin":
        return "Bu işlem için yönetici yetkisi gerekiyor.", 403
    if request.endpoint == "upload_book":
        request.max_content_length = UPLOAD_LIMIT
        request.max_form_parts = 10 + len(BOOK_FIELDS)
    token = session.get("library_csrf")
    # Yeni yükleyicide gövdeyi ayrıştırmadan önce belirteci denetle.
    supplied = request.headers.get("X-Library-CSRF")
    if supplied is None:
        supplied = request.form.get("library_csrf", "")
    if not token or not hmac.compare_digest(token.encode(), supplied.encode()):
        return "Form süresi doldu. Kitaplığı yenileyip tekrar dene.", 403


@app.route("/upload", methods=["POST"])
def upload_book():

    uploaded_file = request.files.get("file")
    if request.headers.get("X-Upload") == "1" and (not uploaded_file or not allowed_file(uploaded_file.filename)):
        return jsonify(error="Lütfen bir PDF dosyası seç."), 400

    if not uploaded_file or uploaded_file.filename == "":
        flash("Lütfen bir PDF dosyası seç.", "error")
        return redirect(url_for("index"))

    if not allowed_file(uploaded_file.filename):
        flash("Yalnızca PDF dosyaları yükleyebilirsin.", "error")
        return redirect(url_for("index"))

    try:
        fields = publication_fields()
    except ValueError as exc:
        if request.headers.get("X-Upload") == "1":
            return jsonify(error=str(exc)), 400
        flash(str(exc), "error")
        return redirect(url_for("index"))

    original_name = secure_filename(uploaded_file.filename)
    fallback_title = Path(original_name).stem or "Yeni kitap"

    stored_name = f"{uuid.uuid4().hex}.pdf"
    file_path = BOOKS_DIR / stored_name

    uploaded_file.stream.seek(0, 2)
    size = uploaded_file.stream.tell()
    if size > PDF_LIMIT:
        return file_too_large(None)
    uploaded_file.stream.seek(0)
    if b"%PDF-" not in uploaded_file.stream.read(1024):
        if request.headers.get("X-Upload") == "1":
            return jsonify(error="Seçilen dosya geçerli bir PDF değil."), 400
        flash("Seçilen dosya geçerli bir PDF değil.", "error")
        return redirect(url_for("index"))
    uploaded_file.stream.seek(0)
    try:
        uploaded_file.save(file_path, buffer_size=1024 * 1024)
        uploaded_file.close()

        with pymupdf.open(str(file_path)) as document:
            if not document.is_pdf:
                raise ValueError("Geçerli bir PDF seç.")
            if document.needs_pass:
                raise ValueError(
                    "Şifreli PDF dosyaları desteklenmiyor."
                )

            if document.page_count == 0:
                raise ValueError("PDF dosyası boş.")

            metadata = document.metadata or {}

            metadata_title = (
                metadata.get("title") or ""
            ).strip()

            metadata_author = (
                metadata.get("author") or ""
            ).strip()

            title = (
                request.form.get("title", "").strip()
                or metadata_title
                or fallback_title
            )

            author = (
                request.form.get("author", "").strip()
                or metadata_author
                or "Bilinmiyor"
            )

            description = (
                request.form.get("description", "").strip()
            )

            category = (
                request.form.get("category", "Genel").strip()
                or "Genel"
            )

            total_pages = document.page_count
            with get_db() as db:

                cursor = db.execute("""
                    INSERT INTO books
                        (title, author, description, filename, category)

                    VALUES (?, ?, ?, ?, ?)
                """, (
                    title,
                    author,
                    description,
                    stored_name,
                    category
                ))

                book_id = cursor.lastrowid
                save_publication(db, book_id, fields)

                db.executemany("""
                    INSERT INTO book_pages
                        (book_id, page_number, text)

                    VALUES (?, ?, ?)
                """, ((book_id, n, page.get_text("text"))
                      for n, page in enumerate(document, 1)))

        flash(
            f'"{title}" kitaplığa eklendi. '
            f'{total_pages} sayfa işlendi.',
            "success"
        )

    except Exception as error:

        app.logger.exception(
            "PDF yükleme veya işleme hatası"
        )

        if file_path.exists():
            file_path.unlink()

        if request.headers.get("X-Upload") == "1":
            return jsonify(error="PDF işlenemedi. Dosyayı, şifre korumasını ve boş disk alanını kontrol et."), 422
        flash("PDF işlenemedi. Dosyayı ve boş disk alanını kontrol et.", "error")
    if request.headers.get("X-Upload") == "1":
        return jsonify(success=True)

    return redirect(url_for("index"))


# ==========================================
# 13. PDF GORUNTULEME
# ==========================================

@app.route("/edit/<int:book_id>", methods=["POST"])
def edit_book(book_id):
    try:
        fields = publication_fields()
    except ValueError as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip() or "Bilinmiyor"
    category = request.form.get("category", "Genel").strip() or "Genel"
    description = request.form.get("description", "").strip()

    if not title:
        flash("Kitap adı boş bırakılamaz.", "error")
        return redirect(url_for("index"))

    with get_db() as db:
        exists = db.execute("SELECT id FROM books WHERE id = ?", (book_id,)).fetchone()
        if not exists:
            flash("Kitap bulunamadı.", "error")
            return redirect(url_for("index"))
        db.execute("""
            UPDATE books SET title = ?, author = ?, category = ?, description = ?
            WHERE id = ?
        """, (title, author, category, description, book_id))
        save_publication(db, book_id, fields)

    flash("Kitap bilgileri güncellendi.", "success")
    return redirect(url_for("index"))


from threading import BoundedSemaphore
import subprocess
import sys

ocr_slot = BoundedSemaphore(1)


@app.post("/api/book/<int:book_id>/ocr/<int:number>")
def recognize_page(book_id,number):
    profile = current_profile()
    if not profile:
        return jsonify(error="Metin tanıma için giriş yap."), 401
    token = session.get("reading_token")
    if not token or not hmac.compare_digest(token.encode(),request.headers.get("X-Reading-Token","").encode()):
        return jsonify(error="Oturum değişti. Kitaplığı yenile."), 403
    if number < 1 or book_id >= 2**63:
        return jsonify(error="Geçersiz sayfa."), 400
    if not auth_limit("ocr:"+str(profile["id"]), 20, 60):
        return jsonify(error="Bir dakika bekleyip tekrar dene."), 429
    with get_db() as db:
        row = db.execute("SELECT filename FROM books WHERE id=?", (book_id,)).fetchone()
        if not row or number > (book_length(db, book_id) or 0):
            return jsonify(error="Sayfa bulunamadı."), 404
        path = (BOOKS_DIR/row["filename"]).resolve()
    if path.parent != BOOKS_DIR.resolve() or not path.is_file():
        return jsonify(error="Dosya bulunamadı."), 404
    if not (BASE_DIR/'tessdata'/'tur.traineddata').is_file():
        return jsonify(error="Türkçe OCR dil verisi eksik."), 503
    if not ocr_slot.acquire(blocking=False):
        return jsonify(error="Başka bir sayfa işleniyor. Biraz sonra tekrar dene."), 429
    try:
        job = subprocess.run([sys.executable,str(BASE_DIR/'ocr_page.py'),str(path),str(number)],
            capture_output=True,timeout=45,check=True,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        return jsonify(text=job.stdout.decode('utf-8'), page=number)
    except (OSError,subprocess.SubprocessError,UnicodeError):
        return jsonify(error="Sayfa tanınamadı veya süre doldu. Başka bir sayfa dene."), 422
    finally:
        ocr_slot.release()


@app.route("/pdf/<int:book_id>")
def pdf_file(book_id):

    with get_db() as db:

        book = db.execute("""
            SELECT filename
            FROM books
            WHERE id = ?
        """, (book_id,)).fetchone()

    if book is None:
        return "Kitap bulunamadı.", 404

    file_path = BOOKS_DIR / book["filename"]

    if not file_path.is_file():
        return "PDF dosyası bulunamadı.", 404

    if request.args.get("reader") == "1":
        file_path = reader_cache.reader_path(file_path)
    response = send_file(file_path, mimetype="application/pdf", conditional=True)
    response.headers["Accept-Ranges"] = "bytes"
    return response


from collections import OrderedDict
from threading import Lock

# Yalnızca sıkıştırılmış kapak verisi tutulur.
_COVER_LIMIT = 24 * 1024 * 1024
_cover_cache = OrderedDict()
_cover_bytes = 0
_cover_lock = Lock()


def cover_bytes(path, key, small):
    global _cover_bytes
    with _cover_lock:
        if key in _cover_cache:
            _cover_cache.move_to_end(key)
            return _cover_cache[key]
        with pymupdf.open(str(path)) as document:
            if not document.page_count:
                return None
            page = document[0]
            crop = None
            largest = 0
            seen = set()
            for image in page.get_images(full=True):
                xref = image[0]
                if xref in seen:
                    continue
                seen.add(xref)
                for rect in page.get_image_rects(xref):
                    rect = rect & page.rect
                    area = rect.width * rect.height
                    if (not rect.is_empty and rect.height > 100 and rect.width/rect.height < .95
                            and area > max(18000,largest)):
                        crop,largest = rect,area
            bounds = crop or page.rect
            scale = 2.0 if crop else 1.5
            width,height = (440,720) if small else (2400,3600)
            scale = min(scale,width/max(1,bounds.width),height/max(1,bounds.height))
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale,scale),clip=crop,
                                  alpha=False,colorspace=pymupdf.csRGB)
            data = pix.tobytes("png")
        if len(data) <= _COVER_LIMIT:
            while _cover_cache and (_cover_bytes+len(data)>_COVER_LIMIT or len(_cover_cache)>=256):
                _cover_bytes -= len(_cover_cache.popitem(last=False)[1])
            _cover_cache[key] = data
            _cover_bytes += len(data)
        return data


@app.route("/cover/<int:book_id>")
def book_cover(book_id):
    with get_db() as db:
        book = db.execute("SELECT filename FROM books WHERE id=?", (book_id,)).fetchone()
    if book is None:
        return "Kitap bulunamadı.", 404
    path = (BOOKS_DIR / book["filename"]).resolve()
    if path.parent != BOOKS_DIR.resolve() or not path.is_file():
        return "PDF dosyası bulunamadı.", 404
    try:
        small = request.args.get("size") == "card"
        stat = path.stat()
        key = (path,stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns,small)
        tag = hashlib.sha256(repr(key).encode()).hexdigest()
        if request.if_none_match.contains_weak(tag):
            response = app.response_class(status=304)
        else:
            data = cover_bytes(path,key,small)
            if data is None:
                return "PDF boş.", 404
            response = app.response_class(data,mimetype="image/png")
        response.set_etag(tag)
        response.headers["Cache-Control"] = "private, no-cache"
        return response
    except Exception as error:
        app.logger.exception("Kitap kapağı oluşturulamadı: %s", error)
        return "Kitap kapağı oluşturulamadı.", 500


# ==========================================
# 14. KITAP SAYFA METINLERI
# ==========================================

@app.route("/book/<int:book_id>/pages")
def get_book_pages(book_id):

    with get_db() as db:

        pages = db.execute("""
            SELECT page_number, text
            FROM book_pages
            WHERE book_id = ?
            ORDER BY page_number ASC
        """, (book_id,)).fetchall()

    if not pages:
        return jsonify({
            "error": "Kitap veya sayfa metinleri bulunamadı."
        }), 404

    return jsonify({
        "book_id": book_id,
        "pages": [
            {
                "page_number": page["page_number"],
                "text": page["text"]
            }
            for page in pages
        ]
    })


# ==========================================
# 15. KITAP SILME
# ==========================================

@app.route("/delete/<int:book_id>", methods=["POST"])
def delete_book(book_id):

    with get_db() as db:

        book = db.execute("""
            SELECT filename
            FROM books
            WHERE id = ?
        """, (book_id,)).fetchone()

        if book is None:
            flash("Kitap bulunamadı.", "error")
            return redirect(url_for("index"))

        file_path = BOOKS_DIR / book["filename"]

        db.execute("""
            DELETE FROM books
            WHERE id = ?
        """, (book_id,))

    reader_cache.forget(file_path)
    if file_path.is_file():
        file_path.unlink()

    flash(
        "Kitap ve ilgili kayıtları silindi.",
        "success"
    )

    return redirect(url_for("index"))


# ==========================================
# 16. HATA YONETIMI
# ==========================================

@app.errorhandler(413)
def file_too_large(error):

    message = "PDF en fazla 1 GB olabilir." if request.endpoint == "upload_book" else "İstek boyutu sınırı aşıldı."
    return jsonify(error=message), 413


# ==========================================
# 17. SUNUCU SAGLIK KONTROLU
# ==========================================

@app.route("/health")
def health():

    return {
        "status": "ok"
    }


# ==========================================
# 18. UYGULAMAYI BASLAT
# ==========================================

if __name__ == "__main__":

    init_db()

    from backup import schedule
    schedule(BASE_DIR)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
