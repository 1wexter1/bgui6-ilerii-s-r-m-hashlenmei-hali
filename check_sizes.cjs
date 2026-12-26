const assert = require('node:assert/strict');
const code = require('node:fs').readFileSync('static/js/app.js','utf8');
const range = code.slice(code.indexOf('    const pdfSize ='), code.indexOf('    zoomInButton?.addEventListener'));
const setup = code.slice(code.indexOf('        zoom = preferredZoom'),code.indexOf('        displayZoom();')+22);
const store = new Map();
function openBook(themeUser) {
    const elements = {pdfSize:{}, pdfSizeReset:{}, pdfSizeValue:{}};
    const document = {documentElement:{dataset:{themeUser}}, getElementById:id=>elements[id]};
    const localStorage = {getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)};
    const pdfDocument = {}, isClosing = false, zoomValueDisplay = {};
    let zoom=1, resizeTimer, redraws=0;
    const setTimeout=fn=>fn(), clearTimeout=()=>{}, redrawAtPosition=()=>redraws++;
    eval(range+setup);
    return {elements,zoom:()=>zoom,redraws:()=>redraws,zoomValueDisplay};
}
const book=openBook('1');
assert.equal(book.zoom(),1);
book.elements.pdfSize.value='135';
book.elements.pdfSize.oninput();
assert.equal(book.zoom(),1.35);
assert.equal(book.redraws(),1);
assert.equal(book.zoomValueDisplay.textContent,'135%');
assert.equal(openBook('1').zoom(),1.35);
assert.equal(openBook('2').zoom(),1);
assert.equal(openBook('guest').zoom(),1);
book.elements.pdfSizeReset.onclick();
assert.equal(openBook('1').zoom(),1);
console.log('PDF boyutu, kayıt, hesap ayrımı ve sıfırlama geçti.');
