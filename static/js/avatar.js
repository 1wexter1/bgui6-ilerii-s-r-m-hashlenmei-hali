(() => {
    const get = id => document.getElementById(id);
    const panel = get('profilePanel');
    const form = panel.querySelector('form');
    const file = get('photoFile'), canvas = get('photoCanvas'), zoom = get('photoZoom');
    const ctx = canvas.getContext('2d', {alpha:false});
    const info = get('photoInfo'), hint = info.textContent;
    const save = form.querySelector('[type=submit]');
    let action = 'keep', image, x, y, drag, version = 0;

    function reset() {
        version++;
        file.value = '';
        save.disabled = false;
        image = drag = null;
        action = 'keep';
        zoom.value = 1;
        x = y = 0;
        get('cropArea').hidden = get('undoPhoto').hidden = true;
        info.textContent = hint;
        ctx.clearRect(0,0,256,256);
    }
    function render() {
        if (!image) return;
        const scale = 256 * Number(zoom.value) / Math.min(image.naturalWidth, image.naturalHeight);
        const w = image.naturalWidth * scale, h = image.naturalHeight * scale;
        const clamp = (v, bound) => Math.max(-bound, Math.min(bound, v));
        x = clamp(x, Math.max(0,(w-256)/2));
        y = clamp(y, Math.max(0,(h-256)/2));
        ctx.fillStyle = '#292a2c';
        ctx.fillRect(0,0,256,256);
        ctx.imageSmoothingQuality = 'high';
        ctx.drawImage(image,128-w/2+x,128-h/2+y,w,h);
    }
    get('choosePhoto').onclick = () => file.click();
    get('undoPhoto').onclick = reset;
    panel.addEventListener('close',reset);
    get('removePhoto')?.addEventListener('click',() => {
        reset();
        action = 'remove';
        get('undoPhoto').hidden = false;
        info.textContent = 'Kaydettiğinde fotoğraf kaldırılacak.';
    });
    file.onchange = async () => {
        const selected = file.files[0];
        if (!selected) return;
        reset();
        if (!['image/png','image/jpeg','image/webp'].includes(selected.type) || selected.size > 10*1024*1024) {
            info.textContent = '10 MB veya daha küçük bir JPG, PNG ya da WebP seç.';
            return;
        }
        const current = version;
        const url = URL.createObjectURL(selected);
        save.disabled = true;
        info.textContent = 'Fotoğraf hazırlanıyor…';
        try {
            const img = new Image();
            img.src = url;
            await img.decode();
            if (version !== current) return;
            image = img;
            render();
            action = 'replace';
            get('cropArea').hidden = get('undoPhoto').hidden = false;
            info.textContent = 'Fotoğrafı sürükleyerek veya yön tuşlarıyla ortala.';
            canvas.focus();
        } catch {
            if (version === current) info.textContent = 'Fotoğraf açılamadı. Başka bir dosya seç.';
        } finally {
            URL.revokeObjectURL(url);
            if (version === current) save.disabled = false;
        }
    };
    zoom.oninput = render;
    canvas.onpointerdown = e => {
        canvas.setPointerCapture(e.pointerId);
        drag = {id:e.pointerId, left:e.clientX, top:e.clientY, x, y};
    };
    canvas.onlostpointercapture = () => drag = null;
    canvas.onpointermove = e => {
        if (drag?.id !== e.pointerId) return;
        const scale = 256 / canvas.getBoundingClientRect().width;
        x = drag.x + (e.clientX-drag.left)*scale;
        y = drag.y + (e.clientY-drag.top)*scale;
        render();
    };
    canvas.onkeydown = e => {
        const step = {ArrowUp:[0,-4],ArrowDown:[0,4],ArrowLeft:[-4,0],ArrowRight:[4,0]}[e.key];
        if (!step) return;
        e.preventDefault();
        x += step[0]; y += step[1]; render();
    };
    form.addEventListener('formdata', e => {
        e.formData.set('photo_action', action);
        if (action !== 'replace') return;
        const data = ctx.getImageData(0,0,256,256).data;
        const rgb = new Uint8Array(256*256*3);
        for (let i=0,j=0; i<data.length; i+=4) {
            rgb[j++] = data[i]; rgb[j++] = data[i+1]; rgb[j++] = data[i+2];
        }
        e.formData.set('pixels',new Blob([rgb]),'photo.rgb');
    });
    reset();
})();
