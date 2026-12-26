"""Yalıtılmış PDF kopyası, asıl dosya, farklı sayfalar ve geri dönüş."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import hashlib
import pymupdf
import reader_cache as cache
import bgui6_server as s


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').digest()


with TemporaryDirectory() as tmp:
    root = Path(tmp)
    s.BOOKS_DIR = root
    s.DB_PATH = root/'demo.db'
    s.init_db()
    with s.get_db() as db:
        db.execute("INSERT INTO books(title,filename) VALUES('Deneme','test.pdf')")
    path = root/'test.pdf'
    with pymupdf.open() as pdf:
        for i in range(24):
            page = pdf.new_page()
            page.insert_text((60,100),f'Sayfa {i+1}')
            image = pymupdf.Pixmap(pymupdf.csRGB,500,500,bytes([i,126,222])*250000,False)
            page.insert_image(pymupdf.Rect(10,150,510,650),pixmap=image)
        pdf.set_toc([[1,'Bir',1],[1,'Son',24]])
        pdf.save(path)
    original=digest(path)
    client=s.app.test_client()
    for url in ['/pdf/1?reader=1','/pdf/1']:
        with client.get(url,headers={'Range':'bytes=0-4095'}) as response:
            assert response.status_code==206
            target=cache.reader_path(path) if '?' in url else path
            with target.open('rb') as f:
                assert response.data==f.read(4096)
    packed=cache.reader_path(path)
    assert packed!=path and packed==cache.reader_path(path)
    with pymupdf.open(path) as a, pymupdf.open(packed) as b:
        assert a.get_toc()==b.get_toc()
        for i in [0,11,23]:
            assert a[i].get_text()==b[i].get_text()
            assert a[i].get_pixmap().samples==b[i].get_pixmap().samples
    cache.forget(path)
    assert not packed.exists()
    with patch.object(cache,'LIMIT',1):
        assert cache.reader_path(path)==path
    cache.forget(path)
    with patch.object(pymupdf.Document,'save',side_effect=OSError()):
        assert cache.reader_path(path)==path
    assert digest(path)==original
    print('PDF kopyası, konum, metin, piksel, içindekiler, disk sınırı ve özgün dosya geçti.')
