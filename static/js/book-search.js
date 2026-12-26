// PDF.js metin parçalarını, arama konumlarını kaybetmeden birleştir.
function searchablePage(items) {
    let value = '';
    const parts = [];
    for (let i=0; i<items.length; i++) {
        const item=items[i];
        if (typeof item.str !== 'string') continue;
        const start=value.length;
        const word=item.str.toLocaleLowerCase('tr-TR').replace(/\s/g,' ');
        value+=word;
        if (item.hasEOL && word.endsWith('-')) value=value.slice(0,-1);
        parts.push({start,end:value.length});
        if (item.hasEOL && !word.endsWith('-')) value+=' ';
    }
    return {value,parts};
}

function createBookSearch(getDocument, navigate, pages) {
    const el=id=>document.getElementById(id);
    const bar=el('pdfFind'), input=el('pdfQuery'), status=el('pdfFindStatus');
    const prev=el('pdfFindPrev'), next=el('pdfFindNext');
    const layers=new WeakMap();
    let pending=null;
    let hits=[], index=-1, run=0, progress='', navigation=0;
    function clearMark(){
        globalThis.CSS?.highlights?.delete('book-result');
        pages.querySelector('.pdf-match')?.classList.remove('pdf-match');
    }
    function paint(page,center=false){
        const hit=hits[index], layer=layers.get(page);
        if (!hit || !layer || Number(page.dataset.pageNumber)!==hit.number) return;
        const {parts}=searchablePage(layer.items);
        const first=parts.findIndex(p=>p.end>hit.start);
        const last=parts.findIndex(p=>p.end>=hit.end);
        const a=layer.spans[first], b=layer.spans[last];
        if(!a?.firstChild || !b?.firstChild)return;
        clearMark();
        if(globalThis.CSS?.highlights && globalThis.Highlight){
            const range=new Range();
            range.setStart(a.firstChild,Math.min(a.textContent.length,hit.start-parts[first].start));
            range.setEnd(b.firstChild,Math.min(b.textContent.length,hit.end-parts[last].start));
            CSS.highlights.set('book-result',new Highlight(range));
        }else a.classList.add('pdf-match');
        if(center){pending=null;a.scrollIntoView({behavior:'instant',block:'center',inline:'nearest'});}
    }
    function update(){
        prev.disabled=next.disabled=hits.length<2;
        status.textContent=[hits.length ? (index+1)+' / '+hits.length+' · Sayfa '+hits[index].number : '',progress].filter(Boolean).join(' · ');
    }
    async function move(step){
        if(!hits.length)return;
        index=index<0?0:(index+step+hits.length)%hits.length;
        const id=++navigation;
        clearMark();
        update();
        const number=hits[index].number;
        pending=number;
        await navigate(number);
        if(id===navigation)paint(pages.querySelector('[data-page-number="'+number+'"]'),true);
    }
    function reset(){
        pending=null; run++; navigation++; hits=[]; index=-1; progress='';
        clearMark();update();
    }
    async function search(){
        reset();
        const pdf=getDocument(), id=run;
        const query=input.value.trim().toLocaleLowerCase('tr-TR');
        if(!pdf||!query){status.textContent=pdf?'Aranacak sözcüğü yaz.':'Kitap yükleniyor…';return;}
        const pattern=query.split(/\s+/).map(s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join(' +');
        const regex=new RegExp(pattern,'g');
        let empty=0, failed=0;
        for(let number=1;number<=pdf.numPages;number++){
            if(id!==run)return;
            progress='Taranıyor '+number+' / '+pdf.numPages;update();
            let content;
            try{
                const page=await pdf.getPage(number);
                if(id!==run)return;
                content=await page.getTextContent();
            }catch{
                if(id!==run)return;
                failed++;continue;
            }
            if(id!==run)return;
            const {value}=searchablePage(content.items);
            if(!value.trim())empty++;
            for(const match of value.matchAll(regex)){
                hits.push({number,start:match.index,end:match.index+match[0].length});
                if(hits.length===1000)break;
            }
            if(hits.length && index<0)void move(0);
            if(hits.length===1000){progress='İlk 1000 sonuç';update();return;}
            if(number%8===0)await new Promise(resolve=>setTimeout(resolve,0));
        }
        progress=empty===pdf.numPages?'Bu PDF’de aranabilir metin yok.':[
            hits.length?'':'Sonuç bulunamadı.',
            empty?empty+' sayfada metin yok':'',
            failed?failed+' sayfa okunamadı':''
        ].filter(Boolean).join(' · ');
        update();
    }
    function open(){bar.hidden=false;input.focus();input.select();}
    function close(){reset();input.value='';bar.hidden=true;}
    el('pdfFindOpen').onclick=()=>bar.hidden?open():close();
    el('pdfFindClose').onclick=close;
    input.oninput=reset;
    bar.onsubmit=e=>{e.preventDefault();if(hits.length)move(1);else search();};
    input.onkeydown=e=>{if(e.key==='Enter'&&e.shiftKey){e.preventDefault();move(-1);}};
    next.onclick=()=>move(1);
    prev.onclick=()=>move(-1);
    return {open,close,bar,unregister(page){
        layers.delete(page);
        if(hits[index]?.number===Number(page.dataset.pageNumber))clearMark();
    },register(page,items,spans){
        layers.set(page,{items:items.map(({str,hasEOL})=>({str,hasEOL})),spans});
        paint(page,pending===Number(page.dataset.pageNumber));
    }};
}
