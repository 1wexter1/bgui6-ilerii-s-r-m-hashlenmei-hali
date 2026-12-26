"""Kitap yönetimi ve oturum kontrolleri. Yalnız geçici dosyalar kullanılır."""
import io
import tempfile
from pathlib import Path
import bgui6_server as s

def run():
    s.init_db()
    with s.get_db() as db:
        db.execute("INSERT INTO profiles(name,role) VALUES('Deneme','admin'), ('Okur','member')")
    def client(uid):
        c=s.app.test_client()
        with c.session_transaction() as st, s.get_db() as db:
            s.start_device(db,st,uid,0,'Test')
            st.update(library_csrf='test',reading_token='okuma')
        return c
    admin,member=client(1),client(2)
    assert 'no-store' in admin.get('/api/profile').headers['Cache-Control']
    with s.pymupdf.open() as pdf:
        pdf.new_page()
        data=pdf.tobytes()
    def upload(c,raw=data,token='test',name='deneme.pdf',**fields):
        return c.post('/upload',headers={'X-Upload':'1','X-Library-CSRF':token},
                      data={'file':(io.BytesIO(raw),name),**fields})
    assert upload(member).status_code==403
    assert upload(admin,token='yanlış').status_code==403
    assert upload(admin,name='dosya.txt').status_code==400
    assert upload(admin,raw=b'gecersiz').status_code==400
    assert not list(s.BOOKS_DIR.glob('*.pdf'))
    fields = dict(publisher='Örnek & Yayın',publication_year='2025',translator='İpek Çelik',
                  language='Türkçe',isbn='978-0-306-40615-7')
    for bad in [dict(isbn='9780306406158'),dict(publication_year='0'),dict(language='x'*81)]:
        assert upload(admin,**bad).status_code==400
    assert not list(s.BOOKS_DIR.glob('*.pdf'))
    assert upload(admin,**fields,title='Kitap',author='Yazar',description='Metin',
                  category='Roman',library_csrf='test').status_code==200
    def details():
        return member.post('/api/book/1/details',headers={'X-Reading-Token':'okuma'}).json
    assert details()['publication']==fields and details()['file_bytes']==len(data)
    assert 'id="edit-isbn"' in admin.get('/').text
    assert 'id="edit-isbn"' not in member.get('/').text
    def edit(**extra):
        return admin.post('/edit/1',data=dict(library_csrf='test',title='Kitap',**extra))
    edit(isbn='wrong',publisher='Geçersiz')
    assert details()['publication']==fields
    edit(isbn='0-306-40615-2',translator='')
    fields.update(isbn='0-306-40615-2',translator='')
    assert details()['publication']==fields
    edit()
    assert details()['publication']==fields
    assert len(list(s.BOOKS_DIR.glob('*.pdf')))==1
    assert member.post('/delete/1',data={'library_csrf':'test'}).status_code==403
    assert member.post('/edit/1',data={'library_csrf':'test'}).status_code==403
    assert admin.get('/pdf/1',headers={'Range':'bytes=0-9'}).status_code==206
    for rect in [None,dict(x=0,y=0,w=-1,h=1),dict(x=0,y=0,w=1,h=1,color='yanlış')]:
        assert member.post('/api/book/1/annotations',headers={'X-Reading-Token':'okuma'},
            json=dict(kind='highlight',page_number=1,selected_text='örnek',rects=[rect])).status_code==400
    with s.get_db() as db:
        db.execute('UPDATE profiles SET session_version=session_version+1')
    assert upload(admin).status_code==403
    assert member.get('/api/book/1/annotations',headers={'X-Reading-Token':'okuma'}).status_code==403
    print('Yükleme, yetki, önbellek, vurgular ve geçersiz oturum testleri geçti.')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        s.DB_PATH=Path(tmp)/'test.db'
        s.BOOKS_DIR=Path(tmp)
        s.app.testing=True
        run()

