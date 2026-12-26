"""Yalnız bu süreçte yaşayan bağımsız, yerel deneme kitaplığı."""
import secrets
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import bgui6_server as s


def prepare(root):
    s.DB_PATH = root/'deneme.db'
    s.BOOKS_DIR = root/'books'
    s.BOOKS_DIR.mkdir()
    s.app.config.update(SECRET_KEY=secrets.token_hex(32), SESSION_COOKIE_NAME='bibliotheca_deneme',
                        DEMO_LIBRARY=True)
    s.init_db()
    accounts = {}
    with s.get_db() as db:
        for name, role in [('DenemeAdmin','admin'), ('DenemeUye','member')]:
            password = secrets.token_urlsafe(12)
            accounts[name] = password
            db.execute("""INSERT INTO profiles(name,role,password_hash,email,email_verified)
                          VALUES(?,?,?,?,1)""",
                       (name,role,s.generate_password_hash(password),name.lower()+'@example.invalid'))
    return accounts


if __name__ == '__main__':
    with TemporaryDirectory() as tmp, patch.object(s.smtplib,'SMTP',side_effect=RuntimeError('Deneme modunda posta kapalı.')):
        print('Geçici kitaplık · Gerçek hesaplarını kullanma. Kapatınca deneme verileri silinir.')
        for name, password in prepare(Path(tmp)).items():
            print(f'{name}   Şifre  {password}')
        s.app.run(host='127.0.0.1',port=5001,debug=False,use_reloader=False)

