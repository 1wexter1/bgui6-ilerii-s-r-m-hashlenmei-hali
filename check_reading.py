"""İki tarayıcı ve ayrı hesaplarla okuma kaydı testi. Gerçek veriler kullanılmaz."""
import tempfile
from pathlib import Path
import bgui6_server as s

def run():
    s.init_db()
    with s.get_db() as db:
        db.execute("INSERT INTO profiles(name) VALUES ('Ada'), ('Ece')")
        db.execute("INSERT INTO books(title,author,filename) VALUES ('A','Ada','a.pdf'),('B','Ece','b.pdf')")
        db.executemany("INSERT INTO book_pages(book_id,page_number,text) VALUES(1,?,'')", [(i,) for i in range(1,11)])
    with s.pymupdf.open() as pdf:
        for i in range(3): pdf.new_page()
        pdf.save(str(s.BOOKS_DIR/'b.pdf'))
    def client(uid):
        c=s.app.test_client()
        if uid:
            with c.session_transaction() as st, s.get_db() as db:
                s.start_device(db,st,uid,0,'Test')
        html=c.get('/').get_data(as_text=True)
        with c.session_transaction() as st:
            token=st['reading_token']
            assert token in html
        c.environ_base['HTTP_X_READING_TOKEN']=token
        return c
    a,b,other,guest=client(1),client(1),client(2),client(None)
    root='/api/book/1/'
    def state(c):
        return c.get(root+'state').get_json()
    def save(c,page,version=None):
        return c.post(root+'progress',json=dict(page=page,version=version))
    assert guest.get(root+'state').status_code==401
    assert a.get(root+'state',headers={'X-Reading-Token':'invalid'}).status_code==403
    assert save(a,11).status_code==400
    def summary(c):
        return c.post(root+'details?profile_id=1').json['summary']
    assert summary(guest) is None
    assert summary(a)==dict(first_read_at=None,last_read_at=None,bookmarks=0,notes=0,highlights=0)
    first_stamp=save(a,5).json['version']
    assert summary(b)['first_read_at']==summary(a)['last_read_at']==first_stamp
    assert state(b)['progress']==5 and state(other)['progress']==1
    assert a.post(root+'details').json['reading_state'] is None
    for value in ('finished', ''):
        result = a.post(root+'details?action=state&value='+value).json
        assert result['page'] == 5 and state(b)['progress'] == 5
        assert result['reading_state'] == (value or None)
    v=state(b)['version']
    assert save(b,8,v).status_code==200
    assert save(a,3,v).status_code==409 and state(a)['progress']==8
    assert b.post('/api/book/2/progress',json={'page':2}).status_code==200
    assert summary(b)['first_read_at']==first_stamp
    assert summary(b)['last_read_at']==state(a)['version']
    assert summary(other)['last_read_at'] is None
    history=a.get('/api/okuma-gecmisi').get_data(as_text=True)
    assert 'Sayfa 2 / 3' in history and 'Sayfa 8 / 10' in history
    assert history.index('data-book-id="2"') < history.index('data-book-id="1"')
    assert 'data-book-id' not in other.get('/api/okuma-gecmisi').get_data(as_text=True)
    assert 'Devam et' in b.get('/').get_data(as_text=True)
    print('Konum, geçmiş, sayfa sınırı ve eski sürüm kontrolü geçti.')
    for _ in range(2):
        assert a.post(root+'bookmarks',json={'page':4,'profile_id':2}).status_code==200
    assert state(b)['bookmarks']==[4] and state(other)['bookmarks']==[]
    assert summary(b)['bookmarks']==1 and summary(other)['bookmarks']==0
    assert b.post('/api/book/2/details').json['summary']['bookmarks']==0
    path=root+'bookmarks/4'
    assert other.patch(path,json={'label':'Başka'}).status_code==404
    assert a.patch(path,json={'label':'x'*81}).status_code==400
    assert a.patch(path,json={'label':' Başlangıç '}).status_code==200
    assert state(b)['labels']=={'4':'Başlangıç'} and state(other)['labels']=={}
    assert b.get(root+'bookmarks').json['labels']==state(b)['labels']
    assert b.patch(path,json={'label':''}).status_code==200 and state(a)['labels']=={}
    other.delete(root+'bookmarks/4')
    assert state(a)['bookmarks']==[4]
    b.delete(root+'bookmarks/4')
    assert state(a)['bookmarks']==[]
    def notes(c):
        return c.get(root+'annotations').get_json()['annotations']
    for kind in ['note','highlight']:
        data=dict(page_number=2,kind=kind,selected_text='örnek',note_text='not',profile_id=2,
                  rects=[dict(x=.1,y=.2,w=.5,h=.02,color='#EF4444')])
        r=a.post(root+'annotations',json=data)
        assert r.status_code==200
        path='/api/annotations/'+str(r.json['id'])
        stats = summary(b)
        assert stats['bookmarks']==0 and stats['notes']==int(kind=='note')
        assert stats['highlights']==int(kind=='highlight')
        assert summary(other)['notes']==summary(other)['highlights']==0
        assert notes(b)[0]['rects']==data['rects']
        assert not notes(other) and not notes(guest)
        payload={'note_text':'Yeni not'}
        assert other.patch(path,json=payload).status_code==404
        assert guest.patch(path,json=payload).status_code==404
        assert a.patch(path,json=payload,headers={'X-Reading-Token':'yanlış'}).status_code==403
        assert a.patch(path,json={'note_text':' '}).status_code==400
        assert a.patch(path,json=payload).status_code==(200 if kind=='note' else 404)
        assert notes(b)[0]['selected_text']=='örnek'
        assert notes(b)[0]['note_text']==('Yeni not' if kind=='note' else 'not')
        assert other.delete(path).status_code==404
        assert b.delete(path).status_code==200 and not notes(a)
    request=dict(data,kind='note',request_id='ab'*16)
    assert a.post(root+'annotations',json=dict(request,request_id='x')).status_code==400
    first=a.post(root+'annotations',json=request)
    again=b.post(root+'annotations',json=request)
    assert first.json['id']==again.json['id'] and again.json['repeated'] and len(notes(a))==1
    assert other.post(root+'annotations',json=request).json['id']!=first.json['id']
    assert a.delete('/api/annotations/'+str(first.json['id'])).status_code==200
    assert a.post(root+'annotations',json=request).json['repeated'] and not notes(a)
    assert other.delete('/api/annotations/'+str(notes(other)[0]['id'])).status_code==200
    assert guest.post(root+'annotations',json=request).status_code==200
    assert guest.post(root+'annotations',json=request).json['repeated'] and len(notes(guest))==1
    path='/api/annotations/'+str(notes(guest)[0]['id'])
    assert client(None).patch(path,json=payload).status_code==404
    assert guest.patch(path,json=payload).status_code==200
    assert notes(guest) and not notes(a) and not notes(client(None))
    assert summary(a)['notes']==summary(a)['highlights']==0
    assert summary(guest) is None
    with s.get_db() as db:
        db.execute('UPDATE reading_progress SET first_read_at=NULL WHERE profile_id=1 AND book_id=1')
    assert save(a,9,state(a)['version']).status_code==200
    assert summary(a)['first_read_at'] is None
    assert a.post('/api/profile/logout',json={}).status_code==200
    assert save(a,1).status_code==403
    print('Yer imleri, notlar, vurgular, misafir ayrımı ve oturum kontrolü geçti.')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        s.DB_PATH=Path(folder)/'reader.db'
        s.BOOKS_DIR=Path(folder)
        s.app.testing=True
        run()
