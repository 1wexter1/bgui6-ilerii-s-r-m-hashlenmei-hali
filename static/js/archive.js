// Küçük bir örnekte baskın renk ailesini bul. Kâğıt ve siyah yazı tonu bastırmasın.
function archiveTint(img) {
    const sample = document.createElement('canvas');
    sample.width = 24;
    sample.height = 32;
    const ctx = sample.getContext('2d');
    if (!ctx) return null;
    ctx.drawImage(img, 0, 0, sample.width, sample.height);
    const pixels = ctx.getImageData(0, 0, sample.width, sample.height).data;
    const bins = new Map();
    for (let i = 0; i < pixels.length; i += 4) {
        const r = pixels[i], g = pixels[i+1], b = pixels[i+2];
        const high = Math.max(r,g,b), low = Math.min(r,g,b);
        if (pixels[i+3] < 160 || high < 35 || low > 228 || high-low < 18) continue;
        const key = (r >> 6)*16 + (g >> 6)*4 + (b >> 6);
        const bin = bins.get(key) || {weight:0, count:0, rgb:[0,0,0]};
        bin.weight += 48 + high-low;
        bin.count++;
        bin.rgb[0] += r;
        bin.rgb[1] += g;
        bin.rgb[2] += b;
        bins.set(key, bin);
    }
    const dominant = [...bins.values()].sort((a,b) => b.weight-a.weight)[0];
    if (!dominant || dominant.count < 12) return null;
    const peak = Math.max(...dominant.rgb);
    return 'rgb(' + dominant.rgb.map(v => Math.round(225*v/peak)).join(' ') + ')';
}

function bindArchive(openReader, refreshShelf) {
    const byId = name => document.getElementById('archive' + name);
    const dialog = byId(''), like = byId('Like'), save = byId('Save'), read = byId('Read');
    const state = byId('State');
    const summary = byId('Summary');
    const dateFormat = new Intl.DateTimeFormat('tr-TR', {day:'numeric', month:'long', year:'numeric'});
    function readingDate(stamp) {
        if (!stamp) return '—';
        const date = new Date(stamp.slice(0,19).replace(' ', 'T') + 'Z');
        return Number.isNaN(date.getTime()) ? '—' : dateFormat.format(date);
    }
    function showSummary({summary: stats, page, total}) {
        if (!summary) return;
        summary.hidden = !stats;
        if (!stats) return;
        const bar = byId('Progress');
        bar.hidden = !(page && total);
        let position = page ? 'Sayfa ' + page : 'Henüz konum yok';
        if (!bar.hidden) {
            bar.max = total;
            bar.value = page;
            position += ' / ' + total + ' · %' + Math.round(100 * page / total);
        }
        byId('Position').textContent = position;
        byId('First').textContent = page && !stats.first_read_at ? 'Bilinmiyor' : readingDate(stats.first_read_at);
        byId('Last').textContent = readingDate(stats.last_read_at);
        for (const name of ['Bookmarks','Notes','Highlights'])
            byId(name).textContent = stats[name.toLowerCase()].toLocaleString('tr-TR');
    }
    const guest = document.documentElement.dataset.themeUser === 'guest';
    let selected, selectedCard, version = 0;
    async function update(action = 'view', button) {
        const ticket = ++version, card = selectedCard;
        if (state) state.disabled = true;
        like.disabled = save.disabled = true;
        byId('Status').textContent = '';
        const value = action === 'state' ? encodeURIComponent(state.value) :
            button?.getAttribute('aria-pressed') === 'true' ? 0 : 1;
        try {
            const response = await fetch('/api/book/' + selected.bookId + '/details?action=' + action + '&value=' + value, {
                method:'POST', headers:{'X-Reading-Token':document.body.dataset.readingToken}
            });
            const data = await response.json();
            if (response.ok && (version === ticket || action === 'saved' || action === 'state')) {
                const flag = data.marks.includes('saved') ? '1' : '0';
                const nextState = data.reading_state || '';
                if (card.dataset.saved !== flag || card.dataset.state !== nextState) {
                    card.dataset.state = nextState;
                    card.dataset.saved = flag;
                    refreshShelf();
                }
            }
            if (version !== ticket) return;
            if (!response.ok) throw new Error(data.error);
            for (const key of ['Likes','Readers','Views'])
                byId(key).textContent = (data[key.toLowerCase()] || 0).toLocaleString('tr-TR');
            const meta = data.total ? [data.total + ' sayfa', 'PDF'] : ['PDF'];
            if (data.file_bytes > 0) {
                const unit = Math.min(3, Math.floor(Math.log2(data.file_bytes) / 10));
                const size = (data.file_bytes / 1024**unit).toLocaleString('tr-TR', {maximumFractionDigits:1});
                meta.push(size + ' ' + ['bayt','KB','MB','GB'][unit]);
            }
            byId('Meta').textContent = meta.join('  ·  ');
            const info = byId('Publication');
            let populated = false;
            for (const entry of info.querySelectorAll('dd')) {
                const value = data.publication?.[entry.dataset.field] || '';
                entry.textContent = value;
                entry.parentElement.hidden = !value;
                if (value) populated = true;
            }
            info.hidden = !populated;
            showSummary(data);
            byId('Description').textContent = data.description || 'Henüz bir açıklama eklenmedi.';
            read.textContent = data.page ? 'Devam et · ' + data.page + '. sayfa' : 'Okumaya başla';
            const liked = data.marks.includes('liked'), saved = data.marks.includes('saved');
            like.setAttribute('aria-pressed', liked);
            like.textContent = liked ? '♥ Beğendin' : '♡ Beğen';
            save.setAttribute('aria-pressed', saved);
            save.title = saved ? 'Favorilerden çıkar' : 'Favorilere ekle';
            save.setAttribute('aria-label',save.title);
            if (state) {
                state.value = card.dataset.state;
                state.disabled = false;
                if (action === 'state') byId('Status').textContent = state.value
                    ? 'Okuma durumu kaydedildi.' : 'Okuma durumu temizlendi.';
            }
            if (action === 'saved') byId('Status').textContent = saved ? 'Favorilere eklendi.' : 'Favorilerden çıkarıldı.';
            if (guest) byId('Status').textContent = 'Beğenmek ve favorilere eklemek için giriş yap.';
            like.disabled = save.disabled = guest;
        } catch (error) {
            if (version === ticket) {
                byId('Status').textContent = 'Bilgiler güncellenemedi. Kitaplığı yenileyip tekrar dene.';
                if (state) {
                    state.value = card.dataset.state;
                    state.disabled = !button;
                }
                if (button) like.disabled = save.disabled = false;
            }
        }
    }
    byId('Back').onclick = () => dialog.close();
    read.onclick = () => {
        dialog.close();
        openReader(selected.pdfUrl, selected.bookTitle, selected.bookId);
    };
    if (state) state.onchange = () => update('state', state);
    like.onclick = () => update('liked',like);
    save.onclick = () => update('saved',save);
    document.getElementById('bookGrid').addEventListener('click', event => {
        const button=event.target.closest('.book-card .open-reader');
        if (!button) return;
        const card = button.closest('.book-card'), img = byId('Cover');
        selectedCard = card;
        if (state) state.value = card.dataset.state;
        selected = button.dataset;
        dialog.dataset.book = selected.bookId;
        byId('Title').textContent = byId('Fallback').textContent = selected.bookTitle;
        byId('Author').textContent = card.dataset.author;
        byId('Genre').textContent = card.dataset.category;
        const frame = img.parentElement;
        frame.style.removeProperty('--cover-light');
        img.onload = () => {
            try {
                const tint = archiveTint(img);
                if (tint) frame.style.setProperty('--cover-light', tint);
            } catch {
                // Örnekleme engellenirse tema rengini kullan.
                frame.style.removeProperty('--cover-light');
            }
        };
        img.hidden = false;
        byId('Fallback').hidden = true;
        img.onerror = () => { img.hidden = true; byId('Fallback').hidden = false; };
        const thumb=card.querySelector('img');
        const source=new URL(thumb.getAttribute('src') || thumb.dataset.cover,location.href);
        if (source.origin===location.origin) source.searchParams.delete('size');
        img.src=source.href;
        for (const key of ['Likes','Readers','Views','Meta','Description']) byId(key).textContent = '…';
        byId('Publication').hidden = true;
        if (summary) {
            summary.hidden = true;
            summary.open = false;
        }
        read.textContent = 'Okumaya başla';
        like.textContent = '♡ Beğen';
        save.title = 'Favorilere ekle';
        save.setAttribute('aria-label', save.title);
        for (const el of [like,save]) el.setAttribute('aria-pressed',false);
        if (byId('Edit')) byId('Edit').onclick = () => { dialog.close(); card.querySelector('.edit-book').click(); };
        dialog.showModal();
        dialog.scrollTop = 0;
        update();
    });
}
