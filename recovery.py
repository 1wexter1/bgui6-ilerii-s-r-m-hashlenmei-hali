"""Bibliotheca hesap kurtarma. Ham bağlantı anahtarı veritabanına yazılmaz."""
import hashlib
import hmac
import re
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

from flask import request, session, render_template, jsonify, redirect, url_for

MAIL_POOL = ThreadPoolExecutor(max_workers=2, thread_name_prefix="bibliotheca-mail")
LIFETIME = 15 * 60


def ensure_reset_schema(db):
    db.execute("""CREATE TABLE IF NOT EXISTS password_resets (
        profile_id INTEGER PRIMARY KEY REFERENCES profiles(id) ON DELETE CASCADE,
        digest TEXT UNIQUE NOT NULL, session_version INTEGER NOT NULL,
        expires_at INTEGER NOT NULL
    )""")


def install_recovery(app, get_db, auth_limit, send_mail, current_profile, make_hash, check_hash):
    # Bağlantıyı isteğin Host başlığından üretme.
    base = app.config["PUBLIC_BASE_URL"].rstrip("/")
    parsed = urlsplit(base)
    if not (parsed.hostname and not parsed.username and not parsed.password
            and not parsed.query and not parsed.fragment and not parsed.path
            and (parsed.scheme == "https" or (parsed.scheme == "http" and
                 parsed.hostname in {"localhost", "127.0.0.1", "::1"}))):
        raise ValueError("PUBLIC_BASE_URL geçerli bir HTTPS veya yerel uygulama adresi olmalı.")

    def deliver(email):
        try:
            now = int(time.time())
            raw = secrets.token_urlsafe(32)
            digest = hashlib.sha256(raw.encode()).hexdigest()
            with get_db() as db:
                db.execute("BEGIN IMMEDIATE")
                db.execute("DELETE FROM password_resets WHERE expires_at<=?", (now,))
                account = db.execute("""SELECT id,session_version FROM profiles
                    WHERE email=? AND email_verified=1""", (email,)).fetchone()
                if not account:
                    return
                db.execute("""INSERT OR REPLACE INTO password_resets
                    (profile_id,digest,session_version,expires_at) VALUES(?,?,?,?)""",
                    (account["id"],digest,account["session_version"],now+LIFETIME))
            link = base + "/sifre/yenile#" + raw
            try:
                send_mail(email, "Bibliotheca · Şifre sıfırlama",
                          "Yeni bir şifre belirlemek için bağlantıyı aç.\n\n" + link +
                          "\n\nBağlantı 15 dakika geçerlidir ve bir kez kullanılabilir. "
                          "Bu isteği sen yapmadıysan e-postayı yok say. Bağlantıyı paylaşma.")
            except Exception:
                with get_db() as db:
                    db.execute("DELETE FROM password_resets WHERE digest=?", (digest,))
                app.logger.warning("Şifre sıfırlama e-postası gönderilemedi.")
        except Exception:
            app.logger.error("Şifre sıfırlama isteği hazırlanamadı.")

    @app.after_request
    def recovery_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.endpoint in {"recovery_page", "recovery_action"}:
            response.headers["Cache-Control"] = "private, no-store"
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; "
                "object-src 'none'; form-action 'self'; style-src 'self' 'unsafe-inline'")
        return response

    @app.get("/sifre/<step>")
    def recovery_page(step):
        if step not in ("unuttum", "yenile"):
            return redirect(url_for("index"))
        profile = current_profile()
        token = session.setdefault("recovery_csrf", secrets.token_urlsafe(32))
        return render_template("recovery.html", csrf=token, step=step, profile=profile,
                               local=parsed.scheme=="http")

    @app.post("/sifre/<step>")
    def recovery_action(step):
        request.max_content_length = 8192
        expected = session.get("recovery_csrf")
        if not expected or not hmac.compare_digest(expected.encode(), request.headers.get("X-Recovery-CSRF","").encode()):
            return jsonify(error="Sayfayı yenileyip tekrar dene."), 403
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="Geçersiz istek."), 400
        ip = request.remote_addr or "local"
        if step == "unuttum":
            email = str(data.get("email","")).strip().lower()
            if len(email)>254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
                return jsonify(error="Geçerli bir e-posta adresi gir."), 400
            if not auth_limit("reset-ip:"+ip, 10, 3600):
                return jsonify(error="Çok fazla istek gönderdin. Daha sonra tekrar dene."), 429
            key = hmac.new(app.secret_key.encode(),email.encode(),hashlib.sha256).hexdigest()
            if auth_limit("reset-address:"+key, 1, 60):
                if app.testing:
                    deliver(email)
                else:
                    MAIL_POOL.submit(deliver, email)
            return jsonify(success=True)
        if step != "yenile":
            return jsonify(error="İşlem bulunamadı."), 404
        if not auth_limit("reset-use:"+ip, 20, 900):
            return jsonify(error="Çok fazla deneme. Daha sonra tekrar dene."), 429
        password = data.get("password")
        if not isinstance(password,str) or not 8 <= len(password) <= 128 or password != data.get("repeat"):
            return jsonify(error="Şifreler aynı olmalı ve 8–128 karakter içermeli."), 400
        raw = str(data.get("token",""))
        digest = hashlib.sha256(raw.encode()).hexdigest()
        invalid = "Bağlantı geçersiz, kullanılmış veya süresi dolmuş. Yeni bağlantı iste."
        with get_db() as db:
            row = db.execute("""SELECT p.id,p.password_hash,p.session_version FROM profiles p
                JOIN password_resets r ON r.profile_id=p.id
                WHERE r.digest=? AND r.expires_at>? AND p.session_version=r.session_version
                AND p.email_verified=1""", (digest,int(time.time()))).fetchone()
        if not row:
            return jsonify(error=invalid), 400
        if row["password_hash"] and row["password_hash"] == password:
            return jsonify(error="Mevcut şifrenden farklı bir şifre seç."), 400
        new_hash = password
        uid = row["id"]
        with get_db() as db:
            db.execute("BEGIN IMMEDIATE")
            changed = db.execute("""UPDATE profiles SET password_hash=?, session_version=session_version+1
                WHERE id=? AND session_version=? AND email_verified=1 AND EXISTS (
                    SELECT 1 FROM password_resets WHERE profile_id=? AND digest=? AND expires_at>?
                    AND session_version=profiles.session_version)""",
                (new_hash,uid,row["session_version"],uid,digest,int(time.time())))
            if changed.rowcount != 1:
                return jsonify(error=invalid), 400
            db.execute("DELETE FROM password_resets WHERE profile_id=?", (uid,))
            db.execute("DELETE FROM email_changes WHERE profile_id=?", (uid,))
        if session.get("profile_id") == uid:
            session.clear()
        else:
            session.pop("recovery_csrf", None)
        return jsonify(success=True)

