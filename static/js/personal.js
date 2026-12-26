(() => {
    const root = document.documentElement;
    const input = document.getElementById('uiSize');
    const key = 'bibliotheca.uiSize.' + root.dataset.themeUser;
    function apply(save) {
        const size = Number(input.value);
        root.style.setProperty('--ui-scale', size / 100);
        root.toggleAttribute('data-resized', size !== 100);
        document.getElementById('uiValue').textContent = '%' + size;
        if (save) {
            try { localStorage.setItem(key, input.value); }
            catch { document.getElementById('themeStatus').textContent = 'Yazı boyutu yalnızca bu sekmede geçerli.'; }
        }
    }
    try { input.value = localStorage.getItem(key) || '100'; } catch {}
    apply(false);
    input.oninput = () => apply(true);
    document.getElementById('uiReset').onclick = () => { input.value = 100; apply(true); };
})();

function bindCollections(filterBooks) {
    const $ = id => document.getElementById(id);
    const dialog = $('collectionDialog'), select = $('collectionFilter'), list = $('collectionList');
    const name = $('collectionName'), status = $('collectionStatus');
    let items = JSON.parse($('collectionData').textContent), book = null, editing = null, busy = false;
    function button(text, fn) {
        const b = document.createElement('button');
        b.className = 'shelfAction';
        b.textContent = text;
        b.onclick = fn;
        return b;
    }
    function render() {
        const selected = select.value;
        select.replaceChildren(new Option('Tüm kitaplar',''));
        const membership = new Map();
        list.replaceChildren();
        for (const item of items) {
            select.add(new Option(item.name + ' (' + item.books.length + ')', item.id));
            for (const id of item.books) {
                if (!membership.has(id)) membership.set(id, []);
                membership.get(id).push(item.id);
            }
            const row = document.createElement('div'), label = document.createElement('span');
            label.textContent = item.name + ' · ' + item.books.length;
            row.append(label);
            if (book) {
                const has = item.books.includes(book);
                const toggle = button(has ? 'Çıkar' : 'Ekle', () => send(has ? 'remove' : 'add', item.id));
                toggle.setAttribute('aria-label', item.name + ' · ' + toggle.textContent);
                toggle.setAttribute('aria-pressed',has);
                row.append(toggle);
            } else {
                row.append(button('Adı değiştir', () => {
                    editing = item.id;
                    name.value = item.name;
                    $('collectionSave').textContent = 'Kaydet';
                    $('collectionCancel').hidden = false;
                    name.select();
                }), button('Sil', () => {
                    if (confirm('“' + item.name + '” koleksiyonu silinsin mi? Kitaplar kitaplıkta kalacak.'))
                        send('delete',item.id);
                }));
            }
            list.append(row);
        }
        if (!items.length) list.textContent = 'Henüz koleksiyonun yok. Yukarıdan bir ad vererek oluşturabilirsin.';
        if (items.some(item=>String(item.id)===selected)) select.value = selected;
        document.querySelectorAll('.book-card').forEach(card => {
            card.dataset.collections = (membership.get(Number(card.dataset.id)) || []).join(',');
        });
    }
    function reset() {
        editing = null;
        name.value = '';
        $('collectionSave').textContent = 'Oluştur';
        $('collectionCancel').hidden = true;
    }
    async function send(action, id) {
        if (busy) return;
        busy = true;
        status.textContent = 'Kaydediliyor…';
        try {
            const response = await fetch('/api/collections', {
                method:'POST', headers:{'Content-Type':'application/json','X-Reading-Token':document.body.dataset.readingToken},
                body:JSON.stringify({action,id,book,name:name.value})
            });
            const result = await response.json();
            if (!response.ok) { status.textContent = result.error; return; }
            items = result.collections;
            reset();
            render();
            filterBooks();
            status.textContent = ({create:book?'Oluşturuldu. Kitabı eklemek için Ekle’ye dokun.':'Koleksiyon oluşturuldu.',
                rename:'Adı değiştirildi.',delete:'Koleksiyon silindi.',add:'Kitap eklendi.',remove:'Kitap koleksiyondan çıkarıldı.'})[action];
        } catch { status.textContent = 'İşlem doğrulanamadı. Kitaplığı yenile.'; }
        finally { busy = false; }
    }
    function open(id) {
        book = id;
        reset();
        status.textContent = '';
        $('collectionHint').textContent = book ? $('archiveTitle').textContent : 'Kitapları C4 ayrıntı ekranından ekleyebilirsin.';
        render();
        dialog.showModal();
    }
    $('collectionCancel').onclick = reset;
    $('collectionClose').onclick = () => dialog.close();
    $('manageCollections').onclick = () => open(null);
    $('archiveCollections').onclick = () => open(Number($('archive').dataset.book));
    $('collectionForm').onsubmit = e => { e.preventDefault(); send(editing?'rename':'create',editing); };
    select.onchange = filterBooks;
    render();
}
