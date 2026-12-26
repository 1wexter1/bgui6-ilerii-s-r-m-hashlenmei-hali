function bindReaderTools(root) {
    const byId = id => document.getElementById(id);
    const tools = byId('readerChrome'), content = byId('readerContent');
    const toggle = byId('autoHideTools'), notice = byId('autoHideNotice');
    const drawer = byId('readerDrawer'), search = byId('pdfFind'), editor = byId('readingEditor');
    const key = 'bibliotheca.autoHideTools.' + document.documentElement.dataset.themeUser;
    let active = false, hovering = false, timer;
    try { toggle.checked = localStorage.getItem(key) === '1'; } catch { toggle.checked = false; }

    function selecting() {
        const selection = window.getSelection();
        return selection && !selection.isCollapsed && content.contains(selection.anchorNode);
    }
    function busy() {
        const focus = document.activeElement;
        return hovering || !search.hidden || editor.open || document.getElementById('wordTools').open || drawer.classList.contains('open') ||
            selecting() || (tools.contains(focus) && focus.matches('input,select,textarea,:focus-visible'));
    }
    function schedule() {
        clearTimeout(timer);
        if (!active || !toggle.checked || tools.inert || busy()) return;
        timer = setTimeout(() => {
            if (!active || !toggle.checked || busy()) return;
            tools.inert = true;
            tools.style.marginTop = -tools.offsetHeight + 'px';
        }, 3000);
    }
    function reveal() {
        tools.inert = false;
        tools.style.removeProperty('margin-top');
        schedule();
    }
    toggle.addEventListener('change', () => {
        try {
            localStorage.setItem(key, toggle.checked ? '1' : '0');
            notice.hidden = true;
        } catch {
            notice.textContent = 'Tercih kaydedilemedi. Yalnızca bu sekmede geçerli.';
            notice.hidden = false;
        }
        reveal();
    });
    tools.addEventListener('pointerenter', event => {
        if (event.pointerType === 'mouse') { hovering = true; schedule(); }
    });
    tools.addEventListener('pointerleave', () => { hovering = false; schedule(); });
    tools.addEventListener('focusin', schedule);
    tools.addEventListener('focusout', () => queueMicrotask(schedule));
    tools.addEventListener('click', schedule);
    root.addEventListener('pointermove', event => {
        if (active && tools.inert && event.pointerType === 'mouse' && event.clientY <= 32) reveal();
    });
    content.addEventListener('click', () => {
        if (active && toggle.checked) reveal();
    });
    document.addEventListener('keydown', event => {
        if (active && toggle.checked && (event.key === 'Tab' ||
            ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'f'))) reveal();
    }, true);
    document.addEventListener('selectionchange', () => {
        if (active && toggle.checked) selecting() ? reveal() : schedule();
    });
    const panels = new MutationObserver(() => {
        if (active && toggle.checked) reveal();
    });
    panels.observe(drawer, {attributes:true, attributeFilter:['aria-hidden']});
    panels.observe(search, {attributes:true, attributeFilter:['hidden']});
    panels.observe(document.getElementById('wordTools'), {attributes:true, attributeFilter:['open']});
    panels.observe(editor, {attributes:true, attributeFilter:['open']});
    window.addEventListener('resize', () => {
        if (active && tools.inert) tools.style.marginTop = -tools.offsetHeight + 'px';
    });
    return {
        start() { active = true; reveal(); },
        stop() { active = hovering = false; reveal(); }
    };
}
