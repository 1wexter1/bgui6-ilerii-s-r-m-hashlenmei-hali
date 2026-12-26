// Okuma görünümü yalnızca yakındaki sayfalarda tutulur.
window.createReadingStyle = function(root,scroll) {
    const $=id=>document.getElementById(id);
    const key='bibliotheca.readingStyle.v1.'+document.documentElement.dataset.themeUser;
    const text=$('inkLevel');
    const palettes={...window.readingPalettes,classic:{name:'Klasik Siyah',bg:'#000000',ink:'#cccccc'}};
    const options=$('readingPalettes');
    let saved={};
    try {saved=JSON.parse(localStorage.getItem(key))||{};} catch {}
    let choice=saved.choice==='auto'||Object.hasOwn(palettes,saved.choice)?saved.choice:'yumusak';
    text.value=saved.text??80;
    const current=()=>choice==='auto'?document.documentElement.dataset.theme:choice;
    function save(){
        try {localStorage.setItem(key,JSON.stringify({choice,text:text.value}));} catch {}
    }
    for(const [id,p] of Object.entries(palettes)){
        const button=document.createElement('button');
        button.type='button';
        button.dataset.palette=id;
        button.textContent=p.name;
        button.style.setProperty('--paper',p.bg);
        button.style.setProperty('--ink',p.ink);
        options.append(button);
    }
    function choose(id){
        choice=id;
        save();
        if(root.classList.contains('pdf-dark-enabled'))refresh();
        else $('drawerThemeToggle').click();
    }
    options.addEventListener('click',event=>{
        const button=event.target.closest('button');
        if(button)choose(button.dataset.palette);
    });
    $('matchInterface').onclick=()=>choose('auto');
    new MutationObserver(()=>{if(choice==='auto')refresh();})
        .observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
    // PDF.js tarafından bağımsız çizilen görsellerin sayfadaki gerçek sınırlarını tut.
    const images=new WeakMap();
    function track(canvas){
        const ctx=canvas.getContext('2d',{alpha:false}), original=ctx.drawImage, regions={scan:false, photos:[]};
        images.set(canvas,regions);
        ctx.drawImage=function(image,...args){
            const result=original.call(this,image,...args);
            // PDF maskeleri ve küçük semboller fotoğraf değildir.
            if(image.width<8 || image.height<8) return result;
            const [x,y,w=image.width,h=image.height]=args.length===8?args.slice(4):args;
            const m=this.getTransform();
            const p=m.transformPoint({x,y}), q=m.transformPoint({x:x+w,y:y+h});
            const width=Math.abs(q.x-p.x),height=Math.abs(q.y-p.y);
            // Tam sayfa taramaları aşağıdaki bölge analizi işler.
            if(width>=canvas.width*.85 && height>=canvas.height*.85) regions.scan=true;
            else if(width>=10 && height>=10 &&
               ((!m.b&&!m.c)||(!m.a&&!m.d))){
                const l=Math.round(Math.min(p.x,q.x)),t=Math.round(Math.min(p.y,q.y));
                regions.photos.push([l,t,Math.round(Math.max(p.x,q.x))-l,Math.round(Math.max(p.y,q.y))-t]);
            }
            return result;
        };
        return ()=>{ctx.drawImage=original;};
    }
    const near=new Set(), ready=new WeakSet(), boxes=new WeakMap();
    let revision='', timer;
    const lut=new Uint8ClampedArray(768);
    function updateColors(){
        const id=current(), version=id+'-'+text.value;
        if(revision===version)return;
        revision=version;
        makeTones(lut,palettes[id],Number(text.value));
    }
    function remove(page){
        const copy=page.querySelector('.reading-copy');
        if(copy){copy.width=copy.height=0;copy.remove();}
    }
    function draw(page){
        if(!ready.has(page)||!near.has(page)||!root.classList.contains('pdf-dark-enabled')) return;
        const src=page.querySelector('canvas'), w=src.width,h=src.height;
        if(!w||!h) return;
        let copy=page.querySelector('.reading-copy');
        if(copy?.dataset.version===revision) return;
        try {
            if(!copy){
                copy=document.createElement('canvas');
                copy.className='reading-copy';
                copy.setAttribute('aria-hidden','true');
                copy.width=w;copy.height=h;
                copy.style.width=src.style.width;copy.style.height=src.style.height;
            }
            const ctx=copy.getContext('2d',{alpha:false,willReadFrequently:true});
            ctx.drawImage(src,0,0);
            const regions=images.get(src);
            if(regions?.scan && !boxes.has(src)){
                const sample=document.createElement('canvas');
                sample.width=Math.min(920,w);sample.height=Math.max(1,Math.min(1400,Math.round(sample.width*h/w)));
                const c=sample.getContext('2d'), sw=sample.width,sh=sample.height;
                c.imageSmoothingQuality='high';
                c.drawImage(src,0,0,sw,sh);
                const regionsFound=scanPhotos(c.getImageData(0,0,sw,sh).data,sw,sh);
                sample.width=sample.height=0;
                boxes.set(src,regionsFound.map(([x,y,a,b])=>
                    a===sw && b===sh ? [0,0,w,h] : photoBounds(ctx, x*w/sw, y*h/sh, (x+a)*w/sw, (y+b)*h/sh)));
            }
            const photos=regions?.scan?boxes.get(src):regions?.photos;
            const full=photos?.some(([x,y,a,b])=>x===0 && y===0 && a===w && b===h);
            if(full){copy.width=copy.height=0;copy.remove();return;}
            // Geçici piksel bloğu en fazla yaklaşık 1 MiB.
            const rows=Math.max(1,Math.min(384,Math.floor(262144/w)));
            for(let y=0;y<h;y+=rows){
                const block=ctx.getImageData(0,y,w,Math.min(rows,h-y)), d=block.data;
                darken(d,lut,regions?.scan);
                ctx.putImageData(block,0,y);
            }
            for(const rect of photos||[]) ctx.drawImage(src,...rect,...rect);
            copy.dataset.version=revision;
            if(!copy.isConnected) src.after(copy);
        } catch {remove(page);$('styleHint').textContent='Bu sayfada özgün görünüm kullanılıyor.';}
    }
    const observer=new IntersectionObserver(entries=>{
        for(const {target,isIntersecting} of entries){
            if(isIntersecting && target.isConnected && ready.has(target)){near.add(target);draw(target);}
            else {near.delete(target);remove(target);}
        }
    },{root:scroll,rootMargin:'110px 0px'});
    function refresh(){
        updateColors();
        const active=root.classList.contains('pdf-dark-enabled');
        $('paperControls').hidden=!active;
        $('inkValue').textContent='%'+text.value;
        $('matchInterface').setAttribute('aria-pressed',String(active && choice==='auto'));
        for(const button of options.children)
            button.setAttribute('aria-pressed',String(active && choice===button.dataset.palette));
        $('styleHint').textContent=active?palettes[current()].name+' · Kapak özgün kalır. Taramalarda bazı görseller farklı görünebilir.':'Özgün PDF görünümü. Bir palet seçerek renkli okumaya geçebilirsin.';
        near.forEach(active?draw:remove);
    }
    text.addEventListener('input',()=>{
        $('inkValue').textContent='%'+text.value;
        clearTimeout(timer);
        timer=setTimeout(()=>{
            save();
            refresh();
        },100);
    });
    return {track,refresh,render(page){
        if(page.dataset.pageNumber==='1'||!page.isConnected)return;
        ready.add(page);observer.observe(page);
    },release(page){
        observer.unobserve(page);
        near.delete(page);
        ready.delete(page);
        remove(page);
    },clear(){observer.disconnect();near.clear();}};
};

// Keskin renk eşikleri tarama gürültüsünü siyah-beyaz beneklere dönüştürür.
// Soluk kâğıt tonlarını karart, doygun çizimleri kademeli olarak koru.
function makeTones(lut,palette,level){
    const rgb=hex=>[1,3,5].map(i=>parseInt(hex.slice(i,i+2),16));
    const bg=rgb(palette.bg),fg=rgb(palette.ink);
    for(let v=0;v<256;v++){
        const coverage=Math.max(0,Math.min(1,(239-v)/149));
        for(let c=0;c<3;c++){
            const target=level<=80?bg[c]+(fg[c]-bg[c])*level/80:
                fg[c]+((fg[c]>bg[c]?255:0)-fg[c])*(level-80)/20;
            lut[3*v+c]=bg[c]+(target-bg[c])*coverage;
        }
    }
}

function darken(data,lut,scan=false){
    // Tarama dokusunda baskı çizgileri arasında renk farkı yüksektir.
    // Metni en açık kanaldan ayır, yalnız güçlü renkleri geri karıştır.

    for(let i=0;i<data.length;i+=4){
        const r=data[i],g=data[i+1],b=data[i+2];
        const max=Math.max(r,g,b), chroma=max-Math.min(r,g,b);
        // Düşük doygunlukta karışım katsayısı her palet için sıfırdır.
        if(chroma<=62){
            const value=scan ? Math.min(255,max+Math.max(0,(max-135)>>2))
                : (((r*77+g*150+b*29)>>8)+max)>>1;
            const k=value*3;
            data[i]=lut[k];
            data[i+1]=lut[k+1];
            data[i+2]=lut[k+2];
            continue;
        }
        // Koyu pigmentli çizimler ile açık, renkli kâğıdı ayır.
        const paper=scan?Math.max(0,Math.min(1,(max-chroma-42)/46)):0;
        const start=62+78*paper, end=114+76*paper;
        if(chroma>=end)continue;
        const light=(r*77+g*150+b*29)>>8;
        const k=3*(scan?Math.min(255,max+Math.max(0,(max-135)>>2)):(light+max)>>1);
        const mix=Math.max(0,(chroma-start)/(end-start));
        data[i]=lut[k]+(r-lut[k])*mix;
        data[i+1]=lut[k+1]+(g-lut[k+1])*mix;
        data[i+2]=lut[k+2]+(b-lut[k+2])*mix;
    }
}

// Taramalarda iki ayrı yoğunluk düzeyinde aday bul. Harflerin düz dolgusunu
// ve renkli metin panellerini fotoğraflardaki sürekli tonlardan ayır.
function scanPhotos(data,w,h){
    const gray=new Uint8Array(w*h), mask=new Uint8Array(w*h), queue=new Int32Array(w*h);
    for(let i=0;i<gray.length;i++){
        const j=4*i;
        gray[i]=Math.floor((data[j]+data[j+1]+data[j+2])/3);
    }
    // Koyu ya da tam sayfa resimli taramalarda negatif üretme.
    let paper=0;
    for(let i=0;i<gray.length;i+=7) if(gray[i]>220)paper++;
    if(paper*7<gray.length*.16) return [[0,0,w,h]];
    const result=[];
    for(const level of [155,200]){
        for(const box of components(gray,w,h,level,mask,queue)){
            const [x,y,a,b]=box, area=a*b;
            if(a<w*.085 || area>w*h*.9) continue;
            let smooth=0, dark=0, lights=0;
            const histogram=new Uint32Array(16);
            for(let row=y;row<y+b;row++){
                for(let k=row*w+x;k<row*w+x+a;k++){
                    const v=gray[k];
                    histogram[v>>4]++;
                    if(v<125)dark++;
                    if(v>222)lights++;
                    if(v>65 && v<187 && Math.abs(v-gray[k+1])<17)smooth++;
                }
            }
            if(smooth<area*.085 || dark<area*.20 || lights>area*.19 || Math.max(...histogram)>area*.66)continue;
            if(result.some(([l,t,c,d])=>x<=l && y<=t && x+a>=l+c && y+b>=t+d && area>c*d*1.4 && b>d*1.13))continue;
            if(result.some(([l,t,c,d])=>Math.min(l+c,x+a)-Math.max(l,x)>.75*a &&
                Math.min(t+d,y+b)-Math.max(t,y)>.75*b))continue;
            result.push(box);
        }
    }
    return result;
}
function components(gray,w,h,level,mask,queue){
    const boxes=[],n=w*h;
    for(let i=0;i<n;i++) mask[i]=gray[i]<level?1:0;
    for(let i=0;i<n;i++){
        if(!mask[i]) continue;
        let l=w,r=0,t=h,b=0,count=1;
        queue[0]=i; mask[i]=0;
        for(let j=0;j<count;j++){
            const k=queue[j], x=k%w,y=Math.floor(k/w);
            l=Math.min(l,x);r=Math.max(r,x);t=Math.min(t,y);b=Math.max(b,y);
            if(x>0 && mask[k-1]) {mask[k-1]=0;queue[count++]=k-1;}
            if(x+1<w && mask[k+1]) {mask[k+1]=0;queue[count++]=k+1;}
            if(mask[k-w]) {mask[k-w]=0;queue[count++]=k-w;}
            if(mask[k+w]) {mask[k+w]=0;queue[count++]=k+w;}
        }
        const width=r-l+1,height=b-t+1;
        if(width>=w*.05 && height>=w*.028 && count>width*height*.52)
            boxes.push([l,t,width,height]);
    }
    // Açık bir bölgenin ayırdığı aynı hizadaki fotoğraf parçalarını birleştir.
    boxes.sort((a,b)=>a[0]-b[0]);
    const merged=[];
    for(const box of boxes){
        const [x,y,width,height]=box;
        const previous=merged.find(([l,t,a,b])=>x>=l+a && x-l-a<=w*.018 &&
            Math.abs(y-t)<=h*.005 && Math.abs(y+height-t-b)<=h*.005);
        if(!previous){merged.push(box);continue;}
        const bottom=Math.max(previous[1]+previous[3],y+height);
        previous[1]=Math.min(previous[1],y);
        previous[2]=x+width-previous[0];
        previous[3]=bottom-previous[1];
    }
    return merged;
}
// Yalnız kenarlardaki kâğıt şeritlerini ayır. Fotoğrafın içindeki beyazlara dokunma.
function photoBounds(ctx,left,top,right,bottom){
    let x=Math.floor(left), y=Math.floor(top);
    let w=Math.ceil(right)-x, h=Math.ceil(bottom)-y;
    function margin(x,y,w,h,vertical,reverse){
        const d=ctx.getImageData(x,y,w,h).data;
        const depth=vertical?w:h, length=vertical?h:w;
        for(let i=0;i<depth;i++){
            const line=reverse?depth-1-i:i;
            let ink=0;
            for(let j=0;j<length;j++){
                const k=4*(vertical?j*w+line:line*w+j);
                if(d[k]+d[k+1]+d[k+2]<660 && ++ink>=length*.33) return i;
            }
        }
        return depth;
    }
    const dx=Math.min(12,Math.floor(w/6)), dy=Math.min(12,Math.floor(h/6));
    if(!dx||!dy) return [x,y,w,h];
    const l=margin(x,y,dx,h,true,false), r=margin(x+w-dx,y,dx,h,true,true);
    const t=margin(x,y,w,dy,false,false), b=margin(x,y+h-dy,w,dy,false,true);
    return [x+l,y+t,w-l-r,h-t-b];
}
