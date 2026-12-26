function originalRect({x,y,w,h}, angle) {
    if (angle===90) return {x:y,y:Math.max(0,1-x-w),w:h,h:w};
    if (angle===180) return {x:Math.max(0,1-x-w),y:Math.max(0,1-y-h),w,h};
    if (angle===270) return {x:Math.max(0,1-y-h),y:x,w:h,h:w};
    return {x,y,w,h};
}

function paperMargins(canvas) {
    const sample=document.createElement('canvas');
    const w=sample.width=Math.min(240,canvas.width), h=sample.height=Math.min(240,canvas.height);
    if (!w || !h) return [0,0];
    const ctx=sample.getContext('2d');
    ctx.drawImage(canvas,0,0,w,h);
    const pixels=ctx.getImageData(0,0,w,h).data;
    let dx=w,dy=h;
    for(let i=0;i<w*h;i++){
        const j=i*4;
        if(Math.min(pixels[j],pixels[j+1],pixels[j+2])>=232) continue;
        const x=i%w,y=Math.floor(i/w);
        dx=Math.min(dx,x,w-1-x);
        dy=Math.min(dy,y,h-1-y);
    }
    const pad=n=>Math.min(.12,Math.max(0,n-.02));
    return dx===w ? [0,0] : [pad(dx/w),pad(dy/h)];
}

function layoutPaper(canvas,tools,content,finished){
    const surface=canvas.parentElement,clip=surface.parentElement,el=clip.parentElement;
    const w=parseFloat(canvas.style.width),h=parseFloat(canvas.style.height);
    const [x,y]=finished && tools.trim && el.dataset.pageNumber!=='1' ? paperMargins(canvas) : [0,0];
    const sideways=tools.angle%180!==0;
    const cw=w*(1-2*x),ch=h*(1-2*y);
    const scale=w/(sideways?ch:cw), height=(sideways?cw:ch)*scale;
    const before=el.getBoundingClientRect();
    Object.assign(clip.style,{width:w+'px',height:height+'px'});
    Object.assign(surface.style,{width:w+'px',height:h+'px',
        transform:'translate(-50%,-50%) rotate('+tools.angle+'deg) scale('+scale+')'});
    el.style.setProperty('--ratio',String(height/w));
    if(before.bottom<=content.getBoundingClientRect().top)
        content.scrollBy({top:el.getBoundingClientRect().height-before.height,behavior:'instant'});
}

function bindPageTools(position,request,redraw){
    const $=id=>document.getElementById(id);
    const dialog=$('wordTools'),trim=$('trimMargins'),start=$('ocrStart'),status=$('ocrStatus');
    const output=$('ocrText'),find=$('ocrFind'),term=$('dictionaryTerm');
    let angle=0,version=0,source;
    function turn(value){
        angle=(value+360)%360;
        $('pageAngle').value=angle+'°';
        redraw();
    }
    $('turnLeft').onclick=()=>turn(angle-90);
    $('turnRight').onclick=()=>turn(angle+90);
    $('turnReset').onclick=()=>turn(0);
    trim.onchange=redraw;
    $('wordOpen').onmousedown=e=>e.preventDefault();
    $('wordOpen').onclick=()=>{
        source=position();
        const sel=window.getSelection(),word=sel.toString().trim();
        term.value=$('readerPagesList').contains(sel.anchorNode) && word.length<=80 ? word : '';
        if(start) {
            start.disabled=false;
            start.textContent=source.page+'. sayfayı metne dönüştür';
        }
        dialog.showModal();
    };
    $('dictionaryForm').onsubmit=()=>!!(term.value=term.value.trim());
    $('wordClose').onclick=()=>dialog.close();
    dialog.onclose=()=>{
        version++;
        term.value='';
        if(!start) return;
        output.value=find.value=status.textContent='';
        $('ocrResult').hidden=true;
    };
    if(start){
        start.onclick=async()=>{
            const id=++version;
            start.disabled=true;
            $('ocrResult').hidden=true;
            status.textContent='Sayfa okunuyor…';
            try {
                const data=await (await request('/api/book/'+source.book+'/ocr/'+source.page,{method:'POST'})).json();
                if(id!==version || !dialog.open) return;
                output.value=data.text;
                output.setSelectionRange(0,0);
                $('ocrResult').hidden=!data.text;
                status.textContent=data.text ? data.page+'. sayfanın metni' : 'Metin bulunamadı.';
            } catch(e){ if(id===version) status.textContent=e.message; }
            finally { if(id===version) start.disabled=false; }
        };
        find.oninput=()=>output.setSelectionRange(0,0);
        find.onkeydown=e=>{if(e.key==='Enter') $('ocrNext').click();};
        $('ocrNext').onclick=()=>{
            const q=find.value.trim().toLocaleLowerCase('tr');
            if(!q) return find.focus();
            const t=output.value.toLocaleLowerCase('tr');
            let i=t.indexOf(q,output.selectionEnd);
            if(i<0) i=t.indexOf(q);
            if(i<0){status.textContent='Eşleşme bulunamadı.';return;}
            status.textContent='Eşleşme seçildi.';
            output.focus();
            output.setSelectionRange(i,i+q.length);
        };
        $('ocrCopy').onclick=async()=>{
            output.select();
            try {await navigator.clipboard.writeText(output.value); status.textContent='Kopyalandı.';}
            catch {status.textContent='Metin seçildi. Cihazının kopyalama komutunu kullan.';}
        };
    }
    return {get angle(){return angle;},get trim(){return trim.checked;},
        reset(){angle=0;trim.checked=false;$('pageAngle').value='0°';if(dialog.open) dialog.close();}};
}
