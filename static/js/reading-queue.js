// Her hesabın bekleyen kayıtları ayrı tutulur. Anahtar yalnız açık sayfada bulunur.
function createReadingQueue({secret, request, changed, notify}) {
    const prefix = 'bibliotheca.pending.' + secret.slice(0,24) + '.';
    const records = new Map();
    const encoder = new TextEncoder();
    const bytes = hex => Uint8Array.from(hex.match(/../g), pair => parseInt(pair,16));
    const hex = data => Array.from(new Uint8Array(data), n=>n.toString(16).padStart(2,'0')).join('');
    let key, running, timer, retry = 2000, damaged = false;
    const id = () => hex(crypto.getRandomValues(new Uint8Array(16)));
    const getKey = () => key ||= crypto.subtle.importKey('raw',bytes(secret.slice(24)), 'AES-GCM',false,['encrypt','decrypt']);

    async function persist(item) {
        try {
            const iv = crypto.getRandomValues(new Uint8Array(12));
            const {id,book,kind,body} = item;
            const plain = encoder.encode(JSON.stringify({id,book,kind,body}));
            const data = await crypto.subtle.encrypt({name:'AES-GCM',iv},await getKey(),plain);
            if (records.get(item.id) !== item) return;
            localStorage.setItem(prefix+item.id,hex(iv)+hex(data));
            item.stored = true;
            if (item.previous) localStorage.removeItem(prefix+item.previous);
        } catch {
            item.stored = false;
        }
    }

    async function restore() {
        try {
            const keys = Object.keys(localStorage).filter(k=>k.startsWith(prefix));
            for (const name of keys) {
                const value = localStorage.getItem(name);
                if (!value) continue;
                try {
                    const plain = await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes(value.slice(0,24))},await getKey(),bytes(value.slice(24)));
                    const item = JSON.parse(new TextDecoder().decode(plain));
                    if (prefix+item.id !== name) throw Error();
                    records.set(item.id,{...item,stored:true});
                } catch { damaged = true; }
            }
        } catch { /* Depolama kapalıysa ağ üzerinden devam et. */ }
    }
    const ready = restore();
    function remove(item) {
        records.delete(item.id);
        try {localStorage.removeItem(prefix+item.id);} catch {}
    }
    function pending(book,kind) {
        return [...records.values()].filter(x=>x.book===String(book) && x.kind===kind);
    }
    function status() {
        const items=[...records.values()];
        const conflict=items.find(x=>x.conflict);
        let message='';
        if (items.some(x=>x.stored===false)) message='Kayıt yalnızca bu sekmede. Kapatmadan yeniden dene.';
        else if (items.some(x=>x.auth)) message='Kayıt bekliyor. Aynı hesapla tekrar giriş yap.';
        else if (conflict) message='Okuma konumu başka cihazda değişti. Karşılaştır';
        else if (items.some(x=>x.error)) message=items.find(x=>x.error).error+' · Tekrar dene';
        else if (items.length) message=items.length+' kayıt bekliyor · Şimdi eşitle';
        else if (damaged) message='Bekleyen bir kayıt okunamadı.';
        notify(message);
    }

    async function add(book,kind,body) {
        await ready;
        const item={id:id(),book:String(book),kind,body};
        if (kind==='progress') {
            const old=pending(book,kind).at(-1);
            if (old?.conflict) {
                old.body.page = body.page;
                await persist(old);
                status();
                return old;
            }
            if (old && !old.sending) {
                item.previous=old.stored ? old.id : old.previous;
                records.delete(old.id);
            }
        }
        records.set(item.id,item);
        await persist(item);
        if (kind==='annotations') changed(item);
        if (item.stored===false) status();
        return item;
    }

    async function send(item) {
        const url='/api/book/'+item.book;
        item.sending=true;
        try {
            const response=await request(item.kind==='stats' ? '/api/reading-stats' : url+'/'+item.kind,{
                method:'POST',headers:{'Content-Type':'application/json'},
                body:JSON.stringify({...item.body,request_id:item.id}),
                keepalive:item.kind==='progress'||item.kind==='stats',signal:AbortSignal.timeout(10000)
            });
            const result=await response.json();
            if (!result.success) throw Error();
            await accept(item,result);
        } catch (err) {
            if (err.status===409 && item.kind==='progress') {
                const remote=await (await request(url+'/state',{signal:AbortSignal.timeout(10000)})).json();
                if (remote.progress===item.body.page) await accept(item,remote);
                else item.conflict=remote;
            } else if ([401,403].includes(err.status)) item.auth=true;
            else if (err.status>=400 && err.status<500 && err.status!==408 && err.status!==429) item.error=err.message;
            else throw err;
        } finally { item.sending=false; }
    }

    async function accept(item,result) {
        if (item.kind==='progress') {
            const next=pending(item.book,item.kind).find(x=>x!==item && x.body.version===item.body.version);
            if (next) {
                next.body.version=result.version;
                await persist(next);
            }
        }
        remove(item);
        changed(item,result);
    }

    async function drain() {
        await ready;
        for (const item of records.values()) {
            if (item.conflict || item.auth || item.error || item.stored===undefined) continue;
            if (item.kind==='progress' && pending(item.book,item.kind).some(x=>x.conflict)) continue;
            try {
                if (item.stored && !localStorage.getItem(prefix+item.id)) {
                    records.delete(item.id);
                    changed(item,{external:true});
                    continue;
                }
                await send(item);
                retry=2000;
            } catch { break; }
        }
    }
    function flush() {
        if (running) return running;
        clearTimeout(timer);
        running=drain().finally(()=>{
            running=null;
            status();
            if ([...records.values()].some(x=>!x.auth&&!x.error&&!x.conflict)) {
                timer=setTimeout(flush,retry);
                retry=Math.min(retry*2,60000);
            }
        });
        return running;
    }
    async function retryNow() {
        for (const item of records.values()) {
            if (item.conflict) {
                const {progress,version}=item.conflict;
                if (confirm('Kitap '+item.book+' · Bu cihazda sayfa '+item.body.page+', sunucuda sayfa '+progress+'. Bu cihazdaki konum kullanılsın mı?')) {
                    item.body.version=version;
                    delete item.conflict;
                    await persist(item);
                } else if (confirm('Sunucudaki '+progress+'. sayfa korunsun ve bu cihazdaki bekleyen konum kaldırılsın mı?')) {
                    remove(item);
                    changed(item,{version,discarded:true,page:progress});
                }
            }
            delete item.auth;
            delete item.error;
        }
        return flush();
    }
    return {ready,add,pending,flush,retryNow,hasStats:()=>[...records.values()].some(x=>x.kind==='stats')};
}

