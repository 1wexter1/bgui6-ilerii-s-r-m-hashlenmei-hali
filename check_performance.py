"""Tarayıcı ile geçici kitaplıkta okuyucu yük testi. Gerçek PDF.js için CDN erişimi gerekir."""
import sys
import secrets
import tempfile
import threading
from pathlib import Path

from flask import request
from werkzeug.serving import make_server
import bgui6_server as s

SCRIPT = """
<script>
addEventListener('load', async () => {
    const report=async msg=>{document.body.replaceChildren(msg);await fetch('/result',{method:'POST',body:msg});};
    const wait = ms => new Promise(resolve => setTimeout(resolve,ms));
    const $ = id => document.getElementById(id);
    const page = n => $('readerPagesList').children[n-1];
    const ready = n => page(n)?.querySelector('.textLayer span');
    const check = (ok,msg) => { if (!ok) throw Error(msg); };
    const until = async (fn,msg) => {
        for(let i=0;i<2400;i++){if(fn())return;await wait(50);}
        throw Error(msg+' '+$('readerError').textContent);
    };
    const jump = n => { $('pageNumber').value=n; $('pageNumber').dispatchEvent(new Event('change')); };
    let peak=0, count=0, pixels=0, draws=0, toneMs=0;
    const context=HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext=function(type,...args){
        if(type==='2d' && this.closest('.reader-page') && !this.dataset.measured){
            this.dataset.measured='1';
            pixels+=this.width*this.height;
            draws++;
        }
        return context.call(this,type,...args);
    };
    const convert=darken;
    darken=function(...args){
        const start=performance.now();
        try{return convert(...args);}finally{toneMs+=performance.now()-start;}
    };
    const errors=[];
    addEventListener('error',e=>errors.push(e.message));
    addEventListener('unhandledrejection',e=>errors.push(String(e.reason)));
    const timer=setInterval(()=>{
        const canvases=[...document.querySelectorAll('.reader-page canvas')];
        count=Math.max(count,canvases.length);
        peak=Math.max(peak,canvases.reduce((s,c)=>s+4*c.width*c.height,0));
    },20);
    try {
        check(window.pdfjsLib,'PDF.js yüklenemedi');
        const stage = async name => check((await fetch('/phase',{method:'POST',body:name+' '+Math.round(performance.now())})).ok,name);
        await stage('hazır');
        await wait(3000);
        await stage('açılış');
        const started=performance.now();
        document.querySelector('.open-reader').click();
        $('archiveRead').click();
        await until(()=>ready(1),'ilk sayfa');
        await stage("ilk sayfa "+Math.round(performance.now()-started)+" ms");
        if(window.onlyOpen){await report("OK");return;}
        const tools=$('readerChrome'), toggle=$('autoHideTools'), content=$('readerContent');
        const originalHeight=content.clientHeight;
        check(!toggle.checked && !tools.inert,'varsayılan görünüm');
        $('readerMenuButton').click();
        document.querySelector('[data-reader-tab="settings"]').click();
        const guide=$('readingGuide'), band=$('guideBand'), grip=$('guideGrip');
        check(guide.hidden,'cetvel başlangıcı');
        $('guideToggle').click();
        $('guideSize').value='84';
        $('guideSize').dispatchEvent(new Event('input'));
        check(!guide.hidden && band.offsetHeight===84 && content.clientHeight===originalHeight,'cetvel boyutu');
        const before=band.offsetTop;
        grip.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowDown',bubbles:true}));
        check(band.offsetTop>before && $('pageNumber').value==='1','cetvel hareketi');
        check(getComputedStyle(guide).pointerEvents==='none','metin erişimi');
        $('guideReset').click();
        check(band.offsetHeight===52,'cetvel sıfırlama');
        $('turnRight').click();
        await until(()=>ready(1) && page(1).querySelector('.paperSurface'),'döndürme');
        const box=page(1).querySelector('canvas').getBoundingClientRect();
        check(box.width>box.height && $('pageAngle').value==='90°','sayfa yönü');
        const r=originalRect({x:.5,y:.25,w:.125,h:.25},90);
        check(r.x===.25 && r.y===.375 && r.w===.25 && r.h===.125,'vurgu koordinatı');
        $('turnReset').click();
        $('trimMargins').click();
        await until(()=>ready(1) && page(1).querySelector('.paperSurface'),'kenar');
        const sample=document.createElement('canvas'), ctx=sample.getContext('2d');
        sample.width=sample.height=100;
        ctx.fillStyle='white';ctx.fillRect(0,0,100,100);
        ctx.fillStyle='black';ctx.fillRect(20,20,60,60);
        check(paperMargins(sample).every(v=>v===.12),'beyaz kenar');
        ctx.fillRect(0,0,100,100);
        check(paperMargins(sample).every(v=>v===0),'tam sayfa koruması');
        check(page(1).querySelector('.paperSurface').style.transform.includes('scale(1)'),'kapak');
        $('trimMargins').click();
        await until(()=>ready(1) && !page(1).querySelector('.paperSurface'),'sıfırlama');
        const size=$('pdfSize');
        size.value='125';
        size.dispatchEvent(new Event('input'));
        await wait(450);
        check($('zoomValue').textContent==='125%' && localStorage.getItem('bibliotheca.pdfSize.'+document.documentElement.dataset.themeUser)==='125','PDF boyutu');
        $('pdfSizeReset').click();
        await wait(450);
        check($('zoomValue').textContent==='100%' && $('pageNumber').value==='1','boyut sıfırlama');
        toggle.click();
        $('closeReaderDrawer').click();
        await wait(3400);
        check(tools.inert && content.clientHeight>originalHeight,'gizleme');
        check(Math.abs(guide.clientHeight-content.clientHeight)<=1,'gizlemede cetvel');
        content.click();
        await wait(300);
        check(!tools.inert && content.clientHeight===originalHeight,'dokunma');
        $('pdfFindOpen').click();
        await wait(3300);
        check(!tools.inert,'arama');
        $('pdfFindClose').click();
        content.focus();
        check(localStorage.getItem('bibliotheca.autoHideTools.'+document.documentElement.dataset.themeUser)==='1','okuyucu tercihi');
        await wait(3400);
        check(tools.inert,'arama sonrası');
        content.dispatchEvent(new PointerEvent('pointermove',{pointerType:'mouse',clientY:8,bubbles:true}));
        check(!tools.inert,'üst kenar');
        const selection=window.getSelection();
        selection.selectAllChildren(ready(1));
        await wait(3300);
        check(!tools.inert && !selection.isCollapsed,'metin seçimi');
        selection.removeAllRanges();
        await wait(3400);
        check(tools.inert,'seçim sonrası');
        document.dispatchEvent(new KeyboardEvent('keydown',{key:'Tab',bubbles:true}));
        check(!tools.inert,'klavye');
        $('readerMenuButton').click();
        await wait(3300);
        check(!tools.inert,'panel');
        $('closeReaderDrawer').click();
        toggle.click();
        await wait(300);
        $('guideToggle').click();
        check(guide.hidden,'cetvel kapatma');
        const first=page(1).querySelector('canvas');
        for(let i=10;i<=990;i+=20){
            page(i).scrollIntoView({behavior:'instant'});
            await wait(22);
        }
        jump(998);
        await until(()=>ready(998),'998');
        check(!first.width && !first.isConnected,'eski tuval');
        await until(()=>page(998).querySelector('.reading-copy'),'gece modu');
        const area=$('readerContent');
        area.scrollBy({top:260,behavior:'instant'});
        await wait(180);
        const fraction=()=> (area.getBoundingClientRect().top-page(998).getBoundingClientRect().top)/page(998).offsetHeight;
        const start=fraction();
        for(let i=0;i<8;i++)$('zoomIn').click();
        await wait(300);
        await until(()=>ready(998) && parseFloat(page(998).querySelector('canvas').style.width)>parseFloat(first.style.width)*1.7,'yakınlaştırma');
        check(Math.abs(start-fraction())<0.02,'konum '+start+' '+fraction());
        for(let i=0;i<12;i++)$('zoomOut').click();
        await wait(350);
        jump(1);
        await until(()=>ready(1),'ilk sayfaya dönüş');
        jump(500);
        await until(()=>ready(500),'500');
        check(count<16,'tuval sayısı '+count);
        $('readerClose').click();
        await until(()=>!document.querySelector('.reader-page canvas'),'kapatma');
        check(!errors.length,errors.join());
        await stage('kapandı');
        await wait(5000);
        await report('OK '+count+' tuval, '+(peak/1048576).toFixed(1)+' MiB, '+draws+' çizim, '+(pixels/1e6).toFixed(2)+' MP, renk dönüşümü '+Math.round(toneMs)+' ms');
    } catch(e) {await report('HATA '+e.message+' '+errors.join());}
    clearInterval(timer);
});
</script>
"""

def run(root):
    s.DB_PATH=root/'test.db'
    s.BOOKS_DIR=root
    s.app.config.update(TESTING=True,SECRET_KEY=secrets.token_hex(32),SESSION_COOKIE_NAME='bgui_test_'+secrets.token_hex(6))
    s.init_db()
    large = '--buyuk' in sys.argv
    if '--gib' in sys.argv:
        from test_pdf_gib import generate
        large = True
        generate(root/'test.pdf',compact='--toplu' in sys.argv)
        with s.pymupdf.open(root/'test.pdf') as pdf:
            assert len(pdf)==1000 and 'Sayfa 998' in pdf[997].get_text()
    else:
        with s.pymupdf.open() as pdf:
            for n in range(1000):
                page=pdf.new_page(width=595,height=420 if n%7==3 else 842)
                if large:
                    # 1.000 farklı ham görüntü, geçici ve sıkıştırılmamış PDF.
                    samples=bytes([200+n%40,210+n%35,230])+n.to_bytes(3,'big')
                    pix=s.pymupdf.Pixmap(s.pymupdf.csRGB,168,240,samples*(168*120),False)
                    page.insert_image(page.rect,pixmap=pix,keep_proportion=False)
                page.insert_text((40,80),f'Sayfa {n+1}')
            pdf.save(root/'test.pdf',use_objstms=int('--packed' in sys.argv))
    with s.get_db() as db:
        db.execute("INSERT INTO books(title,filename) VALUES('Deneme','test.pdf')")
    if '--member' in sys.argv:
        with s.get_db() as db:
            db.execute("INSERT INTO profiles(name) VALUES ('Test')")
        @s.app.before_request
        def login():
            if request.path=='/':
                with s.get_db() as db:
                    s.start_device(db,s.session,1,0,'Test')
    print('PDF MiB',round((root/'test.pdf').stat().st_size/1048576,1),flush=True)
    import os, logging
    logging.getLogger('werkzeug').setLevel(logging.ERROR)
    print('PID',os.getpid(),flush=True)
    partial=[]
    event=threading.Event()
    results=[]
    if sys.platform=='win32':
        import check_ram
        peak=check_ram.start(event)


    @s.app.after_request
    def inject(response):
        if request.path=='/pdf/1' and response.status_code==206:
            partial.append(response.content_length)
        if request.path=='/':
            response.set_data(response.get_data().replace(b'</body>',(('<script>window.onlyOpen=true</script>' if '--open' in sys.argv else '')+SCRIPT).encode()+b'</body>'))
        return response

    @s.app.post('/phase')
    def phase():
        label = request.get_data(as_text=True)
        if label.startswith('ilk sayfa') and '--buyuk' in sys.argv and '--packed' not in sys.argv:
            assert sum(partial)<16*1024**2, 'Açılışta aşırı veri okundu'
        print(label,len(partial),round(sum(partial)/1048576,2),'MiB',
              check_ram.sample() if sys.platform=='win32' else '',flush=True)
        return 'ok'

    @s.app.post('/result')
    def report():
        results.append(request.get_data(as_text=True))
        event.set()
        return 'ok'

    with make_server('127.0.0.1',0,s.app,threaded=True) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        print(f'Tarayıcıda açın http://127.0.0.1:{server.server_port}/',flush=True)
        try:
            if not event.wait(480):
                raise TimeoutError('Tarayıcı yanıt vermedi')
            print(results[0],flush=True)
            if sys.platform=='win32':
                print('Sistem ve sunucu MiB',peak,check_ram.sample())
            if large:
                print('Kısmi yanıt sayısı',len(partial))
                assert partial
            assert results[0].startswith('OK')
        finally:
            server.shutdown()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))

