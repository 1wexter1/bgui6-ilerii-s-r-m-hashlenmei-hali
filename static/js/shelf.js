// Sunucu kartları en yeni kitaptan başlayarak gönderir. İlk sırayı eşitliklerde koru.
function bindShelfCards(grid, cards, shelf, signedIn) {
    // Gizli ve uzaktaki kitapların kapaklarını görünene kadar isteme.
    function showCover(img) {
        if (!img.hasAttribute('src')) img.src=img.dataset.cover;
    }
    const observer = typeof IntersectionObserver==='function' ? new IntersectionObserver(entries=>{
        for (const {target,isIntersecting} of entries) {
            if (!isIntersecting) continue;
            observer.unobserve(target);
            showCover(target);
        }
    },{rootMargin:'300px 0px'}) : null;
    for (const img of grid.querySelectorAll('img[data-cover]')) {
        if (observer) observer.observe(img);
        else showCover(img);
    }
    const sort = document.getElementById('bookSort');
    const key = 'bibliotheca.sort.' + document.documentElement.dataset.themeUser;
    const collator = new Intl.Collator('tr', {numeric:true, sensitivity:'base'});
    const items = cards.map((card, index) => ({
        card, index, id:card.dataset.id, pages:Number(card.dataset.pages),
        title:card.dataset.title.trim(), author:card.dataset.author.trim(),
        meter:card.querySelector('.cardPosition'), last:0
    }));
    try {
        const saved = localStorage.getItem(key);
        if ([...sort.options].some(option => option.value === saved)) sort.value = saved;
    } catch {}
    function arrange() {
        const mode = sort.value;
        const ordered = [...items].sort((a,b) => {
            if (mode === 'old') return b.index - a.index;
            if (mode === 'pages') return b.pages - a.pages || a.index - b.index;
            if (mode === 'recent') return b.last - a.last || a.index - b.index;
            if (mode === 'title' || mode === 'author')
                return collator.compare(a[mode], b[mode]) || collator.compare(a.title, b.title) || a.index - b.index;
            return a.index - b.index;
        });
        // Aynı düğümler kullanıldığı için C4, yönetici işlemleri ve filtreler korunur.
        let cursor = grid.firstElementChild;
        for (const {card} of ordered) {
            if (card !== cursor) grid.insertBefore(card, cursor);
            cursor = card.nextElementSibling;
        }
    }
    sort.addEventListener('change', () => {
        try { localStorage.setItem(key, sort.value); } catch {}
        arrange();
    });
    function updateCards() {
        const history = new Map();
        if (signedIn) {
            const rows = shelf.querySelectorAll('.history-grid .recent-entry');
            rows.forEach((row,i) => history.set(row.dataset.bookId,
                {page:Number(row.dataset.page), last:rows.length-i}));
        }
        for (const item of items) {
            const {id, meter, pages, card} = item;
            let {page=0,last=0} = history.get(id) || {};
            if (!signedIn) {
                try {
                    page = Number(localStorage.getItem('bibliotheca_guest_v2_progress_' + id));
                    last = Number(localStorage.getItem('bibliotheca_guest_v2_lastRead_' + id));
                } catch {}
            }
            const valid = Number.isInteger(page) && page > 0 && (!pages || page <= pages);
            item.last = valid && Number.isFinite(last) ? last : 0;
            meter.hidden = !valid || !pages;
            const cover = card.querySelector('.book-cover-link');
            const desc = 'Sayfa ' + page + ' / ' + pages;
            if (meter.hidden) {
                cover.removeAttribute('aria-description');
                continue;
            }
            const percent = 100 * page / pages;
            meter.querySelector('.positionTrack span').style.width = percent + '%';
            meter.querySelector('.positionText').textContent = '%' + Math.round(percent);
            meter.title = desc;
            cover.setAttribute('aria-description', desc);
        }
        arrange();
    }
    return updateCards;
}
