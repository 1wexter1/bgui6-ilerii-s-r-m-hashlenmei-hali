(() => {
    const byId = id => document.getElementById(id);
    const root = byId('readerRoot'), content = byId('readerContent');
    const guide = byId('readingGuide'), band = byId('guideBand'), grip = byId('guideGrip');
    const toggle = byId('guideToggle'), size = byId('guideSize');
    const key = 'bibliotheca.guide.v1.' + document.documentElement.dataset.themeUser;
    let position = 42, pointer = null, offset = 0;
    try {
        const saved = JSON.parse(localStorage.getItem(key));
        toggle.checked = saved?.enabled === true;
        if (Number.isInteger(saved?.position)) position = Math.max(0, Math.min(100, saved.position));
        if (Number.isInteger(saved?.size)) size.value = saved.size;
    } catch { toggle.checked = false; }

    function save() {
        try {
            localStorage.setItem(key, JSON.stringify({enabled:toggle.checked, size:+size.value, position}));
        } catch {
            byId('guideWarning').hidden = false;
        }
    }
    function layout() {
        if (guide.hidden || !content.clientHeight) return;
        const height = Math.min(content.clientHeight, Number(size.value));
        const travel = content.clientHeight - height;
        guide.style.top = content.offsetTop + 'px';
        guide.style.height = content.clientHeight + 'px';
        guide.style.width = content.clientWidth + 'px';
        band.style.height = height + 'px';
        band.style.top = Math.round(travel * position / 100) + 'px';
        grip.setAttribute('aria-valuenow', position);
        grip.setAttribute('aria-valuetext', '%' + position);
    }
    function refresh() {
        byId('guideOptions').hidden = !toggle.checked;
        byId('guideHeight').textContent = size.value + ' px';
        guide.hidden = !toggle.checked || !byId('readerLoading').hidden || !byId('readerError').hidden;
        layout();
    }
    const resize = new ResizeObserver(layout);
    resize.observe(content);
    resize.observe(root);
    const visibility = new MutationObserver(refresh);
    for (const id of ['readerLoading','readerError'])
        visibility.observe(byId(id), {attributes:true, attributeFilter:['hidden']});
    toggle.onchange = () => { refresh(); save(); };
    size.oninput = () => { refresh(); save(); };
    byId('guideReset').onclick = () => {
        position = 42;
        size.value = 52;
        refresh();
        save();
    };
    grip.onpointerdown = event => {
        if (!event.isPrimary || event.button !== 0) return;
        pointer = event.pointerId;
        offset = event.clientY - band.getBoundingClientRect().top;
        grip.setPointerCapture(pointer);
    };
    grip.onpointermove = event => {
        if (pointer !== event.pointerId) return;
        const travel = guide.clientHeight - band.offsetHeight;
        if (travel <= 0) return;
        const y = event.clientY - guide.getBoundingClientRect().top - offset;
        position = Math.max(0, Math.min(100, Math.round(100*y/travel)));
        layout();
    };
    grip.onlostpointercapture = () => { pointer = null; save(); };
    grip.onkeydown = event => {
        const step = event.shiftKey ? 10 : 2;
        const targets = {ArrowUp:position-step, ArrowDown:position+step, Home:0, End:100};
        if (!Object.hasOwn(targets,event.key)) return;
        event.preventDefault();
        event.stopPropagation();
        position = Math.max(0,Math.min(100,targets[event.key]));
        layout();
        save();
    };
    refresh();
})();
