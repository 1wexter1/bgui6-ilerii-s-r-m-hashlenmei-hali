"""Kayıt ve oturum kuralları. Geçici SQLite ve sahte gönderici."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from types import SimpleNamespace
import secrets
import bgui6_server as s


def run():
    s.init_db()
    c = s.app.test_client()
    other = s.app.test_client()
    clock = SimpleNamespace(time=lambda: now)
    sent = {}
    email = "test@example.org"
    def send():
        return c.post('/api/register/send-code', json={'email': email}).status_code
    def verify(client,code):
        return client.post('/api/register/verify-code', json={'email':email,'code':code}).status_code
    now = 1800000000
    with patch.object(s,'time',clock), patch.object(s,'send_verification',lambda addr,code:sent.update({addr:code})):
        assert send()==200
        code=sent[email]
        assert code.isascii() and code.isdigit() and len(code)==6
        with s.get_db() as db:
            row=db.execute('SELECT * FROM email_verifications').fetchone()
            assert row['expires_at']-row['sent_at']==300 and row['digest']!=code
        now+=59
        assert send()==429
        now+=1
        assert send()==200
        code=sent[email]
        assert verify(other,code)==400
        wrong='111111' if code!='111111' else '222222'
        for _ in range(5):
            assert verify(c,wrong)==400
        assert verify(c,code)==400
        now+=60
        assert send()==200
        now+=300
        assert verify(c,sent[email])==400
        assert send()==200
        now+=299
        assert verify(c,sent[email])==200
        assert verify(c,sent[email])==400
        data=dict(name='Deneme',email=email,password=secrets.token_urlsafe(24),role='admin')
        assert other.post('/api/register',json=data).status_code==403
        response=c.post('/api/register',json=data)
        assert response.status_code==200 and response.json['profile']['role']=='member'
        cookie=response.headers['Set-Cookie']
        assert 'HttpOnly' in cookie and 'SameSite=Lax' in cookie
        with s.get_db() as db:
            user=db.execute('SELECT * FROM profiles').fetchone()
            assert s.check_password_hash(user['password_hash'],data['password'])
        assert c.post('/api/profile/logout',json={}).status_code==403
        assert c.post('/api/login',data='{}').status_code==400
        with s.get_db() as db:
            db.execute("INSERT OR REPLACE INTO auth_limits VALUES (?, ?, ?)",('login-ip:127.0.0.1',now,30))
        assert other.post('/api/login',json=data).status_code==429
    print('Kayıt kodu, süre, yeniden gönderim, 5 deneme, oturum ayrımı, rol ve giriş sınırı geçti.')


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        s.DB_PATH=Path(tmp)/'test.db'
        s.BOOKS_DIR=Path(tmp)
        s.app.config.update(TESTING=True,SECRET_KEY=secrets.token_hex(32))
        run()

