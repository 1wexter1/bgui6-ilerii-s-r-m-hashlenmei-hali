// Tarayıcıdan bağımsız yarış ve bellek sınırı testi.
const assert=require('node:assert/strict');
const vm=require('node:vm');
const code=require('node:fs').readFileSync(__dirname+'/static/js/app.js','utf8');
const excerpt=code.slice(code.indexOf('    function pageAt('),code.indexOf('    function createLayers('));
let top=0, frame, selected, cancelled=0, cleaned=0, reads=0;
const pages=Array.from({length:10000},(_,i)=>({
    getBoundingClientRect(){reads++;return {top:i*1000-top,bottom:(i+1)*1000-top,height:1000};},
    style:{getPropertyValue:()=> '1'},
    querySelector(q){return q==='canvas'?this.canvas:null;},
    replaceChildren(){this.canvas=null;},
    classList:{remove(){}}
}));
const pending=[];
const pdfDocument={getPage(n){
    const {promise,resolve}=Promise.withResolvers();
    pending.push({n,finish:()=>resolve({
        getViewport:()=>({width:800,height:800}),
        cleanup(){cleaned++;},
        render(){
            const task=Promise.withResolvers();
            this.finish=task.resolve;
            return {promise:task.promise,cancel(){cancelled++;task.reject({name:'RenderingCancelledException'});}};
        }
    })});
    return promise;
}};
const ctx={
    console, pdfDocument, pagesList:{children:pages},pageWidth:800,
    renderingPages:new Map(),running:0,renderFrame:0,isClosing:false,
    readerContent:{getBoundingClientRect:()=>({top:0,bottom:800})},
    readingStyle:null,bookSearch:{unregister(){}},renderPageHighlights(){},
    document:{addEventListener(){}},
    window:{getSelection:()=>({isCollapsed:!selected,containsNode:el=>el===selected})},
    requestAnimationFrame(fn){frame=fn;return 1;},
    createLayers(el){return el.canvas={style:{},getContext(){}};}
};
vm.runInNewContext(excerpt,ctx);
const tick=()=>new Promise(resolve=>setImmediate(resolve));
async function run(){
    ctx.updatePages();
    assert.deepEqual(pending.map(p=>p.n),[1,2]);
    top=9998000;
    ctx.updatePages();
    assert.equal(pending.length,2);
    pending.splice(0).forEach(p=>p.finish());
    await tick();
    assert(!pages[0].canvas);
    frame();
    assert.deepEqual(pending.map(p=>p.n),[9999,9998]);
    assert(reads<60);
    pending.splice(0).forEach(p=>p.finish());
    await tick();
    const old=pages[9998].canvas;
    top=0;
    ctx.updatePages();
    await tick();
    assert.equal(cancelled,2);
    assert.equal(old.width,0);
    assert.equal(cleaned,2);
    frame();
    pending.splice(0).forEach(p=>p.finish());
    await tick();
    for(const job of ctx.renderingPages.values())job.page.finish();
    await tick();
    selected=pages[0];
    top=5000000;
    ctx.updatePages();
    assert(selected.canvas);
    selected=null;
    ctx.updatePages();
    assert(!pages[0].canvas);
    assert.equal(ctx.running,2);
    console.log('10.000 sayfa, konum bulma, geciken istek, iptal, seçim ve tuval temizliği geçti.');
}
run().catch(e=>{console.error(e);process.exitCode=1;});

