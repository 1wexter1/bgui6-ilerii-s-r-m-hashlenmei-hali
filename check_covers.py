"""Geçici 300 kitapla ilk ekran ve tekrar yükleme ölçümü."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess, threading, secrets, logging, time, shutil
from werkzeug.serving import make_server
import bgui6_server as s

with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    root=Path(tmp)
    s.DB_PATH=root/'test.db'
    s.BOOKS_DIR=root
    s.app.secret_key=secrets.token_hex()
    s.init_db()
    with s.pymupdf.open() as pdf:
        page=pdf.new_page()
        for i in range(100):
            page.draw_rect((i*5,10,i*5+70,810),color=(0.1,0.2,0.3),fill=(i/100,.25,.68))
        page.insert_text((100,400),'Bibliotheca',fontsize=42)
        pdf.save(root/'sample.pdf')
    with s.get_db() as db:
        for i in range(300):
            name=str(i)+'.pdf'
            shutil.copyfile(root/'sample.pdf',root/name)
            db.execute("INSERT INTO books(title,author,filename) VALUES(?,?,?)",('Kitap '+str(i),'Yazar',name))
            db.execute("INSERT INTO book_pages(book_id,page_number) VALUES(?,1)",(i+1,))
    metrics=[]
    @s.app.after_request
    def track(response):
        if s.request.path=='/':
            html=response.get_data(as_text=True).replace('<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>','')
            response.set_data(html.replace('</body>',"""<script>
            window.addEventListener('load',async()=>{
              const imgs=[...document.querySelectorAll('.book-cover-image')];
              const visible=imgs.filter(x=>x.getBoundingClientRect().top<innerHeight);
              await new Promise(resolve=>setTimeout(resolve,3000));
              if(location.search==='?run=2'){
                const last=imgs.at(-1);
                if(last.hasAttribute('src')){document.title='EARLY';return;}
                last.scrollIntoView({behavior:'instant'});
                for(let n=0;n<100 && !last.naturalWidth;n++) await new Promise(resolve=>setTimeout(resolve,100));
                await fetch('/scroll-test',{method:'POST',body:String(last.naturalWidth)});
              }
              document.title=imgs.length===300 && visible.length && visible.every(x=>x.naturalWidth>0)?'PASS':'FAIL '+visible.length;
            });</script></body>"""))
        if s.request.path.startswith('/cover/'):
            metrics.append((response.status_code,response.content_length or 0))
        return response
    scrolled=threading.Event()
    @s.app.post('/scroll-test')
    def scroll_test():
        if int(s.request.get_data(as_text=True))>0:
            scrolled.set()
        return 'ok'
    client=s.app.test_client()
    url='/cover/1?size=card'
    card=client.get(url)
    assert card.status_code==200
    tag=card.headers['ETag']
    assert client.get(url,headers={'If-None-Match':tag}).status_code==304
    from unittest.mock import patch
    with patch.object(s.pymupdf,'open',side_effect=AssertionError('tekrar açıldı')):
        assert client.get(url).data==card.data
    full=client.get('/cover/1')
    assert s.pymupdf.Pixmap(card.data).width<=440<s.pymupdf.Pixmap(full.data).width
    with s.pymupdf.open() as pdf:
        pdf.new_page().insert_text((50,50),'Yeni kitap')
        pdf.save(root/'changed.pdf')
    (root/'changed.pdf').replace(root/'0.pdf')
    fresh=client.get(url,headers={'If-None-Match':tag})
    assert fresh.status_code==200 and fresh.data!=card.data
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    with make_server('127.0.0.1',0,s.app,threaded=True) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            for i in range(2):
                metrics.clear()
                result=subprocess.run(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless',
                    '--disable-background-networking','--no-first-run','--disable-extensions','--user-data-dir='+str(root/'chrome'),
                    '--window-size=1280,950','--virtual-time-budget=12000','--dump-dom',
                    f'http://127.0.0.1:{server.server_port}/?run={i}'],capture_output=True,timeout=70,check=True)
                title=result.stdout.decode('utf8').split('<title>')[1].split('</title>')[0]
                print(title,len(metrics),'istek',sum(n for status,n in metrics if status==200),'bayt',flush=True)
                assert title=='PASS' and len(metrics)<60
            metrics.clear()
            with subprocess.Popen(['C:/Program Files/Google/Chrome/Application/chrome.exe','--headless',
                    '--disable-background-networking','--no-first-run','--disable-extensions','--user-data-dir='+str(root/'scroll'),
                    '--window-size=1280,950',f'http://127.0.0.1:{server.server_port}/?run=2'],
                    stderr=subprocess.DEVNULL) as browser:
                try:
                    assert scrolled.wait(45),metrics[:20]
                    print('Son kart geçti',len(metrics))
                finally:
                    browser.terminate()
        finally:
            server.shutdown()
