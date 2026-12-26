"""Chrome ile geçici kitaplıkta kartların ve sıralamanın tarayıcı testi."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import threading
import secrets
import logging
from flask import session
from werkzeug.serving import make_server
import bgui6_server as s

TEST = """
<script>
window.addEventListener('load', async () => {
    const byId = id => document.getElementById(id);
    const order = () => [...document.querySelectorAll('.book-card')].map(c=>c.dataset.id).join('');
    const check = (val,msg) => {if(!val) throw Error(msg)};
    function sort(mode,expected) {
        byId('bookSort').value=mode;
        byId('bookSort').dispatchEvent(new Event('change'));
        check(order()===expected,mode+' '+order());
    }
    try {
        document.title='cards';
        const overlay=byId('readerOverlay');
        overlay.hidden=false;
        overlay.style.width='360px';
        check(byId('readerChrome').scrollWidth<=360 || innerWidth>900,'araçlar taştı');
        byId('wordOpen').click();
        check(byId('wordTools').open && byId('wordTools').offsetWidth<=innerWidth,'sözlük');
        byId('wordClose').click();
        overlay.hidden=true;
        overlay.style.width='';
        const card = document.querySelector('.book-card[data-id="1"]');
        const meter = card.querySelector('.cardPosition');
        const user = document.documentElement.dataset.themeUser;
        if(user==='1'){
            check(!meter.hidden && meter.textContent.trim()==='%50','meter');
            check(meter.querySelector('.positionTrack span').style.width==='50%','width');
            check(document.querySelector('[data-id="3"] .cardPosition').hidden,'unread');
            if(innerWidth<600) check(order()==='123','saved order');
            sort('old','123'); sort('new','321'); sort('title','231');
            sort('author','312'); sort('pages','213'); sort('recent','123');
            history.replaceState(null,'','#favorites');
            window.dispatchEvent(new Event('hashchange'));
            byId('stateFilter').value='reading';
            byId('stateFilter').dispatchEvent(new Event('change'));
            sort('title','231');
            check(!card.hidden && byId('resultCount').textContent==='1 kitap','favorites');
            byId('resetFilters').click();
            check(byId('resultCount').textContent==='2 kitap','saved');
            history.replaceState(null,'','#library');
            window.dispatchEvent(new Event('hashchange'));
            const search = byId('bookSearch');
            search.value='Işık';
            search.dispatchEvent(new Event('input'));
            sort('new','321');
            check(!card.hidden && byId('resultCount').textContent==='1 kitap','filter');
            byId('asList').click();
            check(meter.offsetWidth>0 && meter.offsetWidth<=card.offsetWidth,'list');
            check(byId('bookSort').getBoundingClientRect().right<=innerWidth+1,'mobile');
            const row=document.querySelector('.history-grid [data-book-id="1"]');
            row.dataset.page='8';
            window.testRefresh();
            check(meter.textContent.trim()==='%80','refresh');
            sort('old','123');
        } else if(user==='guest'){
            check(!meter.hidden && meter.textContent.trim()==='%30','guest');
            sort('recent','132');
        } else {
            check(meter.hidden && order()==='321','account');
        }
        const cover = byId('archiveCover'), frame = cover.parentElement;
        const sample = document.createElement('canvas');
        sample.width=80; sample.height=120;
        const ctx=sample.getContext('2d');
        for (const color of ['#b32424','#2459b3','#777777',null]) {
            ctx.fillStyle=color || 'black';
            ctx.fillRect(0,0,80,120);
            const src=color ? sample.toDataURL() : 'data:image/png;base64,AAAA';
            card.querySelector('img').src=src;
            const ready=new Promise(resolve=>cover.addEventListener(color?'load':'error',resolve,{once:true}));
            card.querySelector('.book-cover-link').click();
            document.title='cover '+color;
            await ready;
            // Yükleme olayının tüm dinleyicileri tamamlandıktan sonra denetle.
            await new Promise(resolve=>setTimeout(resolve,0));
            const tint=frame.style.getPropertyValue('--cover-light');
            const background=getComputedStyle(frame).backgroundImage;
            check(cover.hidden===!color,'fallback');
            check(color ? background.includes('radial-gradient') : background==='none','light');
            if(color==='#b32424') check(tint.startsWith('rgb(225 '),'red');
            else if(color==='#2459b3') check(tint.endsWith(' 225)'),'blue');
            else check(!tint,'stale');
            if(color) check(cover.src===src && cover.getBoundingClientRect().width>0,'original');
            byId('archiveBack').click();
        }
        async function openDetails(button){
            const ready = new Promise(resolve=>{
                const observer=new MutationObserver(()=>{
                    if(byId('archiveMeta').textContent.includes('PDF')){
                        observer.disconnect();
                        resolve();
                    }
                });
                observer.observe(byId('archiveMeta'),{childList:true});
            });
            document.title='details '+button.dataset.bookId;
            button.click();
            await ready;
        }
        await openDetails(card.querySelector('.book-cover-link'));
        if(user==='1'){
            document.title='collection';
            byId('archiveCollections').click();
            const dialog=byId('collectionDialog');
            check(dialog.open,'collections');
            const waitForChange=()=>new Promise((resolve,reject)=>{
                setTimeout(()=>reject(Error('koleksiyon '+byId('collectionStatus').textContent)),2200);
                const obs=new MutationObserver(()=>{obs.disconnect();resolve()});
                obs.observe(byId('collectionList'),{childList:true});
            });
            byId('collectionName').value='Deneme '+innerWidth;
            let wait=waitForChange();
            byId('collectionForm').requestSubmit();
            await wait;
            wait=waitForChange();
            byId('collectionList').lastElementChild.querySelector('button').click();
            await wait;
            byId('collectionClose').click();
            const filter=byId('collectionFilter');
            filter.selectedIndex=filter.options.length-1;
            filter.dispatchEvent(new Event('change'));
            check(!card.hidden && byId('resultCount').textContent==='1 kitap','collection filter');
            byId('resetFilters').click();
        }
        const panel=byId('archiveSummary');
        if(user==='guest') check(!panel,'guest privacy');
        else {
            check(!panel.hidden && !panel.open,'summary');
            panel.querySelector('summary').click();
            check(panel.open && panel.scrollWidth<=panel.clientWidth+1,'panel size');
            if(user==='1'){
                check(byId('archivePosition').textContent==='Sayfa 5 / 10 · %50','page');
                check(byId('archiveFirst').textContent==='Bilinmiyor','legacy');
                check(byId('archiveLast').textContent!=='—','last date');
                check(byId('archiveBookmarks').textContent==='1','bookmark count');
            } else {
                check(byId('archiveProgress').hidden && byId('archiveBookmarks').textContent==='0','private');
            }
        }
        const info=byId('archivePublication');
        check(!info.hidden && info.querySelector('[data-field="publisher"]').textContent==='Çınar & Co','publisher');
        check(info.querySelector('[data-field="translator"]').parentElement.hidden,'blank');
        check(info.scrollWidth<=info.clientWidth+1,'layout');
        if(user==='1'){
            byId('archiveEdit').click();
            check(byId('edit-publication_year').value==='2023' && byId('edit-publisher').value==='Çınar & Co','edit');
            byId('cancelEditBook').click();
        } else byId('archiveBack').click();
        await openDetails(document.querySelector('[data-id="2"] .book-cover-link'));
        check(info.hidden,'empty info');
        if(panel) check(!panel.open && byId('archiveBookmarks').textContent==='0','reset');
        byId('archiveBack').click();
        document.title='theme';
        byId('themeOpen').click();
        const scale=byId('uiSize');
        if(user!=='1') check(scale.value==='100','personal typography');
        const preview=byId('typeSample');
        byId('uiReset').click();
        await new Promise(resolve=>setTimeout(resolve,400));
        const normal=parseFloat(getComputedStyle(preview).fontSize);
        scale.value='130';
        scale.dispatchEvent(new Event('input'));
        await new Promise(resolve=>setTimeout(resolve,400));
        check(parseFloat(getComputedStyle(preview).fontSize)>normal,'text size '+normal+' '+getComputedStyle(preview).fontSize+' '+scale.value);
        byId('uiReset').click();
        check(scale.value==='100','reset');
        byId('themeClose').click();
        if(user==='guest') check(!byId('statsOpen'),'guest stats');
        else {
            const status=byId('statsMessage');
            const waitStats=()=>new Promise((resolve,reject)=>{
                const observer=new MutationObserver(()=>{
                    if(status.textContent!=='Yükleniyor…'){
                        observer.disconnect();
                        resolve();
                    }
                });
                observer.observe(status,{childList:true});
                setTimeout(()=>reject(Error('stats timeout')),2500);
            });
            let changed=waitStats();
            byId('statsOpen').click();
            await changed;
            check(byId('statsChart').children.length===7,'chart');
            check(byId('readingStats').scrollWidth<=byId('readingStats').clientWidth+1,'chart width');
            if(user==='2') check(byId('goalMinutes').value==='0','private goals');
            byId('goalMinutes').value='20';
            byId('goalPages').value='10';
            changed=waitStats();
            byId('statsForm').requestSubmit();
            await changed;
            check(byId('statsMeters').querySelectorAll('progress').length===2,'goals');
            byId('statsClose').click();
        }
        document.title='PASS-'+user;
    } catch(e) { document.title='FAIL-'+e.message; }
});
</script>"""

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
            response.set_data(html.replace('</body>', TEST+'</body>'))
        return response

    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    chrome=Path('C:/Program Files/Google/Chrome/Application/chrome.exe')
    with make_server('127.0.0.1',0,s.app,threaded=True) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            for uid,width in [(1,1280),(2,1280),(0,1280),(1,390)]:
                result=subprocess.run([str(chrome),'--headless','--disable-background-networking',
                    '--no-first-run','--disable-extensions','--user-data-dir='+str(root/'chrome'),
                    f'--window-size={width},950','--virtual-time-budget=12000','--dump-dom',
                    f'http://127.0.0.1:{server.server_port}/?uid={uid}'],
                    capture_output=True,timeout=45,check=True)
                title=result.stdout.decode('utf8').split('<title>')[1].split('</title>')[0]
                print(width,title,flush=True)
                assert title=='PASS-'+str(uid or 'guest')
        finally:
            server.shutdown()
