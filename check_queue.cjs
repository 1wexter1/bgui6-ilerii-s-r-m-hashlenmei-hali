const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const localStorage=Object.create({
    getItem(k){return this[k]??null;}, setItem(k,v){this[k]=v;}, removeItem(k){delete this[k];}
});
const env={localStorage, crypto:require('node:crypto').webcrypto, TextEncoder,TextDecoder,AbortSignal,
    clearTimeout, setTimeout:()=>1, confirm:()=>false};
vm.runInNewContext(fs.readFileSync(__dirname+'/static/js/reading-queue.js','utf8'),env);
let mode='offline',notice='',calls=[],changes=[];
function queue(owner='a'){
    return env.createReadingQueue({secret:owner.repeat(88),notify:m=>notice=m,
        changed:(item,result)=>changes.push([item.id,result]),
        request:async(url,options)=>{
            if(url.endsWith('/state'))return {json:async()=>({progress:27,version:'remote'})};
            const data=JSON.parse(options.body);
            if(data.action==='tick') assert.equal(url,'/api/reading-stats');
            calls.push(data);
            if(mode==='offline')throw new TypeError('offline');
            if(mode==='conflict'&&url.endsWith('/progress'))throw {status:409};
            if(mode==='auth')throw {status:403};
            return {json:async()=>({success:true,id:9,version:'v2',page:data.page})};
        }});
}
async function run(){
    const a=queue();
    const tick={action:'tick',book:1,page:9,seconds:10,ended:1700000010};
    await a.add(1,'stats',tick);
    await a.flush();
    assert(a.hasStats());
    assert(!JSON.stringify(localStorage).includes('1700000010'));
    const fresh=queue();
    await fresh.ready;
    assert(fresh.hasStats());
    mode='online';
    await fresh.flush();
    assert(!fresh.hasStats());
    assert.equal(calls.at(-1).ended,tick.ended);
    mode='offline';
    const note=await a.add(1,'annotations',{note_text:'Özel not',kind:'note'});
    await a.add(1,'annotations',{kind:'highlight'});
    for(let page=1;page<=10;page++)await a.add(1,'progress',{page,version:'v1'});
    await a.flush();
    assert.equal(Object.keys(localStorage).length,3);
    assert(!JSON.stringify(localStorage).includes('Özel not'));
    assert.match(notice,/3 kayıt/);
    const other=queue('b');
    await other.ready;
    assert.equal(other.pending(1,'annotations').length,0);
    const reopened=queue();
    await reopened.ready;
    assert.equal(reopened.pending(1,'annotations')[0].body.note_text,'Özel not');
    mode='online';
    await Promise.all([reopened.flush(),reopened.flush()]);
    assert.equal(calls.filter(c=>c.request_id===note.id).length,2);
    assert.equal(calls.at(-1).page,10);
    assert.equal(Object.keys(localStorage).length,0);
    mode='auth';
    await reopened.add(2,'annotations',{kind:'note'});
    await reopened.flush();
    assert.match(notice,/giriş/);
    assert.equal(Object.keys(localStorage).length,1);
    mode='online';
    await reopened.retryNow();
    mode='conflict';
    await reopened.add(2,'progress',{page:3,version:'v1'});
    await reopened.flush();
    assert.match(notice,/Karşılaştır/);
    await reopened.retryNow();
    assert.equal(reopened.pending(2,'progress').length,1);
    env.confirm=()=>true;
    mode='online';
    await reopened.retryNow();
    assert.equal(calls.at(-1).version,'remote');
    assert.equal(Object.keys(localStorage).length,0);
    mode='offline';
    localStorage.setItem=()=>{throw Error('quota')};
    await reopened.add(3,'annotations',{kind:'highlight'});
    await reopened.flush();
    assert.match(notice,/yalnızca bu sekmede/);
    mode='online';
    await reopened.flush();
    assert.equal(reopened.pending(3,'annotations').length,0);
    delete localStorage.setItem;
    const sent=[];
    let release;
    const delay=new Promise(resolve=>release=resolve);
    const fast=env.createReadingQueue({secret:'c'.repeat(88),notify(){},changed(){},
        request:async(url,options)=>{
            sent.push(JSON.parse(options.body));
            await delay;
            return {json:async()=>({success:true,version:'yeni'})};
        }});
    await fast.add(6,'progress',{page:1,version:null});
    const saving=fast.flush();
    await new Promise(resolve=>setImmediate(resolve));
    await fast.add(6,'progress',{page:7,version:null});
    release();
    await saving;
    assert.equal(sent.length,2);
    assert.equal(sent[1].version,'yeni');
    assert.equal(sent[1].page,7);
    assert.equal(Object.keys(localStorage).length,0);
    console.log('Kesinti, şifreli saklama, hesap ayrımı, yenileme, tekrar deneme ve çakışma geçti.');
}
run().catch(e=>{console.error(e);process.exitCode=1;});

