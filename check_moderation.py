"""Sadece geçici hesaplarla manuel moderasyon denetimleri."""
from tempfile import TemporaryDirectory
from pathlib import Path
from deneme import prepare, s

with TemporaryDirectory() as tmp:
    passwords = prepare(Path(tmp))
    s.app.testing = True
    admin, first, second, guest = [s.app.test_client() for _ in range(4)]

    def login(client, name='DenemeUye', ip='192.0.2.51'):
        return client.post('/api/login', json=dict(name=name, password=passwords[name]),
                           environ_overrides={'REMOTE_ADDR':ip})

    assert login(admin,'DenemeAdmin').status_code == 200
    assert login(first).status_code == login(second,ip='2001:db8::1').status_code == 200
    html = admin.get('/yonetim').text
    assert '2001:db8::1' in html and 'name="duration"' in html
    assert '2001:db8::1' not in first.get('/hesap').text
    with admin.session_transaction() as state:
        csrf = state['profile_csrf']
    with first.session_transaction() as state:
        other = state['profile_csrf']
    with s.get_db() as db:
        sid = db.execute('SELECT id FROM device_sessions WHERE profile_id=2 ORDER BY id').fetchone()[0]
        own = db.execute('SELECT id FROM device_sessions WHERE profile_id=1').fetchone()[0]

    def act(op, client=admin, **args):
        fields = dict(operation=op, target=2, csrf=csrf, current=passwords['DenemeAdmin'])
        fields.update(args)
        return client.post('/hesap/moderasyon',data=fields)

    def active(client):
        with client.session_transaction() as state:
            cookie_uid = state.get('profile_id')
        with client:
            client.get('/')
            return cookie_uid and s.session.get('profile_id') == cookie_uid

    assert act('all',guest).status_code == 403
    assert act('all',first,csrf=other,current=passwords['DenemeUye']).status_code == 403
    assert act('all',csrf='bad').status_code == 403
    assert act('all',current='wrong').status_code == 303
    assert act('suspend',target=1,duration='permanent').status_code == 400
    assert act('suspend',duration='bad').status_code == 400
    assert act('single',device=own).status_code == 303
    assert active(first) and active(second) and active(admin)
    assert act('single',device=sid).status_code == 303
    assert not active(first) and active(second)
    assert login(first).status_code == 200
    assert act('all').status_code == 303
    assert not active(first) and not active(second)
    assert login(first).status_code == login(second).status_code == 200
    assert act('suspend',duration='hour').status_code == 303
    assert not active(first) and not active(second)
    assert login(guest).status_code == 403
    assert 'Askıyı kaldır' in admin.get('/yonetim').text
    with s.get_db() as db:
        deadline = db.execute('SELECT until_ts FROM account_suspensions').fetchone()[0]
        assert 3500 < deadline-s.time.time() <= 3600
        db.execute('UPDATE account_suspensions SET until_ts=1')
    assert login(first).status_code == 200
    assert act('suspend',duration='permanent').status_code == 303
    assert login(guest).status_code == 403
    assert act('restore').status_code == 303
    assert not active(first) and login(guest).status_code == 200
    assert 'Hesap askısı kaldırıldı' in admin.get('/yonetim').text
    print('Moderasyon, IP, yetki, tekil ve toplu iptal, süreli ve kalıcı askı geçti.')
