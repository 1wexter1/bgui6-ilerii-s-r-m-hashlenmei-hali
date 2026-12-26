"""Ayrı tarayıcılar ve geçici hesaplarla oturum iptalini doğrula."""
from pathlib import Path
from tempfile import TemporaryDirectory
import secrets
import bgui6_server as s


def run():
    s.init_db()
    password = secrets.token_urlsafe(16)
    with s.get_db() as db:
        db.executemany("INSERT INTO profiles(name,password_hash) VALUES(?,?)",
                       [(name,s.generate_password_hash(password)) for name in ('Ada','Ece')])

    def login(agent, name='Ada'):
        client = s.app.test_client()
        client.environ_base['HTTP_USER_AGENT'] = agent
        assert client.post('/api/login',json=dict(name=name,password=password)).status_code == 200
        client.get('/')
        with client.session_transaction() as state, s.get_db() as db:
            row = db.execute('SELECT id FROM device_sessions WHERE digest=?',
                             (s.device_digest(state),)).fetchone()
            return client, row[0]

    def alive(client):
        return bool(client.get('/api/profile').json['profile'])

    a, current = login('Windows Chrome/120')
    b, phone = login('iPhone Safari/16')
    c, tablet = login('Android Firefox/100')
    other, foreign = login('Macintosh Safari/17','Ece')
    html = a.get('/hesap').get_data(as_text=True)
    assert 'Aktif oturumlar · 3' in html and 'Safari · iPhone' in html
    assert 'macOS' not in html and html.count('Bu cihaz') == 1
    assert html.count('action="/hesap/oturum-kapat"') == 2
    with a.session_transaction() as state:
        active_token = state['reading_token']
        csrf = state['profile_csrf']
        assert state['device_key'] not in html and s.device_digest(state) not in html
    def close(target, code=303, **kwargs):
        data = dict(csrf=csrf,current=password,target=target)
        data.update(kwargs)
        assert a.post('/hesap/oturum-kapat',data=data).status_code == code
    close(foreign)
    close(current,400)
    close(phone,403,csrf='yanlış')
    close(phone,current='yanlış')
    assert alive(b) and alive(other)
    with b.session_transaction() as state:
        token=state['reading_token']
    close(phone)
    assert b.get('/api/okuma-gecmisi',headers={'X-Reading-Token':token}).status_code==403
    assert not alive(b) and alive(a) and alive(c)
    assert a.post('/hesap/oturumlar',data=dict(csrf=csrf,current=password)).status_code==303
    assert alive(a) and not alive(c) and alive(other)
    with other.session_transaction() as state:
        token=state['reading_token']
    with a.session_transaction() as state:
        assert state['reading_token']==active_token
    cookie=other.get_cookie('session')
    assert other.post('/api/profile/logout',json={},headers={'X-Reading-Token':token}).status_code==200
    other.set_cookie('session',cookie.value)
    assert not alive(other)
    with s.get_db() as db:
        db.execute('UPDATE device_sessions SET expires=0')
    assert not alive(a)
    with a.session_transaction() as state:
        state.update(profile_id=1,session_version=0)
    assert not alive(a)
    print('Liste, tekil ve toplu iptal, hesap ayrımı, CSRF, eski çerez ve süre testleri geçti.')


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        s.DB_PATH=Path(tmp)/'test.db'
        s.BOOKS_DIR=Path(tmp)
        s.app.config.update(TESTING=True,SECRET_KEY=secrets.token_hex(32))
        run()

