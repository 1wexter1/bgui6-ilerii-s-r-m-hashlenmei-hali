(() => {
    const form = document.getElementById('recoveryForm');
    const feedback = document.getElementById('feedback');
    const next = document.getElementById('nextLink');
    const button = form.querySelector('button');
    const requesting = form.dataset.step === 'unuttum';
    // Adres parçası HTTP isteğine veya sunucu erişim günlüğüne girmez.
    let token = location.hash.slice(1);
    if (location.hash) history.replaceState(null, '', location.pathname);
    if (!requesting && !/^[A-Za-z0-9_-]{43}$/.test(token)) {
        feedback.textContent = 'Bağlantı eksik. E-postadaki bağlantıyı yeniden aç veya yeni bir tane iste.';
        next.hidden = false;
        return;
    }
    form.hidden = false;
    const label = button.textContent;
    form.addEventListener('submit', async event => {
        event.preventDefault();
        if (button.disabled) return;
        const values = Object.fromEntries(new FormData(form));
        if (!requesting && values.password !== values.repeat) {
            feedback.textContent = 'Şifreler eşleşmiyor.';
            return;
        }
        if (!requesting) values.token = token;
        button.disabled = true;
        button.textContent = 'İşlem yapılıyor…';
        feedback.textContent = '';
        try {
            const response = await fetch(location.pathname, {
                method:'POST', headers:{'Content-Type':'application/json','X-Recovery-CSRF':form.dataset.csrf},
                body:JSON.stringify(values)
            });
            const result = await response.json();
            if (!response.ok || !result.success) {
                feedback.textContent = result.error || 'İşlem tamamlanamadı.';
                next.hidden = requesting;
                return;
            }
            token = '';
            form.reset();
            form.hidden = true;
            document.getElementById('heading').textContent = requesting ? 'E-postanı kontrol et' : 'Şifren güncellendi';
            feedback.textContent = requesting
                ? 'Adres doğrulanmış bir hesaba bağlıysa sıfırlama bağlantısı gönderilecek. Gereksiz posta klasörüne de bak. Yeniden istemek için 60 saniye bekle.'
                : 'Tüm oturumlar kapatıldı. Yeni şifrenle giriş yapabilirsin.';
            next.hidden = false;
            if (!requesting) {
                next.href = '/#giris';
                next.textContent = 'Giriş yap →';
            }
        } catch {
            feedback.textContent = 'Sunucuya ulaşılamadı. Lütfen tekrar dene.';
        } finally {
            button.disabled = false;
            button.textContent = label;
        }
    });
})();
