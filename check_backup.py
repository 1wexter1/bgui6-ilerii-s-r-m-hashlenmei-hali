"""Tamamen geçici kitaplıkla yedek alma ve kurtarma denemesi."""
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import sqlite3
from contextlib import closing
from unittest.mock import patch
from backup import snapshot, restore, verify, DB

with TemporaryDirectory() as tmp:
    base = Path(tmp).resolve()
    (base / "database").mkdir()
    (base / "books").mkdir()
    pdf = base / "books/test.pdf"
    pdf.write_bytes(b"%PDF-test")
    with closing(sqlite3.connect(base / DB)) as db:
        db.executescript("""
            CREATE TABLE books(filename TEXT);
            INSERT INTO books VALUES('test.pdf');
            CREATE TABLE notes(body TEXT);
            INSERT INTO notes VALUES('deneme');
        """)
    def save(day):
        return snapshot(base, date(2026, 1, day))
    for i in range(1, 5):
        latest = save(i)
    assert save(4) == latest and len(list(latest.parent.iterdir())) == 3
    manual = snapshot(base, date.today(), manual=True)
    assert manual.name.startswith("manuel-") and verify(manual)==verify(latest)
    assert len(list(latest.parent.glob("otomatik-*")))==3
    out = base / "yeni"
    restore(latest, out)
    assert verify(out) == verify(latest)
    with closing(sqlite3.connect(out / DB)) as db:
        assert db.execute("SELECT body FROM notes").fetchone() == ("deneme",)
    try:
        restore(latest, base)
        raise AssertionError
    except ValueError:
        pass
    with patch("backup.verify", side_effect=PermissionError):
        try:
            save(5)
            raise AssertionError
        except PermissionError:
            assert len(list(latest.parent.glob("otomatik-*"))) == 3
    assert verify(latest) == verify(out)
    pdf.unlink()
    try:
        save(5)
        raise AssertionError
    except FileNotFoundError:
        assert len(list(latest.parent.glob("otomatik-*"))) == 3
    (latest / "books/test.pdf").write_bytes(b"bozuk")
    try:
        restore(latest, base / "bozuk")
        raise AssertionError
    except ValueError:
        assert not (base / "bozuk").exists()
    pdf.write_bytes(b"%PDF-test")
    save(5)
    assert len(list(latest.parent.glob("otomatik-*")))==4
    assert verify(manual)==verify(out)
    with closing(sqlite3.connect(base / DB)) as db:
        db.executescript("CREATE TABLE parent(id INTEGER PRIMARY KEY); CREATE TABLE child(pid REFERENCES parent(id)); INSERT INTO child VALUES(1);")
    try:
        save(6)
        raise AssertionError
    except ValueError:
        assert not (latest.parent/"otomatik-2026-01-06").exists()
print("Yedekleme ve kurtarma testleri geçti.")
