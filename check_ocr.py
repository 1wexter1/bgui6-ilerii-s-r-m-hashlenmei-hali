"""Geçici, yalnızca resim içeren bir PDF ile OCR testi."""
import tempfile
from pathlib import Path
import bgui6_server as s

with tempfile.TemporaryDirectory() as folder:
    s.BOOKS_DIR = Path(folder)
    s.DB_PATH = Path(folder)/'test.db'
    s.app.testing = True
    s.init_db()
    path = s.BOOKS_DIR/'test.pdf'
    with s.pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((60,100),'Kitap okumak güzel.',fontsize=25)
        pix = page.get_pixmap(matrix=s.pymupdf.Matrix(2,2))
    with s.pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_image(page.rect,pixmap=pix)
        assert not page.get_text()
        pdf.save(path)
    original = path.read_bytes()
    with s.get_db() as db:
        db.execute("INSERT INTO profiles(name) VALUES ('Ada')")
        db.execute("INSERT INTO books(title,filename) VALUES('Test','test.pdf')")
    client = s.app.test_client()
    url = '/api/book/1/ocr/'
    assert client.post(url+'1').status_code==401
    with client.session_transaction() as st, s.get_db() as db:
        s.start_device(db,st,1,0,'Test')
    client.get('/')
    with client.session_transaction() as st:
        token = st['reading_token']
    assert client.post(url+'1').status_code==403
    client.environ_base['HTTP_X_READING_TOKEN']=token
    assert client.post(url+'2').status_code==404
    response = client.post(url+'1')
    assert response.status_code==200 and 'okumak' in response.json['text'],response.json
    assert path.read_bytes()==original
    print('OCR, oturum ve dosya koruması geçti.')
