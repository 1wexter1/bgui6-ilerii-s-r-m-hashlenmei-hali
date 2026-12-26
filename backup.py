"""Bibliotheca için yerel, doğrulanmış günlük kopyalar."""
import hashlib
import re
import json
import logging
import shutil
import sqlite3
import os
import uuid
import threading
from contextlib import closing, contextmanager
from datetime import date, datetime
from pathlib import Path

DB = "database/books.db"
INDEX = "sha256.json"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def files(root):
    with closing(sqlite3.connect((root / DB).as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite bütünlük kontrolü başarısız.")
        if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ValueError("Veritabanında bağlantısı eksik kayıt var.")
        names = db.execute("SELECT filename FROM books").fetchall()
    result = [DB]
    for (name,) in names:
        if Path(name).name != name or ":" in name or not name.lower().endswith(".pdf"):
            raise ValueError("Geçersiz kitap yolu.")
        result.append("books/" + name)
    return sorted(set(result))


def verify(root):
    root = root.resolve()
    for name in (DB, INDEX, "books"):
        if (root / name).resolve() != root / name:
            raise ValueError("Yedekte yönlendirilmiş dosya veya klasör var.")
    expected = json.loads((root / INDEX).read_text(encoding="utf8"))
    if not isinstance(expected, dict) or sorted(expected) != files(root):
        raise ValueError("Yedek dosya listesi uyuşmuyor.")
    if any((root / p).resolve() != root / p or digest(root / p) != h for p, h in expected.items()):
        raise ValueError("Yedek eksik veya dosya özeti uyuşmuyor.")
    return expected


@contextmanager
def staging(parent):
    # Windows'ta 0700 yalnızca oluşturan hesaba erişim verir.
    # Üst klasörün izinlerini devral. POSIX üzerinde özel izinleri koru.
    path = parent / (".hazirlik-" + uuid.uuid4().hex)
    path.mkdir(mode=0o777 if os.name == "nt" else 0o700)
    try:
        yield path
    finally:
        if path.exists():
            shutil.rmtree(path)


def snapshot(base, day, *, manual=False):
    base = base.resolve()
    folder = base / "backups"
    folder.mkdir(exist_ok=True)
    if folder.resolve() != folder:
        raise ValueError("Yedek klasörü proje içinde olmalı.")
    if manual:
        target = folder / ("manuel-" + datetime.now().strftime("%Y-%m-%d-%H%M%S-%f"))
    else:
        target = folder / ("otomatik-" + day.isoformat())
    if target.exists():
        verify(target)
        return target
    with staging(folder) as stage:
        (stage / "database").mkdir(parents=True)
        (stage / "books").mkdir()
        with closing(sqlite3.connect((base / DB).as_uri() + "?mode=ro", uri=True)) as src,                 closing(sqlite3.connect(stage / DB)) as dst:
            src.backup(dst)
        hashes = {DB: digest(stage / DB)}
        for p in files(stage):
            if p == DB:
                continue
            source = base / p
            if source.resolve().parent != base / "books":
                raise ValueError("Kitap klasörü dışında dosya.")
            with source.open("rb") as inp, (stage / p).open("xb") as out:
                h = hashlib.sha256()
                while chunk := inp.read(1024 * 1024):
                    h.update(chunk)
                    out.write(chunk)
                hashes[p] = h.hexdigest()
        (stage / INDEX).write_text(json.dumps(hashes), encoding="utf8")
        verify(stage)
        stage.rename(target)
    if manual:
        return target
    # Yalnızca bu aracın oluşturduğu, içeriği değişmemiş kopyaları temizle.
    old = sorted((p for p in folder.iterdir()
                  if re.fullmatch(r"otomatik-\d{4}-\d{2}-\d{2}", p.name)
                  and p.resolve() == p and (p / INDEX).is_file()), reverse=True)
    remaining = 2
    for item in old:
        if item >= target:
            continue
        try:
            keys = verify(item)
        except (OSError, sqlite3.Error, ValueError, TypeError):
            logging.warning("Eski yedek doğrulanamadı, korundu. %s", item.name)
            continue
        if remaining:
            remaining -= 1
            continue
        if {p.relative_to(item).as_posix() for p in item.rglob("*")} == set(keys) | {INDEX, "database", "books"}:
            for p in [*keys, INDEX]:
                (item / p).unlink()
            for d in [item / "books", item / "database", item]:
                d.rmdir()
    return target


def restore(source, destination):
    source = source.resolve()
    destination = destination.resolve()
    if destination.exists() or source in destination.parents:
        raise ValueError("Yedek dışında yeni bir klasör seçin.")
    keys = verify(source)
    with staging(destination.parent) as stage:
        (stage / "database").mkdir(parents=True)
        (stage / "books").mkdir()
        for p in [*keys, INDEX]:
            shutil.copyfile(source / p, stage / p)
        verify(stage)
        stage.rename(destination)


def schedule(base):
    def worker():
        last = None
        timer = threading.Event()
        while True:
            today = date.today()
            if last != today:
                try:
                    snapshot(base, today)
                    last = today
                except PermissionError as error:
                    logging.error("Yedekleme için dosya erişimi reddedildi (%s). "
                                  "Bir saat sonra yeniden denenecek.", error.filename or "izin hatası")
                except Exception:
                    logging.exception("Günlük yedek alınamadı. Bir saat sonra tekrar denenecek.")
            timer.wait(3600)
    threading.Thread(target=worker, daemon=True, name="yedek").start()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Yedeği doğrula ve yeni bir klasöre kopyala.")
    parser.add_argument("--al", action="store_true", help="Yeni bir manuel yedek oluştur.")
    parser.add_argument("--kontrol", type=Path, help="Yedeği değiştirmeden doğrula.")
    parser.add_argument("yedek", type=Path, nargs="?")
    parser.add_argument("hedef", type=Path, nargs="?")
    args = parser.parse_args()
    if args.al and not (args.kontrol or args.yedek or args.hedef):
        saved = snapshot(Path(__file__).parent, date.today(), manual=True)
        print("Manuel yedek oluşturuldu ve doğrulandı.", saved.name)
    elif args.kontrol and not (args.al or args.yedek or args.hedef):
        print(len(verify(args.kontrol))-1, "PDF ve veritabanı doğrulandı.")
    elif args.yedek and args.hedef and not (args.al or args.kontrol):
        restore(args.yedek, args.hedef)
        print("Geri yüklenen dosyalar doğrulandı.")
    else:
        parser.error("--al, --kontrol KLASOR veya YEDEK YENI_KLASOR kullanın.")
