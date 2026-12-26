(() => {
    'use strict';
    // Yeni palet için benzersiz bir anahtar ve görünen ad ekle.
    // Renk sırası: zemin, panel, metin, ikincil metin, vurgu, buton yazısı.
    const palettes = {
        yumusak: ['Yumuşak Grafit','#292C31','#353940','#E4E6EA','#b9bec7','#d6deec','#20242a','12px'],
        lacivert: ['Gece Mavisi Açık','#202D40','#2a3950','#DEE9F7','#b2c4dc','#afceff','#12243b','14px'],
        tas: ['Sıcak Taş','#39332F','#463e37','#F3E6D2','#cebdac','#eec597','#302218','10px'],
        ada: ['Adaçayı','#283830','#33463c','#E0EADB','#b6cbbb','#b7ddba','#183423','14px'],
        lavanta: ['Lavanta','#332E42','#423b54','#EEE5FA','#c9bcda','#d5b9fc','#2b1d40','14px'],
        kul: ['Kül Grisi','#3B4047','#484f58','#F1F2F4','#d1d6de','#e3ebfa','#2b3038','10px'],
        saray: ['Saray', '#111511','#192019','#efeada','#a9afa2','#e1c08a','#281e10','9px'],
        gece: ['Gece Mavisi', '#11151f','#1b2232','#f0f4ff','#a8b5cb','#a5c9ff','#0c2142','26px'],
        bordo: ['Bordo Mürekkep', '#201719','#302125','#fbecdf','#c5aaa4','#f2bca8','#431d1d','3px'],
        grafit: ['Grafit', '#101011','#1b1b1d','#f5f5f5','#aaaab1','#f2f2f3','#131315','10px'],
        krom: ['Siyah Krom', '#08090b','#16181d','#eceef3','#adb3be','#d1d6de','#101216','24px'],
        sepya: ['Sepya','#e8dcc2','#f6edd9','#352b20','#66543e','#734518','#fff5e0','10px'],
        amoled: ['AMOLED','#000000','#101012','#dedee2','#a3a3ae','#d3dae8','#101114','12px'],
        ametist: ['Ametist','#100e19','#201a31','#ebe5f6','#b6a8ce','#c6a9fa','#211332','14px'],
        beton: ['Açık Beton', '#d5d5d3','#ebebe8','#191919','#505050','#1c1c1b','#fafafa','4px']
    };
    window.readingPalettes = Object.fromEntries(Object.entries(palettes).map(
        ([id,[name,bg,,ink]])=>[id,{name,bg,ink}]
    ));
    const root = document.documentElement;
    const key = 'bibliotheca.theme.v1.' + root.dataset.themeUser;
    const props = ['bg','surface','text','muted','accent','on-accent','radius'];
    const valid = id => Object.prototype.hasOwnProperty.call(palettes, id);
    function apply(id) {
        const [name, ...values] = palettes[id];
        props.forEach((prop, i) => root.style.setProperty('--' + prop, values[i]));
        root.dataset.theme = id;
        document.querySelector('meta[name="theme-color"]').content = values[0];
        const trigger = document.getElementById('themeOpen');
        if (trigger) {
            trigger.title = 'Arayüz teması · ' + name;
            trigger.setAttribute('aria-label', trigger.title);
        }
        document.querySelectorAll('#themeOptions button').forEach(button => {
            button.setAttribute('aria-pressed', String(button.dataset.id === id));
        });
    }
    let saved;
    try { saved = localStorage.getItem(key); } catch {}
    apply(valid(saved) ? saved : 'saray');

    document.addEventListener('DOMContentLoaded', () => {
        const panel = document.getElementById('themePanel');
        if (!panel) return;
        const options = document.getElementById('themeOptions');
        const status = document.getElementById('themeStatus');
        for (const [id, [name,bg,surface,text,muted,accent,ink,radius]] of Object.entries(palettes)) {
            const button = document.createElement('button');
            button.type = 'button';
            button.dataset.id = id;
            button.innerHTML = '<span class="themeMini" aria-hidden="true"><i></i><b>Aa</b><em></em></span><span class="themeName"></span>';
            button.lastElementChild.textContent = name;
            const sample = button.firstElementChild;
            sample.style.cssText = '--base:'+bg+';--panel:'+surface+';--label:'+text+';--tint:'+accent+';--curve:'+radius;
            button.onclick = () => {
                apply(id);
                try {
                    localStorage.setItem(key, id);
                    status.textContent = name + ' bu tarayıcıya kaydedildi.';
                } catch {
                    status.textContent = 'Tarayıcı kayda izin vermedi. Tema yalnızca bu sayfada geçerli.';
                }
            };
            options.append(button);
        }
        apply(root.dataset.theme);
        document.getElementById('themeOpen').onclick = () => {
            panel.showModal();
            options.querySelector('[aria-pressed="true"]').focus();
        };
        document.getElementById('themeClose').onclick = () => panel.close();
        window.addEventListener('storage', event => {
            if (event.key === key) {
                apply(valid(event.newValue) ? event.newValue : 'saray');
                status.textContent = 'Tema diğer sekmeden güncellendi.';
            }
        });
    });
})();

