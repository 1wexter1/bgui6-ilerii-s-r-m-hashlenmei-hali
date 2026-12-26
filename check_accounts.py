"""Geçici hesaplarla çalışır. Gerçek e-posta göndermez."""
import tempfile
from pathlib import Path
from unittest.mock import patch
import bgui6_server as s

def run():
    s.init_db()
    s.init_db()
    with s.get_db() as db:
        pw=s.generate_password_hash('initial123')
        for n,role,verified in [('Owner','admin',1),('Member','member',1),('Other','member',1),('Unverified','member',0)]:
            db.execute('INSERT INTO profiles(name,role,email,password_hash,email_verified) VALUES(?,?,?,?,?)',
                       (n,role,n.lower()+'@example.com',pw,verified))
    def login(name,pw='initial123',status=200):
        c=s.app.test_client()
        r=c.post('/api/login',json=dict(name=name,password=pw))
        assert r.status_code==status,r.data[:100]
        if status==200:
            assert c.get('/hesap').status_code==200
        return c
    def post(c,action,expect=303,**kw):
        with c.session_transaction() as st:
            kw.setdefault('csrf',st.get('profile_csrf',''))
        kw.setdefault('current','initial123')
        r=c.post('/hesap/'+action,data=kw)
        assert r.status_code==expect,(action,r.status_code,r.data[:100])
    def profile(c):
        return c.get('/api/profile').json['profile']
    def email():
        with s.get_db() as db:return db.execute('SELECT email FROM profiles WHERE id=2').fetchone()[0]
    a=login('Owner')
    b=login('Member')
    other=login('Other')
    guest=s.app.test_client()
    assert guest.get('/yonetim').status_code==403 and b.get('/yonetim').status_code==403
    assert a.get('/yonetim').status_code==200
    assert 'Yönetici paneli' in a.get('/').get_data(as_text=True)
    assert 'Yönetici paneli' not in b.get('/').get_data(as_text=True)
    post(guest,'rol',403)
    post(b,'rol',403,target=2,role='admin')
    post(a,'rol',403,target=2,role='admin',csrf='wrong')
    post(a,'rol',target=2,role='admin',current='wrong')
    post(a,'rol',target=1,role='member')
    post(a,'rol',target=4,role='admin')
    assert profile(a)['role']=='admin' and profile(b)['role']=='member'
    with s.get_db() as db: assert db.execute('SELECT role FROM profiles WHERE id=4').fetchone()[0]=='member'
    post(a,'rol',target=2,role='admin')
    assert profile(b) is None
    b=login('Member')
    assert b.get('/yonetim').status_code==200
    post(a,'rol',target=2,role='member')
    assert b.get('/yonetim').status_code==403
    print('Admin OK')
    b=login('Member')
    second=login('Member')
    post(b,'sifre',403,csrf='')
    post(b,'sifre',new='updated123',repeat='incorrect')
    post(b,'sifre',current='wrong',new='updated123',repeat='updated123')
    assert profile(second)
    post(b,'sifre',new='updated123',repeat='updated123')
    assert not profile(second) and profile(b)
    login('Member',status=401)
    second=login('Member','updated123')
    b.get('/hesap')
    post(b,'oturumlar',current='updated123')
    assert not profile(second) and profile(b)
    b.get('/hesap')
    print('Password & sessions OK')
    sent=[]
    now=[int(s.time.time())]
    def send(addr='new@example.com'):
        post(b,'kod',email=addr,current='updated123')
    with patch.object(s,'send_verification',lambda address,code:sent.append(code)),patch.object(s,'time') as clock:
        clock.time.side_effect=lambda:now[0]
        send('other@example.com')
        assert not sent
        send()
        assert len(sent)==1 and len(sent[0])==6
        assert 'new@example.com' in b.get('/hesap').get_data(as_text=True)
        post(other,'dogrula',code=sent[0])
        for _ in range(5):post(b,'dogrula',code='abcdef')
        post(b,'dogrula',code=sent[0])
        assert email()=='member@example.com'
        now[0]+=59
        send()
        assert len(sent)==1
        now[0]+=1
        send()
        assert len(sent)==2
        now[0]+=300
        post(b,'dogrula',code=sent[-1])
        assert email()=='member@example.com'
        send()
        assert len(sent)==3
        second=login('Member','updated123')
        post(second,'dogrula',code=sent[-1])
        assert email()=='member@example.com'
        now[0]+=299
        post(b,'dogrula',code=sent[-1])
        assert email()=='new@example.com' and profile(b) and not profile(second)
        b.get('/hesap')
        post(b,'dogrula',code=sent[-1])
        assert profile(b)
    login('member@example.com','updated123',401)
    login('new@example.com','updated123')
    print('Email OK')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        s.DB_PATH=Path(tmp)/'test.db'
        s.app.testing=True
        run()
