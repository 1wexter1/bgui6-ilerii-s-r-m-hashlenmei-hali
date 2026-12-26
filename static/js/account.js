
(() => {
    'use strict';

    const $ = id => document.getElementById(id);
    const modal = $('accountModal');

    function fieldAction(input, text, label, action) {
        const wrap = document.createElement('div');
        wrap.className = 'account-field';
        const button = document.createElement('button');
        button.type = 'button';
        button.textContent = text;
        button.setAttribute('aria-label', label);
        button.setAttribute('aria-controls', input.id);
        button.addEventListener('click', () => action(button));
        input.replaceWith(wrap);
        wrap.append(input, button);
        return button;
    }

    for (const id of ['accountIdentity', 'accountEmail']) {
        const input = $(id);
        function insertAt() {
            input.focus();
            const {selectionStart:start, selectionEnd:end} = input;
            if (input.value.length - (end-start) >= input.maxLength) return;
            input.setRangeText('@', start, end, 'end');
            input.dispatchEvent(new Event('input', {bubbles:true}));
        }
        fieldAction(input, '@', 'Et işareti ekle', insertAt);
        input.addEventListener('keydown', e => {
            if (e.isComposing || e.defaultPrevented || e.metaKey || e.shiftKey) return;
            // Doğal @ girişine dokunma. Bazı klavyeler AltGr yerine Ctrl+Alt bildirir.
            if (e.code === 'KeyQ' && e.key.toLowerCase() === 'q' &&
                (e.getModifierState('AltGraph') || (e.ctrlKey && e.altKey))) {
                e.preventDefault();
                insertAt();
            }
        });
    }
    const emailField = $('accountEmail');
    emailField.addEventListener('input', () => emailField.setCustomValidity(''));

    const conceal = [];
    for (const input of modal.querySelectorAll('input[type=password]')) {
        const setVisible = visible => {
            input.type = visible ? 'text' : 'password';
            button.textContent = visible ? 'Gizle' : 'Göster';
            button.setAttribute('aria-label', visible ? 'Şifreyi gizle' : 'Şifreyi göster');
        };
        const button = fieldAction(input, 'Göster', 'Şifreyi göster', () => setVisible(input.type==='password'));
        conceal.push(() => setVisible(false));
    }

    const forms = [
        'accountLoginForm',
        'accountEmailForm',
        'accountCodeForm',
        'accountRegisterForm'
    ];

    const headings = [
        'Hesabına giriş yap',
        'Hesap oluştur',
        'E-posta doğrulama',
        'Hesabını tamamla'
    ];

    let email = '';
    let busy = false;

    let resendAt = 0;
    let timer;
    function updateResend() {
        clearTimeout(timer);
        const left = Math.max(0, Math.ceil((resendAt - Date.now()) / 1000));
        const button = $('accountResend');
        button.disabled = busy || left > 0;
        button.textContent = left ? 'Tekrar gönder (' + left + ' sn)' : 'Kodu tekrar gönder';
        if (left && modal.open) timer = setTimeout(updateResend, 1000);
    }

    $('changeEmail').onclick = () => show(1);
    modal.addEventListener('cancel', event => {
        if (busy) event.preventDefault();
    });
    modal.addEventListener('close', () => {
        clearTimeout(timer);
        conceal.forEach(hide => hide());
        emailField.setCustomValidity('');
        modal.querySelectorAll('form').forEach(form => form.reset());
    });

    function show(step) {
        conceal.forEach(hide => hide());
        $('accountStage').textContent = step ? 'Üyelik  ·  ' + step + ' / 3' : 'Bibliotheca';

        forms.forEach((id, i) => {
            $(id).hidden = i !== step;
        });

        $('accountHeading').textContent = headings[step];
        if (modal.open) {
            modal.scrollTop = 0;
            $(forms[step]).querySelector('input').focus({preventScroll:true});
        }
        $('accountMessage').textContent = '';
    }

    async function post(path, data) {
        let response, result;
        try {
            response = await fetch(path, {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Reading-Token': document.body.dataset.readingToken
                },
                body: JSON.stringify(data)
            });
        } catch {
            throw new Error(location.hostname === '127.0.0.1' || location.hostname === 'localhost'
                ? 'Yerel sunucuya ulaşılamadı. Bgui6 sunucusunu başlatıp sayfayı yenile.'
                : 'Bağlantı kesildi. İnterneti ve güncel yayın adresini kontrol et.');
        }
        try {
            result = await response.json();
        } catch {
            if (response.status === 401)
                throw new Error('Yayın girişi gerekiyor. Sayfayı yenileyip tarayıcı girişini tamamla.');
            if ([502,503,504,530].includes(response.status))
                throw new Error('Yayın sunucusuna ulaşılamıyor. Güncel bağlantıyı kontrol et. (HTTP ' + response.status + ')');
            throw new Error('Sunucudan beklenmeyen yanıt geldi. (HTTP ' + response.status + ')');
        }

        if (!response.ok || !result.success) {
            throw new Error(
                result.error || 'İşlem tamamlanamadı.'
            );
        }

        return result;
    }

    async function run(action) {
        if (busy) return;

        busy = true;

        const buttons = [
            ...modal.querySelectorAll('button')
        ];

        buttons.forEach(b => b.disabled = true);

        $('accountMessage').textContent =
            'İşlem yapılıyor…';

        try {
            await action();
        } catch (e) {
            $('accountMessage').textContent =
                e instanceof TypeError || e instanceof SyntaxError ? 'Form işlenemedi. Sayfayı yenileyip tekrar dene.' : e.message;
        } finally {
            busy = false;
            buttons.forEach(b => b.disabled = false);
            updateResend();
        }
    }

    function bind(id, action) {
        $(id).addEventListener('submit', e => {
            e.preventDefault();
            run(action);
        });
    }

    // Hesap penceresini aç

    $('accountOpen')?.addEventListener('click', () => {
        show(0);
        modal.showModal();
        $('accountIdentity').focus();
    });

    if (location.hash === '#giris' && $('accountOpen')) {
        history.replaceState(null, '', location.pathname);
        $('accountOpen').click();
    }

    // Hesap penceresini kapat

    $('accountClose').addEventListener('click', () => {
        modal.close();
    });

    // Kayıt ekranına geç

    $('accountShowRegister').addEventListener(
        'click',
        () => show(1)
    );

    // Giriş ekranına dön

    modal.querySelectorAll('[data-account-login]')
        .forEach(b => {
            b.addEventListener('click', () => show(0));
        });

    // Hesaba giriş

    bind('accountLoginForm', async () => {
        await post('/api/login', {
            name: $('accountIdentity').value.trim(),
            password: $('accountLoginPassword').value
        });

        location.reload();
    });

    // E-posta doğrulama kodu gönder

    async function sendCode(address) {
        await post('/api/register/send-code', {
            email: address
        });

        email = address;
        resendAt = Date.now() + 60000;

        show(2);

        $('accountCode').value = '';

        $('accountCodeHint').textContent =
            email + ' adresine gönderilen kodu 5 dakika içinde gir.';

        $('accountMessage').textContent = 'Kod gönderildi.';;
    }

    bind('accountEmailForm', () => {
        const probe = document.createElement('input');
        probe.type = 'email';
        probe.value = emailField.value.trim();
        if (!probe.value || !probe.validity.valid) {
            emailField.setCustomValidity('Geçerli bir e-posta adresi gir.');
            emailField.reportValidity();
            return;
        }
        return sendCode(
            $('accountEmail').value.trim()
        );
    });

    // Doğrulama kodunu tekrar gönder

    $('accountResend').addEventListener('click', () => {
        run(() => sendCode(email));
    });

    // E-posta doğrulama kodunu kontrol et

    bind('accountCodeForm', async () => {
        await post('/api/register/verify-code', {
            email: email,
            code: $('accountCode').value.trim()
        });

        show(3);
    });

    // Kullanıcı hesabını oluştur

    bind('accountRegisterForm', async () => {
        const password = $('accountPassword').value;

        if (
            password !== $('accountPasswordAgain').value
        ) {
            throw new Error('Şifreler eşleşmiyor.');
        }

        await post('/api/register', {
            email: email,
            name: $('accountUsername').value.trim(),
            password: password
        });

        location.reload();
    });

    // Hesaptan çıkış

    $('accountLogout')?.addEventListener(
        'click',
        async () => {
            try {
                await post('/api/profile/logout', {});
                location.reload();
            } catch (e) {
                alert(e.message);
            }
        }
    );

})();
