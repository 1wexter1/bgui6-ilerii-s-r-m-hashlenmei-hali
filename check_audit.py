"""Geçici hesaplarla yönetici günlüğü ve veri ayrımı testi."""
from tempfile import TemporaryDirectory
from pathlib import Path
from deneme import prepare, s

with TemporaryDirectory() as tmp:
    accounts = prepare(Path(tmp))
    s.app.testing = True
    admin,member,guest = [s.app.test_client() for i in range(3)]
    ip='192.0.2.24'
    for c,name in [(admin,'DenemeAdmin'),(member,'DenemeUye')]:
        assert c.post('/api/login',json=dict(name=name.lower()+'@example.invalid',password=accounts[name]),
                      environ_overrides={'REMOTE_ADDR':ip},headers={'X-Forwarded-For':'192.0.2.99'}).status_code==200
    assert guest.post('/api/login',json=dict(name='DenemeUye',password='yanlis')).status_code==401
    for c in [guest,member]:
        assert c.get('/yonetim').status_code==403
        assert ip not in c.get('/hesap').get_data(as_text=True)
    page=admin.get('/yonetim')
    html=page.get_data(as_text=True)
    assert 'no-store' in page.headers['Cache-Control']
    assert ip in html and '192.0.2.99' not in html and 'Başarısız giriş' in html
    assert all(p not in html for p in accounts.values())
    with s.get_db() as db:
        rows=db.execute('SELECT * FROM account_events').fetchall()
        assert len(rows)==3
        assert all(p not in str([tuple(r) for r in rows]) for p in [*accounts.values(),'yanlis'])
        db.execute('UPDATE account_events SET created=0')
    html = admin.get('/yonetim').text
    assert ip not in html.split('<details class="audit">')[1].split('</details>')[0]
    assert ip in html.split('<h3>Açık oturumlar</h3>')[1]
    with s.get_db() as db:
        db.execute('UPDATE device_sessions SET created=0')
    assert ip not in admin.get('/yonetim').get_data(as_text=True)
    member.get('/')
    with member.session_transaction() as state:
        token=state['reading_token']
    assert member.post('/api/profile/logout',json={},headers={'X-Reading-Token':token}).status_code==200
    with s.get_db() as db:
        assert [r[0] for r in db.execute('SELECT event FROM account_events')]==['Çıkış yapıldı']
    print('Deneme, e-posta ile giriş, yönetici erişimi, IP, gizlilik ve süre kontrolleri geçti.')

