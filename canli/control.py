import msvcrt, re, subprocess, sys, time, webbrowser
from pathlib import Path

root = Path(__file__).resolve().parent
status = root / 'Canli-Baglanti.txt'

def running():
    with (root/'live.lock').open('a+b') as f:
        try:
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            return True
        return False

def reachable(url):
    from http.client import HTTPSConnection, HTTPException
    from urllib.parse import urlsplit
    connection = HTTPSConnection(urlsplit(url).hostname, timeout=4)
    try:
        connection.request('HEAD', '/')
        response = connection.getresponse()
        return response.status == 401 and 'Bibliotheca' in response.getheader('WWW-Authenticate', '')
    except (OSError, HTTPException):
        return False
    finally:
        connection.close()


def main():
    if 'stop' in sys.argv:
        if running():
            (root/'live-stop.flag').write_text('stop')
            for _ in range(40):
                time.sleep(.25)
                if not running(): break
        print('Kapanma bekleniyor. Tekrar kontrol edin.' if running() else 'Canlı paylaşım kapalı.')
        return
    print('Bibliotheca CANLI | Gerçek kitaplıktaki değişiklikler kalıcıdır.')
    old = status.stat().st_mtime_ns if status.exists() else None
    proc = None
    if not running():
        proc = subprocess.Popen([str(Path(sys.executable).with_name('pythonw.exe')),str(root/'live.py')],
            cwd=root, creationflags=subprocess.CREATE_NO_WINDOW)
    attempts = 0
    for n in range(180):
        if n%10 == 0: print('Cloudflare bağlantısı kontrol ediliyor…', n, 'sn', flush=True)
        if status.exists() and (not proc or status.stat().st_mtime_ns != old):
            text = status.read_text(encoding='utf8')
            match = re.search(r'^https://[a-z0-9-]+\.trycloudflare\.com$', text, re.M)
            if match and running():
                if not reachable(match[0]):
                    attempts += 1
                    if attempts == 1:
                        print('Adres oluşturuldu. Giriş ekranının erişilebilir olması bekleniyor…', flush=True)
                    if attempts >= 12:
                        print('Adres henüz doğrulanamadı. Yayını yeniden başlatmadan biraz sonra aynı dosyayı açın.')
                        return
                    time.sleep(3)
                    continue
                if not running() or status.read_text(encoding='utf8') != text:
                    return
                if '--check' in sys.argv:
                    print(match[0])
                    return
                print(text)
                print('Pencereyi kapatsanız da yayın sürer. Bitirmek için Canlı Durdur dosyasını açın.')
                webbrowser.open(match[0])
                return
            if text.startswith('Hata:'):
                print(text)
                return
        if proc and proc.poll() is not None and not running(): break
        time.sleep(1)
    print('Bağlantı açılamadı. İnternet bağlantısını ve canli klasörünü kontrol edin.')

main()
