"""Geçici hesaplarla oturum ve profil yazma kontrolleri."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import secrets
import bgui6_server as s


with TemporaryDirectory() as tmp:
    s.DB_PATH=Path(tmp)/'demo.db'
    s.BOOKS_DIR=Path(tmp)
    s.app.config.update(TESTING=True,SECRET_KEY=secrets.token_hex(),PUBLIC_BASE_URL='https://kitap.example')
    s.init_db()
    for address, secure in [('http://localhost',False),('https://localhost',True),
                            ('http://kitap.example',True),('http://demo.trycloudflare.com',True)]:
        response=s.app.test_client().get('/',base_url=address)
        cookie=response.headers['Set-Cookie']
        assert ('; Secure' in cookie)==secure
        assert 'HttpOnly' in cookie and 'SameSite=Lax' in cookie
    c=s.app.test_client()
    for site in ('cross-site','same-site'):
        assert c.post('/api/login',json={},headers={'Sec-Fetch-Site':site}).status_code==403
    assert c.post('/api/login',json={},headers={'Sec-Fetch-Site':'same-origin'}).status_code==400
    with c.session_transaction() as state, s.get_db() as db:
        db.execute("INSERT INTO profiles(name) VALUES('Ada')")
        s.start_device(db,state,1,0,'Test')
    c.get('/')
    assert 'Set-Cookie' not in c.get('/api/profile').headers
    with s.get_db() as db:
        db.execute('UPDATE device_sessions SET seen=seen-61')
    assert 'Set-Cookie' in c.get('/api/profile').headers
    with c.session_transaction() as state:
        csrf=state['profile_csrf']
    data={'profile_csrf':csrf,'display_name':'Ada Test'}
    assert c.post('/profil',data=data).status_code==302
    original=s.current_profile
    def revoked():
        profile=original()
        with s.get_db() as db:
            db.execute("DELETE FROM device_sessions WHERE profile_id=1")
        return profile
    with patch.object(s,'current_profile',revoked):
        assert c.post('/profil',data={**data,'display_name':'Geçersiz'}).status_code==403
    with s.get_db() as db:
        assert db.execute('SELECT display_name FROM profiles').fetchone()[0]=='Ada Test'
    print('HTTPS, yerel erişim, istek kaynağı, oturum yenileme ve profil kaydı geçti.')
