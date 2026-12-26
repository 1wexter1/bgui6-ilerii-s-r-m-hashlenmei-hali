"""Çalıştırma: python check_recovery.py. Geçici veritabanı ve sahte posta kullanır."""
import io
import recovery
from types import SimpleNamespace
import re
import tempfile
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
import bgui6_server as s

def run():
    s.init_db()
    s.init_db()
    with s.get_db() as db:
        db.execute("""INSERT INTO profiles(name,email,email_verified,password_hash,role)
            VALUES('Deneme','test@example.org',1,?,'admin')""",(s.generate_password_hash('Onceki123'),))
        db.execute("INSERT INTO profiles(name,email,email_verified) VALUES('Diger','diger@example.org',0)")
    c=s.app.test_client()
    def login(password):
        return c.post('/api/login',json={'name':'Deneme','password':password}).status_code
    assert login('Onceki123')==200
    assert 'Şifremi unuttum' in c.get('/').get_data(as_text=True)
    with c.session_transaction() as st:
        library=st['library_csrf']
    def upload(raw):
        return c.post('/upload', headers={'X-Upload':'1'},
            data={'file':(io.BytesIO(raw),'deneme.pdf'),'library_csrf':library})
    assert upload(b'PDF olmayan metin').status_code==400
    with s.pymupdf.open() as pdf:
        pdf.new_page()
        assert upload(pdf.tobytes()).status_code==200
    assert c.post('/api/profile/logout',json={}).status_code==403
    def client():
        visitor=s.app.test_client()
        r=visitor.get('/sifre/yenile')
        assert r.status_code==200 and 'no-store' in r.headers['Cache-Control']
        with visitor.session_transaction() as st:
            visitor.environ_base['HTTP_X_RECOVERY_CSRF']=st['recovery_csrf']
        return visitor
    guest=client()
    assert guest.get('/sifre/unuttum').status_code==200
    def request_link(addr='test@example.org'):
        return guest.post('/sifre/unuttum',json={'email':addr})
    def change(visitor,raw,pw='YeniDeneme567'):
        return visitor.post('/sifre/yenile',json={'token':raw,'password':pw,'repeat':pw}).status_code
    def future(seconds):
        clock[0] += seconds
    assert s.app.test_client().post('/sifre/unuttum',json={}).status_code==403
    with patch.dict(s.os.environ,{'MAIL_USERNAME':'app@example.org','MAIL_PASSWORD':'test'}),patch.object(s.smtplib,'SMTP') as smtp:
        send=smtp.return_value.__enter__.return_value.send_message
        def get_token():
            body=send.call_args.args[0].get_content()
            assert s.app.config['PUBLIC_BASE_URL'].rstrip('/')+'/sifre/yenile#' in body
            return re.search(r'#([a-zA-Z0-9_-]{43})',body).group(1)
        assert request_link('none@example.org').json==request_link('diger@example.org').json=={'success':True}
        assert not send.called
        assert request_link().json=={'success':True}
        raw=get_token()
        with s.get_db() as db:
            assert raw not in db.execute('SELECT digest FROM password_resets').fetchone()[0]
        assert send.call_count==1, send.call_count
        future(59)
        request_link()
        assert send.call_count==1
        future(1)
        request_link()
        assert send.call_count==2
        assert change(guest,raw)==400
        raw=get_token()
        future(900)
        assert change(guest,raw)==400
        request_link()
        raw=get_token()
        assert change(guest,raw,'kısa')==400 and change(guest,raw,'Onceki123')==400
        with ThreadPoolExecutor(max_workers=2) as pool:
            result=list(pool.map(lambda v:change(v,raw),[client(),client()]))
        assert sorted(result)==[200,400],result
        assert c.get('/api/profile').json['profile'] is None
        assert login('Onceki123')==401 and login('YeniDeneme567')==200
        assert change(guest,raw)==400
        future(61)
        request_link()
        raw=get_token()
        with s.get_db() as db:
            db.execute("UPDATE profiles SET session_version=session_version+1")
        assert change(guest,raw)==400
        future(61)
        send.side_effect=OSError()
        assert request_link().json=={'success':True}
        with s.get_db() as db:
            assert db.execute('SELECT COUNT(*) FROM password_resets').fetchone()[0]==0
        for _ in range(10):request_link()
        assert request_link().status_code==429
    print('Kurtarma, süre, tekrar, eşzamanlı kullanım, oturum iptali, posta hatası ve PDF testleri geçti.')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        s.app.testing=True
        s.DB_PATH=Path(folder)/'test.db'
        s.BOOKS_DIR=Path(folder)
        clock=[int(s.time.time())]
        fake=SimpleNamespace(time=lambda:clock[0])
        with patch.object(s,'time',fake),patch.object(recovery,'time',fake):
            run()

