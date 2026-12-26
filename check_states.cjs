// Gerçek kitaplık filtresini ve devam kısayolunu küçük bir DOM benzetimiyle dene.
const assert = require('node:assert/strict');
const source = require('node:fs').readFileSync('static/js/app.js','utf8').replaceAll('\r','');
const bookCards = ['reading','planned','reading'].map((state,i) => ({
    dataset:{state, saved:i===2?'0':'1', category:'Roman', author:'İpek'}
}));
const searchInput = {value:'ipek',focus(){}};
const collectionFilter = {value:""};
const stateFilter = {value:'reading'};
const active = {dataset:{category:'Roman'},setAttribute(){},click(){filterBooks()}};
const categoryButtons = [active], favoriteCount = {}, noResults = {};
const elements = {resetFilters:{},emptyFavorites:{},emptyState:{},resultCount:{}};
const document = {getElementById:id=>elements[id],querySelector:()=>active};
let favoritesOnly = true;
const filterBooks = eval('('+source.slice(source.indexOf('function filterBooks()'),
    source.indexOf('    filterBooks();\n    searchInput?.addEventListener')).trim()+')');
filterBooks();
assert.deepEqual(bookCards.map(c=>c.hidden),[false,true,true]);
active.dataset.category = 'Bilim';
filterBooks();
assert.equal(noResults.hidden,false);
active.dataset.category = 'Roman';
searchInput.value='Deniz';
filterBooks();
assert.equal(noResults.hidden,false);
eval(source.slice(source.indexOf("document.getElementById('resetFilters')"),source.indexOf('const favoriteCount =')));
elements.resetFilters.onclick();
assert.equal(stateFilter.value,'');
assert.equal(elements.resultCount.textContent,'2 kitap');
favoritesOnly=false;
stateFilter.value='planned';
filterBooks();
assert.deepEqual(bookCards.map(c=>c.hidden),[true,false,true]);
let opened;
const openReader=(...args)=>opened=args;
const shelf={addEventListener:(name,fn)=>fn({target:{closest:selector=>{
    assert.equal(selector,'.recent-entry');
    return {dataset:{pdfUrl:'/test',bookTitle:'Deneme',bookId:'1'}};
}}})};
eval(source.slice(source.indexOf("shelf?.addEventListener('click'"),source.indexOf('bindArchive(openReader')));
assert.deepEqual(opened,['/test','Deneme','1']);
console.log('Durum, favori, kategori, arama, temizleme ve devam kısayolu geçti.');
