(() => {
    const dateFormat = new Intl.DateTimeFormat('tr-TR', {dateStyle:'medium',timeStyle:'short'});
    for (const el of document.querySelectorAll('time[data-stamp]')) {
        const date = new Date(Number(el.dataset.stamp)*1000);
        el.dateTime = date.toISOString();
        el.textContent = dateFormat.format(date);
    }
    const activity = document.getElementById('searchActivity');
    activity?.addEventListener('input', () => {
        const term = activity.value.trim().toLowerCase();
        let sessions = 0, events = 0;
        for (const row of document.querySelectorAll('[data-activity]')) {
            row.hidden = !row.dataset.activity.toLowerCase().includes(term);
            if (!row.hidden) {
                if (row.classList.contains('admin-device')) sessions++;
                else events++;
            }
        }
        document.getElementById('noSessions').hidden = sessions > 0;
        const log = document.querySelector('.audit');
        log.querySelector('summary').textContent = 'Hesap hareketleri · ' + events + ' kayıt';
        if (term) log.open = true;
    });
    const search = document.getElementById('searchUsers');
    search?.addEventListener('input', () => {
        const term = search.value.trim().toLocaleLowerCase('tr');
        let count = 0;
        for (const item of document.querySelectorAll('article')) {
            item.hidden = !item.querySelector('.user').textContent.toLocaleLowerCase('tr').includes(term);
            if (!item.hidden) count++;
        }
        document.getElementById('emptySearch').hidden = count !== 0;
    });
    const send = document.querySelector('[data-wait]');
    if (send && Number(send.dataset.wait)) {
        const until = Date.now() + Number(send.dataset.wait)*1000;
        const tick = () => {
            const seconds = Math.ceil((until - Date.now())/1000);
            send.disabled = seconds > 0;
            send.textContent = seconds > 0 ? 'Tekrar gönder (' + seconds + ' sn)' : 'Doğrulama kodu gönder';
            if (seconds > 0) setTimeout(tick, 500);
        };
        tick();
    }
    for (const form of document.forms) {
        form.addEventListener('submit', () => {
            const button = form.querySelector('button');
            button.disabled = true;
            button.textContent = 'İşlem yapılıyor…';
        });
    }
    window.addEventListener('pageshow', event => {
        if (event.persisted) location.reload();
    });
})();
