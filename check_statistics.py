from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timedelta
from unittest.mock import patch
from types import SimpleNamespace
import secrets
import bgui6_server as s

with TemporaryDirectory() as tmp:
    s.DB_PATH = Path(tmp)/'test.db'
    s.BOOKS_DIR = Path(tmp)
    s.app.secret_key = secrets.token_hex()
    s.init_db()
    s.init_db()
    with s.get_db() as db:
        db.execute("INSERT INTO profiles(name) VALUES ('Ada'),('Ali')")
        db.execute("INSERT INTO books(title,filename) VALUES ('Kitap','test.pdf')")
        db.execute("INSERT INTO book_pages(book_id,page_number) VALUES (1,20)")
        db.execute("INSERT INTO reading_progress(profile_id,book_id,page_number) VALUES (1,1,19)")
    def client(uid):
        c = s.app.test_client()
        with c.session_transaction() as state, s.get_db() as db:
            if uid:
                s.start_device(db,state,uid,0,'Test')
            state['reading_token']='test'
        c.environ_base['HTTP_X_READING_TOKEN']='test'
        return c
    a,b,g = client(1),client(2),client(None)
    endpoint='/api/reading-stats'
    def stats(c):
        return c.get(endpoint).json
    assert g.get(endpoint).status_code==401
    assert a.get(endpoint,headers={'X-Reading-Token':'bad'}).status_code==403
    assert stats(a)['today']==dict(seconds=0,pages=0)
    assert len(stats(a)['chart'])==7
    for m,p in [(-1,0),(1,8641),(False,2),(1441,0),(30,1.2)]:
        assert a.post(endpoint,json=dict(action='goals',minutes=m,pages=p)).status_code==400
    assert a.post(endpoint,json=dict(action='goals',minutes=30,pages=20,profile_id=2)).status_code==200
    assert stats(client(1))['goals']==dict(minutes=30,pages=20)
    assert stats(b)['goals']==dict(minutes=0,pages=0)
    def tick(page,sec=10):
        return a.post(endpoint,json=dict(action='tick',seconds=sec,page=page,book=1,profile_id=2))
    assert tick(21).status_code==400 and tick(2,16).status_code==400
    midnight=int(datetime.now().replace(hour=0,minute=0,second=0,microsecond=0).timestamp())
    with patch.object(s,'time',SimpleNamespace(time=lambda:midnight+5)):
        assert tick(2).status_code==200 and tick(2).status_code==200
    with patch.object(s,'time',SimpleNamespace(time=lambda:midnight+12)):
        assert tick(2).status_code==200
    assert stats(a)['today']==dict(seconds=12,pages=1)
    assert stats(a)['chart'][-2]['seconds']==5
    assert stats(b)['today']==dict(seconds=0,pages=0)
    with patch.object(s,'time',SimpleNamespace(time=lambda:midnight+100)):
        def replay(end,page=3):
            return a.post(endpoint,json=dict(action='tick',seconds=10,page=page,book=1,ended=midnight+end))
        assert replay(42).status_code==200
        assert replay(22).status_code==200
        assert replay(32).status_code==200
        assert replay(22).status_code==200
        assert replay(45).status_code==200
        assert replay(-2,4).status_code==200
        assert replay(105).status_code==429
        assert replay(200).status_code==400
    assert stats(a)['today']==dict(seconds=45,pages=2)
    assert stats(a)['chart'][-2]['seconds']==12
    assert stats(b)['today']==dict(seconds=0,pages=0)
    with s.get_db() as db:
        db.execute('DELETE FROM reading_daily')
        db.execute('DELETE FROM reading_page_days')
        for date in ['2026-11-29','2026-11-30','2026-12-01','2026-12-02']:
            db.execute('INSERT INTO reading_daily VALUES(1,?,60,1)',(date,))
        totals=s.statistics_data(db,1,datetime(2026,12,2).date())
        assert [totals[k]['seconds'] for k in ('today','week','month')]==[60,180,120]
    print('Hedef, dönem, gece yarısı, çakışma, sayfa ve hesap ayrımı geçti.')
