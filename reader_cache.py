"""Okuyucu için geçici PDF kopyaları. Özgün dosyayı hiçbir zaman değiştirme."""
import shutil
import tempfile
import threading
import uuid
from pathlib import Path
import pymupdf

MIB = 1024**2
LIMIT = 2 * 1024 * MIB
_lock = threading.Lock()
_directory = None
_copies = {}


def reader_path(source):
    global _directory
    stat = source.stat()
    if stat.st_size < 16*MIB:
        return source
    key = (source,stat.st_size,stat.st_mtime_ns)
    # Hazır kopyanın sonraki aralık isteklerini yeni kitap hazırlığı bekletmesin.
    cached = _copies.get(key)
    if cached is not None:
        return cached
    with _lock:
        if key in _copies:
            return _copies[key]
        target = None
        try:
            if _directory is None:
                _directory = tempfile.TemporaryDirectory(prefix='bibliotheca-reader-',ignore_cleanup_errors=True)
            folder = Path(_directory.name)
            used = sum(p.stat().st_size for p in folder.iterdir())
            if used+stat.st_size+16*MIB > LIMIT or shutil.disk_usage(folder).free < stat.st_size+512*MIB:
                return source
            with pymupdf.open(source) as doc:
                if (doc.needs_pass or doc.is_repaired or doc.get_sigflags()>0
                        or doc.metadata.get('encryption') or len(doc)<20):
                    return source
                target = folder / (uuid.uuid4().hex+'.pdf')
                if target.exists():
                    return source
                doc.save(target,use_objstms=1,no_new_id=True)
                with pymupdf.open(target) as packed:
                    if len(packed)!=len(doc) or packed.is_repaired or used+target.stat().st_size>LIMIT:
                        raise ValueError('Geçersiz okuma kopyası')
            _copies[key]=target
            return target
        except Exception:
            if target:
                try:
                    target.unlink(missing_ok=True)
                except OSError:
                    pass
            return source
        finally:
            # Aynı dosyanın parçalarında tek bir gösterim kullan.
            _copies.setdefault(key,source)


def forget(source):
    with _lock:
        for key in list(_copies):
            if key[0]!=source:
                continue
            target=_copies.pop(key)
            if target!=source:
                try:
                    target.unlink(missing_ok=True)
                except OSError:
                    pass
