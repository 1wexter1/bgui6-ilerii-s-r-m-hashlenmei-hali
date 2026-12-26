function bindStatistics(token, getPage, save, hasStats) {
    const epoch = Number(document.body.dataset.serverEpoch);
    const origin = performance.now();
    const $ = id => document.getElementById(id);
    const dialog = $('readingStats'), message = $('statsMessage');
    let timer, lastAction, lastSample, elapsed = 0, previous = null, dwell = 0;
    const pending = new Set();
    async function request(data) {
        const response = await fetch('/api/reading-stats', {
            method:data ? 'POST' : 'GET', cache:'no-store', keepalive:data?.action==='tick',
            headers:{'X-Reading-Token':token,'Content-Type':'application/json'},
            body:data ? JSON.stringify(data) : undefined
        });
        const result = await response.json();
        if (!response.ok) throw Error(result.error || 'İşlem başarısız.');
        return result;
    }
    function flush(page=0) {
        if (!elapsed || !previous) return;
        const ended = epoch + Math.floor((performance.now()-origin)/1000);
        const task = save({action:'tick',book:previous.book,seconds:elapsed,page,ended})
            .finally(() => pending.delete(task));
        pending.add(task);
        elapsed = 0;
    }
    function pause() {
        flush();
        previous = null;
        dwell = 0;
        lastSample = performance.now();
    }
    function interact() { lastAction = performance.now(); }
    function sample() {
        const now = performance.now(), gap = now - lastSample;
        lastSample = now;
        const page = getPage();
        if (!page || document.hidden || !document.hasFocus() || gap > 1800 || now-lastAction >= 300000) {
            pause();
            return;
        }
        if (previous?.page !== page.page || previous.book !== page.book) dwell = 0;
        previous = page;
        dwell++;
        elapsed++;
        if (dwell === 10 || elapsed >= 10) flush(dwell === 10 ? page.page : 0);
    }
    const events = ['pointerdown','keydown','wheel','touchmove'];
    function start() {
        interact();
        lastSample = lastAction;
        events.forEach(type => window.addEventListener(type,interact,{passive:true}));
        window.addEventListener('blur',pause);
        window.addEventListener('focus',interact);
        window.addEventListener('pagehide',pause);
        document.addEventListener('visibilitychange',pause);
        timer = setInterval(sample,1000);
    }
    function stop() {
        clearInterval(timer);
        pause();
        events.forEach(type => window.removeEventListener(type,interact));
        window.removeEventListener('blur',pause);
        window.removeEventListener('focus',interact);
        window.removeEventListener('pagehide',pause);
        document.removeEventListener('visibilitychange',pause);
    }
    function duration(seconds) {
        if (seconds < 60) return seconds + ' sn';
        if (seconds < 3600) return Math.floor(seconds/60) + ' dk';
        return Math.floor(seconds/3600) + ' sa ' + Math.floor(seconds%3600/60) + ' dk';
    }
    function node(tag,text) {
        const el=document.createElement(tag);
        el.textContent=text;
        return el;
    }
    function render(data) {
        for (const key of ['today','week','month']) {
            $(key+'Time').textContent=duration(data[key].seconds);
            $(key+'Pages').textContent=data[key].pages+' sayfa';
        }
        const chart=$('statsChart'), peak=Math.max(1,...data.chart.map(day=>day.seconds));
        chart.replaceChildren();
        for (const day of data.chart) {
            const date=new Date(day.day+'T12:00:00');
            const col=node('div',''), bar=node('i','');
            bar.style.height=Math.max(2,Math.round(80*day.seconds/peak))+'px';
            if (!day.seconds) bar.style.background='var(--border)';
            col.title=date.toLocaleDateString('tr-TR')+' · '+duration(day.seconds)+' · '+day.pages+' sayfa';
            col.append(node('span',day.seconds ? duration(day.seconds) : '–'),bar,
                node('span',date.toLocaleDateString('tr-TR',{weekday:'short'})));
            chart.append(col);
        }
        const meters=$('statsMeters');
        meters.replaceChildren();
        function meter(title,value,goal) {
            if (!goal) return;
            const label=node('div',title), progress=document.createElement('progress');
            label.className='meterLabel';
            label.append(node('b',value>=goal?'Hedefe ulaştın':'%'+Math.floor(value*100/goal)));
            progress.max=goal;
            progress.value=Math.min(goal,value);
            progress.setAttribute('aria-label',title);
            meters.append(label,progress);
        }
        const {minutes,pages}=data.goals;
        $('goalMinutes').value=minutes;
        $('goalPages').value=pages;
        meter(duration(data.today.seconds)+' / '+minutes+' dk',data.today.seconds,minutes*60);
        meter(data.today.pages+' / '+pages+' sayfa',data.today.pages,pages);
        if (!minutes && !pages) meters.textContent='Süre, sayfa sayısı veya ikisi için hedef belirle.';
        $('statsBody').hidden=false;
    }
    let ticket=0;
    $('statsOpen').onclick=async event=>{
        event.preventDefault();
        const id=++ticket;
        $('statsBody').hidden=true;
        message.textContent='Yükleniyor…';
        dialog.showModal();
        try {
            await Promise.all([...pending]);
            const data=await request();
            if (id!==ticket) return;
            render(data);
            message.textContent=hasStats()?'Bekleyen kayıtlar eşitlendiğinde toplamlar güncellenecek.':'';
        } catch { message.textContent='İstatistikler alınamadı. Kitaplığı yenileyip tekrar dene.'; }
    };
    $('statsClose').onclick=()=>dialog.close();
    $('statsForm').onsubmit=async event=>{
        event.preventDefault();
        const button=event.currentTarget.querySelector('button');
        button.disabled=true;
        const id=++ticket;
        try {
            const data=await request({action:'goals',minutes:Number($('goalMinutes').value),pages:Number($('goalPages').value)});
            if (id!==ticket) return;
            render(data);
            message.textContent='Günlük hedeflerin kaydedildi.';
        } catch { message.textContent='Hedefler kaydedilemedi. Tekrar dene.'; }
        finally { button.disabled=false; }
    };
    return {start,stop};
}
