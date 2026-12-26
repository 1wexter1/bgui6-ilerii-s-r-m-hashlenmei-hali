// Çalıştırma: node check_reader.cjs
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const api={window:{}};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'static/js/reading-style.js'),'utf8'),api);
const {scanPhotos,darken}=api;
for(const scale of [1,2,3]){
    const w=300*scale,h=400*scale;
    const pixels=new Uint8ClampedArray(w*h*4).fill(255);
    function rect(x,y,a,b,pixel){
        for(let j=y*scale;j<(y+b)*scale;j++)
            for(let i=x*scale;i<(x+a)*scale;i++)
                pixels.set(pixel(i,j),4*(j*w+i));
    }
    const ink=()=>[38,35,34];
    // Kalın harfler, iç boşluklar ve renkli metin kutusu.
    for(let i=12;i<240;i+=60){
        rect(i,15,51,74,ink);
        rect(i+14,29,25,46,()=>[250,249,245]);
    }
    rect(15,170,270,182,()=>[230,181,201]);
    for(let y=180;y<340;y+=9)rect(150,y,121,3,ink);
    assert.equal(scanPhotos(pixels,w,h).length,0);
    rect(25,190,103,127,(x,y)=>{
        const v=45+Math.floor((x/scale+y/scale)%100);
        return [v,v,v];
    });
    const regions=scanPhotos(pixels,w,h);
    assert.equal(regions.length,1);
    assert.equal(regions[0].join(','),[25,190,103,127].map(n=>n*scale).join(','));
}
const ramp=new Uint8ClampedArray(256*4);
for(let i=0;i<256;i++)ramp.set([220,i,201,255],i*4);
const ink=new Uint8ClampedArray(768);
api.makeTones(ink,{bg:'#000000',ink:'#cccccc'},80);
darken(ramp,ink);
for(let i=100;i<240;i++)assert(Math.abs(ramp[4*i]-ramp[4*i-4])<8);
console.log('Başlık, renkli panel, ton geçişi ve görsel ayrımı geçti.');

// Açık renkli tarama çizgileri, koyu yazı ve doygun turuncu ayraç.
const stripe=new Uint8ClampedArray([243,183,121,255,231,191,165,255,42,37,30,255,245,89,20,255]);
darken(stripe,ink,true);
assert(stripe[0]<10 && stripe[4]<10 && stripe[8]>180);
assert.deepEqual([...stripe.slice(12)],[245,89,20,255]);
console.log('Tarama çizgisi ve doygun ayraç testi geçti.');

const themes={window:{},document:{documentElement:{dataset:{},style:{setProperty(){}}},querySelector:()=>({}),getElementById:()=>null,querySelectorAll:()=>[],addEventListener(){}}};
vm.runInNewContext(fs.readFileSync(path.join(__dirname,'static/js/themes.js'),'utf8'),themes);
const palettes=Object.values(themes.window.readingPalettes);
assert.equal(palettes.length,15);
for(const p of palettes){
    api.makeTones(ink,p,80);
    const pixels=new Uint8ClampedArray([255,255,255,255,0,0,0,255]);
    darken(pixels,ink,true);
    assert.equal(Buffer.from(pixels.slice(0,3)).toString('hex'),p.bg.slice(1).toLowerCase());
    assert.equal(Buffer.from(pixels.slice(4,7)).toString('hex'),p.ink.slice(1).toLowerCase());
}
console.log('15 paletin zemin ve metin renkleri doğrulandı.');

const prefs=new Map();
api.localStorage={getItem:k=>prefs.get(k),setItem:(k,v)=>prefs.set(k,v)};
api.window.readingPalettes=themes.window.readingPalettes;
api.IntersectionObserver=class {};
let changed;
api.MutationObserver=class {constructor(fn){changed=fn}observe(){}};
function openReader(){
    const els={};
    const element=()=>({dataset:{},children:[],style:{setProperty(){}},append(b){this.children.push(b)},addEventListener(k,v){this[k]=v},setAttribute(k,v){this[k]=v},closest(){return this}});
    api.document={documentElement:{dataset:{themeUser:'test',theme:'ada'}},createElement:element,getElementById:id=>els[id]??=element()};
    const reader=api.window.createReadingStyle({classList:{contains:()=>true}},null);
    reader.refresh();
    assert.equal(els.readingPalettes.children.length,16);
    return els;
}
let ui=openReader();
assert.match(ui.styleHint.textContent,/Yumuşak Grafit/);
ui.readingPalettes.click({target:ui.readingPalettes.children.find(b=>b.dataset.palette==='tas')});
ui=openReader();
assert.match(ui.styleHint.textContent,/Sıcak Taş/);
ui.matchInterface.onclick();
assert.match(ui.styleHint.textContent,/Adaçayı/);
api.document.documentElement.dataset.theme='lavanta';
changed();
assert.match(ui.styleHint.textContent,/Lavanta/);
console.log('Seçim, yeniden açılış ve eşleştirme geçti.');
