"""Geçici kitaplıkta farklı ekran genişliklerini Chrome ile denetle."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import threading
import secrets
import logging
from flask import session
from werkzeug.serving import make_server
import bgui6_server as s

with TemporaryDirectory() as tmp:
    root = Path(tmp)
    s.DB_PATH = root/'demo.db'
    s.BOOKS_DIR = root
    s.app.secret_key = secrets.token_hex()
    s.init_db()
    with s.get_db() as db:
        db.execute("INSERT INTO profiles(name) VALUES ('Ada'),('Ece')")
        for title,author,count in [('Zaman','Işık',10),('Çam','Zeynep',30),('İnci','Ada',5)]:
            bid = db.execute("INSERT INTO books(title,author,filename) VALUES (?,?,?)",
                             (title,author,title+'.pdf')).lastrowid
            db.executemany('INSERT INTO book_pages(book_id,page_number) VALUES (?,?)',
                           [(bid,i+1) for i in range(count)])
        db.execute("UPDATE profiles SET role='admin' WHERE id=1")
        db.execute("UPDATE books SET publisher='Çınar & Co',publication_year='2023',isbn='9780306406157',language='Türkçe' WHERE id=1")
        db.execute("INSERT INTO book_marks VALUES (1,1,'saved'),(2,1,'saved')")
        db.execute("INSERT INTO reading_states VALUES (1,1,'reading'),(3,1,'reading')")
        db.execute("INSERT INTO bookmarks(profile_id,book_id,page_number) VALUES (1,1,2)")
        db.execute("INSERT INTO reading_progress(profile_id,book_id,page_number) VALUES (1,2,9),(1,1,5)")

        db.execute("UPDATE profiles SET email=? WHERE id=1",('test'*14+'@example.com',))
    @s.app.before_request
    def demo():
        if s.request.path=='/':
            session.clear()
            uid=s.request.args.get('uid',type=int)
            if uid in (1,2):
                with s.get_db() as db:
                    s.start_device(db, session, uid, 0, 'Test')

    @s.app.after_request
    def test(response):
        if s.request.path=='/' and response.status_code==200:
            html=response.get_data(as_text=True)
            html=html.replace('<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>', '')
            html=html.replace('<head>', '''<head><script>
                localStorage.setItem('bibliotheca_guest_v2_progress_1','3');
                localStorage.setItem('bibliotheca_guest_v2_lastRead_1','123');
            </script>''')
            marker='<script src="/static/js/app.js'
            html=html.replace(marker, """<script>
                const originalBind=window.bindShelfCards;
                window.bindShelfCards=(...args)=>window.testRefresh=originalBind(...args);
            </script>"""+marker)
            response.set_data(html)
        return response

    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    chrome=Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
    @s.app.get('/mobile-test')
    def mobile_test():
        return """<!doctype html><title>starting</title><body><script>
        (async()=>{
          const errors=[];
          for(const url of ['/?uid=1','/hesap','/yonetim','/?uid=0']){
            const html=await (await fetch(url)).text();
            const frame=document.createElement('iframe');
            frame.height=725;
            frame.width=320;
            const loaded=new Promise(done=>frame.onload=done);
            frame.srcdoc=html;
            document.body.append(frame);
            await loaded;
            const doc=frame.contentDocument;
            const $=id=>doc.getElementById(id);
            function measure(label,el){
              if(!el || !el.clientWidth) throw Error(url+' '+label);
              for(const width of [320,360,390,430,700,844]){
                frame.height=width===844?390:725; frame.width=width;
                void frame.offsetWidth;
                if(frame.contentWindow.innerWidth!==width) throw Error('width '+frame.contentWindow.innerWidth);
                if(label==='C4' && width<=720 && $('archiveBack').offsetHeight<44) throw Error('back');
                if(label==='stats' && width<=480 && $('todayTime').parentElement.offsetWidth<180) throw Error('stats layout');
                if(label==='settings' && width<=480 && !doc.querySelector('.settings nav a')) throw Error('nav');
                if(el.scrollWidth>el.clientWidth+1) errors.push(url+' '+label+' '+width+' +'+(el.scrollWidth-el.clientWidth));
              }
            }
            measure('body',doc.documentElement);
            if(url.startsWith('/?')){
              measure('top',doc.querySelector('.topbar'));
              measure('grid',$('bookGrid'));
              $('asList').click();
              measure('list',$('bookGrid'));
              $('asGrid').click();
              if($('accountOpen')){
                $('accountOpen').click();
                measure('login',$('accountModal'));
                $('accountModal').close();
              }
              if($('openProfile')){
                $('openProfile').click();
                measure('profile',$('profilePanel'));
                $('closeProfile').click();
                $('statsOpen').click();
                $('statsBody').hidden=false;
                measure('stats',$('readingStats'));
                $('statsClose').click();
              }
              $('archive').showModal();
              $('archiveTitle').textContent='Kitap'.repeat(16);
              $('archiveDescription').textContent='Kitap açıklaması '.repeat(100);
              measure('C4',$('archive'));
              $('archive').close();
            }else{
              doc.querySelectorAll('details').forEach(el=>el.open=true);
              measure('settings',doc.querySelector('.settings main'));
            }
            frame.remove();
          }
          document.title=errors.join(', ') || 'PASS';
        })().catch(e=>document.title='error '+e.message);
        </script>"""

    with make_server('127.0.0.1',0,s.app,threaded=True) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            result=subprocess.run([str(chrome),'--headless','--disable-background-networking',
                '--no-first-run','--disable-extensions','--user-data-dir='+str(root/'chrome'),
                '--virtual-time-budget=15000','--dump-dom',f'http://127.0.0.1:{server.server_port}/mobile-test'],
                capture_output=True,timeout=65,check=True)
            title=result.stdout.decode('utf8').split('<title>')[1].split('</title>')[0]
            print(title,flush=True)
            assert title=='PASS'
        finally:
            server.shutdown()
