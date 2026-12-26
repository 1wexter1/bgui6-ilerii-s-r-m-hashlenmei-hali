"""Gerçek boyutta geçici multipart yükleme testi."""
import tempfile
import time
from pathlib import Path
import bgui6_server as s
from test_pdf_gib import generate

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    s.DB_PATH = root/'test.db'
    s.BOOKS_DIR = root/'books'
    s.BOOKS_DIR.mkdir()
    s.app.testing = True
    s.init_db()
    with s.get_db() as db:
        db.execute("INSERT INTO profiles(name,role) VALUES('Deneme','admin')")
    c = s.app.test_client()
    with c.session_transaction() as st, s.get_db() as db:
        s.start_device(db,st,1,0,'Test')
        st.update(library_csrf='test')
    src = root/'test.pdf'
    generate(src)
    for extra,status in [(0,200),(1,413)]:
        if extra:
            with src.open('ab') as f:
                f.write(b'\n')
        start = time.monotonic()
        with src.open('rb') as f:
            response = c.post('/upload',headers={'X-Upload':'1','X-Library-CSRF':'test'},
                              data={'file':(f,'test.pdf')})
        print(src.stat().st_size,response.status_code,round(time.monotonic()-start,1),flush=True)
        assert response.status_code == status
        assert [p.stat().st_size for p in s.BOOKS_DIR.glob('*.pdf')] == [1024**3]
    assert c.get('/pdf/1',headers={'Range':'bytes=-100'}).status_code == 206

