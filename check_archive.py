"""C4 ayrıntıları için yalnızca geçici veritabanı kullanır."""
import sys
import secrets
import tempfile
from pathlib import Path
import bgui6_server as s


def run(root):
    s.DB_PATH = root / 'test.db'
    s.BOOKS_DIR = root
    s.app.secret_key = secrets.token_hex()
    s.init_db()
    s.init_db()
    with s.pymupdf.open() as pdf:
        page = pdf.new_page(width=400, height=600)
        page.draw_rect(page.rect, fill=(.12,.24,.21))
        page.insert_text((55,260), 'Sessiz Bahce', fontsize=43, color=(.95,.85,.66))
        pdf.new_page()
        pdf.save(root / 'test.pdf')
    with s.get_db() as db:
        db.execute("INSERT INTO profiles(name,role) VALUES ('Deneme','admin'), ('Okur','member')")
        db.execute("""INSERT INTO books(title,author,category,description,filename) VALUES
            ('Sessiz Bahçe','Elif Deniz','Roman','Yıllar sonra kasabasına dönen bir mimar, çocukluğunun geçtiği bahçede yarım kalmış bir hikâyenin izini sürüyor.','test.pdf')""")
    if '--live' in sys.argv:
        from flask import session
        s.app.config['SESSION_COOKIE_NAME']='archive_demo'
        @s.app.before_request
        def demo():
            if s.request.path=='/' and not session.get('reading_token'):
                with s.get_db() as db:
                    s.start_device(db,session,1,0,'Test')
    def client(uid):
        c = s.app.test_client()
        with c.session_transaction() as state, s.get_db() as db:
            if uid:
                s.start_device(db,state,uid,0,'Test')
            state['reading_token'] = 'test'
        return c
    a,b,g = client(1),client(2),client(None)
    url = '/api/book/1/details'
    def post(c,query=''):
        return c.post(url+query,headers={'X-Reading-Token':'test'})
    assert a.post(url).status_code == 403
    assert post(g,'?action=liked&value=1').status_code == 401
    assert post(g).json['total'] == 2
    for kind in ['liked','saved']:
        for _ in range(2):
            assert kind in post(a,'?action='+kind+'&value=1').json['marks']
    assert 'data-saved="1"' in a.get('/').text
    assert 'data-saved="1"' not in b.get('/').text
    assert 'href="#favorites"' not in g.get('/').text
    data = post(b).json
    assert data['views']==2 and data['likes']==1 and not data['marks']
    state = '?action=state&value='
    assert a.post(url+state+'reading').status_code == 403
    assert post(g,state+'reading').status_code == 401
    assert 'id="archiveState"' not in g.get('/').text
    assert 'id="stateFilter"' not in g.get('/').text
    assert post(b,state+'planned').json['reading_state'] == 'planned'
    for key in ('reading','planned','finished','abandoned'):
        result = post(a,state+key+'&profile_id=2').json
        assert result['reading_state'] == key and result['views'] == 2
        assert result['readers'] == 0 and result['page'] is None
        assert set(result['marks']) == {'liked','saved'}
        html = a.get('/').text
        assert f'data-state="{key}"' in html and 'id="stateFilter"' in html
        assert 'data-state="planned"' in b.get('/').text
    assert post(a,state+'bad').status_code == 400
    assert post(a,'?action=state').status_code == 400
    assert post(a).json['reading_state'] == 'abandoned'
    assert post(g).json['reading_state'] is None
    assert post(a,state).json['reading_state'] is None
    assert post(b).json['reading_state'] == 'planned'
    assert 'data-state=""' in a.get('/').text
    assert post(a,'?action=liked&value=0').json['likes']==0
    assert post(a,'?action=saved&value=0').json['marks']==[]
    assert 'data-saved="0"' in a.get('/').text
    def collection(c,action,**fields):
        return c.post('/api/collections',json=dict(action=action,**fields),headers={'X-Reading-Token':'test'})
    assert collection(g,'create',name='A').status_code==401
    assert a.post('/api/collections',json={}).status_code==403
    assert collection(a,'create',name=' ').status_code==400
    assert collection(a,'create',name='A'*61).status_code==400
    first=collection(a,'create',name='İnceleme',profile_id=2).json['collections'][0]['id']
    assert collection(a,'create',name='inceleme').status_code==409
    second=collection(a,'create',name='Okul').json['collections'][-1]['id']
    for op in ('add','remove','delete','rename'):
        assert collection(b,op,id=first,book=1,name='Başka').status_code==404
    assert collection(a,'add',id=first,book=999).status_code==404
    for cid in (first,second,second):
        items=collection(a,'add',id=cid,book=1).json['collections']
    assert [i['books'] for i in items]==[[1],[1]]
    assert 'Okul' in a.get('/').text and 'Okul' not in b.get('/').text
    assert collection(a,'rename',id=first,name='Edebiyat').json['collections'][0]['name']=='Edebiyat'
    assert collection(a,'remove',id=first,book=1).json['collections'][0]['books']==[]
    assert len(collection(a,'delete',id=second).json['collections'])==1
    assert post(a).status_code==200
    print('C4 ve koleksiyon testleri geçti.',flush=True)
    if '--live' in sys.argv:
        from threading import Timer
        from werkzeug.serving import make_server
        with make_server('127.0.0.1',58942,s.app,threaded=True) as server:
            timer=Timer(600,server.shutdown)
            timer.daemon=True
            timer.start()
            server.serve_forever()


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
