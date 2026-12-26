const assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const els={};
const env={document:{getElementById:id=>els[id]??={}},setTimeout};
vm.runInNewContext(fs.readFileSync(require('node:path').join(__dirname,'static/js/book-search.js'),'utf8'),env);
assert.equal(env.searchablePage([{str:'İSTANBUL IŞIK ki-',hasEOL:true},{str:'tap'}]).value,'istanbul ışık kitap');
const pdf={numPages:3,getPage:async n=>({getTextContent:async()=>({items:n===2?[]:[{str:'Kitap ve kitap.'}]})})};
const visited=[];
const search=env.createBookSearch(()=>pdf,n=>visited.push(n),{querySelector:()=>null});
async function run(){
    els.pdfQuery.value='KİTAP';
    els.pdfFind.onsubmit({preventDefault(){}});
    await new Promise(resolve=>setImmediate(resolve));
    assert.match(els.pdfFindStatus.textContent,/1 \/ 4 .*1 sayfada metin yok/);
    await els.pdfFindPrev.onclick();
    await els.pdfFindNext.onclick();
    assert.deepEqual(visited,[1,3,1]);
    search.close();
    assert.equal(els.pdfQuery.value,'');
    console.log('Türkçe arama, satır bölünmesi, ilk sonuç ve döngüsel geçiş geçti.');
}
run().catch(e=>{console.error(e);process.exitCode=1});
