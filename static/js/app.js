
document.addEventListener("DOMContentLoaded", () => {
    const profilePanel = document.getElementById("profilePanel");
    document.getElementById("openProfile")?.addEventListener("click", () => profilePanel.showModal());
    document.getElementById("closeProfile")?.addEventListener("click", () => profilePanel.close());
    profilePanel?.addEventListener("close", () => profilePanel.querySelector("form").reset());
    // GENEL SAYFA ELEMENTLERİ
    const searchInput = document.getElementById("bookSearch");
    const categoryButtons = [...document.querySelectorAll(".category-button")];
    const bookCards = [...document.querySelectorAll(".book-card")];
    const modal = document.getElementById("bookModal");
    const openModalButton = document.getElementById("openModal");
    const emptyAddButton = document.getElementById("emptyAddButton");
    const closeModalButton = document.getElementById("closeModal");
    const cancelButton = document.getElementById("cancelUpload");
    const menuButton = document.getElementById("menuButton");
    const sidebar = document.getElementById("sidebar");
    const pdfInput = document.getElementById("pdfFile");
    const fileNameDisplay = document.getElementById("fileName");
    const uploadForm = document.getElementById("uploadForm");
    const noResults = document.getElementById("noResults");
    const editBookModal = document.getElementById("editBookModal");
    const editBookForm = document.getElementById("editBookForm");
    const closeEditModal = document.getElementById("closeEditModal");
    const cancelEditBook = document.getElementById("cancelEditBook");

    // OKUYUCU ELEMENTLERİ
    const readerOverlay = document.getElementById("readerOverlay");
    const readerRoot = document.getElementById("readerRoot");
    const autoTools = bindReaderTools(readerRoot);
    const readerClose = document.getElementById("readerClose");
    const readerTitle = document.getElementById("readerBookTitle");
    const readerLoading = document.getElementById("readerLoading");
    const readerError = document.getElementById("readerError");
    const readerContent = document.getElementById("readerContent");
    const pagesList = document.getElementById("readerPagesList");
    const pageNumberInput = document.getElementById("pageNumber");
    const pageCountDisplay = document.getElementById("pageCount");
    const prevPageButton = document.getElementById("prevPage");
    const nextPageButton = document.getElementById("nextPage");
    const zoomOutButton = document.getElementById("zoomOut");
    const zoomInButton = document.getElementById("zoomIn");
    const zoomValueDisplay = document.getElementById("zoomValue");
    const fullscreenButton = document.getElementById("fullscreenButton");
    const readerStatus = document.getElementById("readerStatus");
    const readerProgress = document.getElementById("readerProgress");
    const readerSubtitle = document.getElementById("readerSubtitle");

    // OKUMA PANELİ
    const readerMenuButton = document.getElementById("readerMenuButton");
    const readerDrawer = document.getElementById("readerDrawer");
    const readerDrawerBackdrop = document.getElementById("readerDrawerBackdrop");
    const closeReaderDrawerButton = document.getElementById("closeReaderDrawer");
    const drawerTabs = [...document.querySelectorAll(".reader-drawer-tab")];
    const outlinePanel = document.getElementById("readerPanelOutline");
    const bookmarksPanel = document.getElementById("readerPanelBookmarks");
    const settingsPanel = document.getElementById("readerPanelSettings");
    const readerOutline = document.getElementById("readerOutline");
    const readerBookmarks = document.getElementById("readerBookmarks");
    const addBookmarkButton = document.getElementById("addBookmark");
    const addBookmarkFromPanel = document.getElementById("addBookmarkFromPanel");
    const themeToggle = document.getElementById("themeToggle");
    const drawerThemeToggle = document.getElementById("drawerThemeToggle");
    const annotationsPanel = document.getElementById("readerPanelAnnotations");
    const readerAnnotations = document.getElementById("readerAnnotations");
    const highlightSelectionButton = document.getElementById("highlightSelection");
    const noteSelectionButton = document.getElementById("noteSelection");

    // PDF DURUMU
    let pdfDocument = null;
    let activeBookId = null;
    let activeBookTitle = "";
    let currentPage = 1;
    let zoom = 1;
    let pageWidth = 0, running = 0, renderFrame = 0;
    let savePositionTimer = null;
    let scrollUpdateTimer = null;
    let isClosing = false;
    const renderingPages = new Map();
    let annotations = [];
    let selectionPage = null;

    // Eski, sahibi bilinmeyen kayıtlar okunmaz veya yeni hesaplara taşınmaz.
    const signedIn = document.documentElement.dataset.themeUser !== 'guest';
    const token = document.body.dataset.readingToken;
    const storageKey = type => 'bibliotheca_guest_v2_' + type + '_' + activeBookId;
    const shelf = document.getElementById('recentShelf');
    const activity = signedIn ? bindStatistics(token, () => {
        if (!reading?.ready || isClosing || !renderingPages.get(currentPage)?.done ||
            readerDrawer.classList.contains('open') || !bookSearch.bar.hidden || editor.open || document.getElementById('wordTools').open) return null;
        return {book:Number(activeBookId),page:currentPage};
    }, data => sync.add(data.book,'stats',data).then(()=>sync.flush()),
       () => sync.hasStats()) : null;
    let reading = null;
    let shelfVersion = 0;

    async function readerRequest(url, options = {}) {
        const response = await fetch(url, {
            cache: 'no-store', ...options,
            headers: {...options.headers, 'X-Reading-Token': token}
        });
        if (!response.ok) {
            const data = await response.json().catch(() => ({}));
            const err = new Error(data.error || 'Kayıt alınamadı.');
            err.status = response.status;
            throw err;
        }
        return response;
    }

    function showDates() {
        shelf?.querySelectorAll('time').forEach(el => {
            const date = new Date(el.dateTime);
            if (!Number.isNaN(date.getTime())) el.textContent = date.toLocaleString('tr-TR', {
                day:'numeric', month:'long', year:'numeric', hour:'2-digit', minute:'2-digit'
            });
        });
    }
    showDates();

    async function refreshShelf() {
        if (!shelf) return;
        const requestId = ++shelfVersion;
        try {
            const response = await readerRequest('/api/okuma-gecmisi');
            const html = await response.text();
            if (requestId !== shelfVersion) return;
            const expanded = document.getElementById('historyList')?.open;
            shelf.innerHTML = html;
            const details = document.getElementById('historyList');
            if (expanded && details) details.open = true;
            showDates();
            updateCards();
        } catch (error) {
            if (requestId === shelfVersion) shelf.textContent = 'Geçmiş alınamadı. Kitaplığı yenile.';
        }
    }

    const notices = ['librarySync','readerSync'].map(id=>document.getElementById(id));
    const sync = createReadingQueue({
        secret:document.body.dataset.queueSecret, request:readerRequest,
        notify(message) {
            for (const button of notices) {
                button.hidden = !message;
                button.textContent = message;
            }
        },
        changed(item, result) {
            if (item.kind === 'stats') return;
            if (item.kind === 'progress') {
                if (String(reading?.id) === item.book && result.version) {
                    reading.version = result.version;
                    if (result.discarded) goToPage(result.page);
                    if (!isClosing) readerSubtitle.textContent = 'Hesabına kaydedildi · Sayfa ' + (result.page || item.body.page);
                } else if (!reading) refreshShelf();
                return;
            }
            if (String(reading?.id) !== item.book || isClosing) return;
            if (result?.external || result?.repeated) { loadAnnotations(); return; }
            reading.notesRevision = (reading.notesRevision || 0) + 1;
            annotations = annotations.filter(a=>a.pending !== item.id && (!result || a.id !== result.id));
            annotations.push({...item.body, ...(result ? {id:result.id} : {pending:item.id})});
            annotations.sort((a,b)=>a.page_number-b.page_number);
            renderAnnotationsList();
            renderPageHighlights(item.body.page_number,pagesList.children[item.body.page_number-1]);
        }
    });
    notices.forEach(button=>button.onclick=()=>sync.retryNow());
    sync.ready.then(()=>sync.flush());

    function queuePosition() {
        const state = reading;
        if (!state?.ready || isClosing || !pdfDocument) return;
        if (!signedIn) {
            try {
                localStorage.setItem(storageKey('progress'), String(currentPage));
                localStorage.setItem(storageKey('lastRead'), String(Date.now()));
            } catch {}
            return;
        }
        if (currentPage === state.pending) return;
        state.pending = currentPage;
        state.staging = sync.add(state.id,'progress',{page:currentPage,version:state.version});
        clearTimeout(state.timer);
        state.timer = setTimeout(() => flushPosition(state), 450);
    }

    async function flushPosition(state) {
        if (!signedIn || !state?.ready) return;
        clearTimeout(state.timer);
        await state.staging;
        return sync.flush();
    }

    window.addEventListener('pagehide', () => flushPosition(reading));
    window.addEventListener('online', () => sync.flush());
    document.addEventListener('visibilitychange', () => {
        if (document.hidden) flushPosition(reading);
        else {
            sync.flush();
            if (!reading) refreshShelf();
        }
    });

    async function changeBookmark(page, remove) {
        const state = reading;
        if (!state?.ready) return;
        try {
            if (signedIn) {
                const url = '/api/book/' + state.id + '/bookmarks';
                await readerRequest(remove ? url + '/' + page : url, remove ? {method:'DELETE'} : {
                    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({page})
                });
                if (state !== reading) return;
                const response = await readerRequest(url);
                const data = await response.json();
                if (state !== reading) return;
                state.marks = data.bookmarks.map(page => ({page, label:data.labels?.[page] || ''}));
            } else {
                const next = getBookmarks().filter(item => item.page !== page);
                if (!remove) next.push({page});
                next.sort((a,b) => a.page-b.page);
                localStorage.setItem(storageKey('bookmarks'), JSON.stringify(next));
            }
            renderBookmarks();
            if (!remove) openDrawer('bookmarks');
        } catch (error) {
            if (state === reading) alert('Yer imi işlemi tamamlanamadı. Kitabı yeniden açıp kontrol et.');
        }
    }



    // VURGULAMA RENKLERİ
    const highlightColors = [
        { name: "Kırmızı", value: "#EF4444" },
        { name: "Turuncu", value: "#F97316" },
        { name: "Sarı", value: "#EAB308" },
        { name: "Yeşil", value: "#22C55E" },
        { name: "Zümrüt", value: "#10B981" },
        { name: "Turkuaz", value: "#14B8A6" },
        { name: "Mavi", value: "#3B82F6" },
        { name: "Lacivert", value: "#6366F1" },
        { name: "Mor", value: "#A855F7" },
        { name: "Pembe", value: "#EC4899" }
    ];

    const highlightColorStorageKey = "bibliotheca_highlight_color";
    const defaultHighlightColor = "#EF4444";

    function getSavedHighlightColor() {
        try {
            const saved = localStorage.getItem(highlightColorStorageKey);
            return highlightColors.some(color => color.value === saved)
                ? saved
                : defaultHighlightColor;
        } catch (_) {
            return defaultHighlightColor;
        }
    }

    let selectedHighlightColor = getSavedHighlightColor();

    function saveSelectedHighlightColor(color) {
        selectedHighlightColor = color;
        try {
            localStorage.setItem(highlightColorStorageKey, color);
        } catch (error) {
            console.warn("Vurgulama rengi kaydedilemedi:", error);
        }
        updateHighlightPalette();
    }

    // RENK SEÇİM PANELİNİ OLUŞTUR
    let highlightPalette = null;

    function updateHighlightPalette() {
        if (!highlightPalette) return;

        highlightPalette.querySelectorAll(".reader-highlight-color").forEach(button => {
            const active = button.dataset.color === selectedHighlightColor;
            button.classList.toggle("active", active);
            button.setAttribute("aria-pressed", String(active));
        });
    }

    function createHighlightPalette() {
        if (!highlightSelectionButton || highlightPalette) return;

        highlightPalette = document.createElement("div");
        highlightPalette.className = "reader-highlight-palette";
        highlightPalette.setAttribute("role", "group");
        highlightPalette.setAttribute("aria-label", "Vurgulama rengi seç");

        highlightColors.forEach(color => {
            const button = document.createElement("button");
            button.type = "button";
            button.className = "reader-highlight-color";
            button.style.backgroundColor = color.value;
            button.dataset.color = color.value;
            button.title = color.name;
            button.setAttribute("aria-label", `${color.name} vurgulama rengi`);
            button.setAttribute("aria-pressed", String(color.value === selectedHighlightColor));

            // Renk seçerken metin seçiminin kaybolmasını önle.
            button.addEventListener("mousedown", event => event.preventDefault());

            button.addEventListener("click", () => {
                saveSelectedHighlightColor(color.value);
            });

            highlightPalette.appendChild(button);
        });

        highlightSelectionButton.insertAdjacentElement("afterend", highlightPalette);
        updateHighlightPalette();
    }

    createHighlightPalette();

    // MODAL
    function openModal() {
        if (!modal) return;
        modal.hidden = false;
        document.body.style.overflow = "hidden";
    }

    function closeModal() {
        if (!modal || uploadForm?.getAttribute("aria-busy") === "true") return;
        modal.hidden = true;
        document.body.style.overflow = "";
    }

    openModalButton?.addEventListener("click", openModal);
    emptyAddButton?.addEventListener("click", openModal);
    closeModalButton?.addEventListener("click", closeModal);
    cancelButton?.addEventListener("click", closeModal);
    modal?.addEventListener("click", event => {
        if (event.target === modal) closeModal();
    });

    // Kitaplık düzeni ve menü
    const grid = document.getElementById('bookGrid');
    const layoutKey = 'bibliotheca.layout.' + document.documentElement.dataset.themeUser;
    const gridBtn = document.getElementById('asGrid');
    const listBtn = document.getElementById('asList');
    function layout(list) {
        grid.classList.toggle('as-list', list);
        listBtn.setAttribute('aria-pressed', String(list));
        gridBtn.setAttribute('aria-pressed', String(!list));
        try { localStorage.setItem(layoutKey, list ? 'list' : 'grid'); } catch {}
    }
    let initialList = false;
    try { initialList = localStorage.getItem(layoutKey) === 'list'; } catch {}
    layout(initialList);
    const updateCards = bindShelfCards(grid, bookCards, shelf, signedIn);
    updateCards();
    gridBtn.onclick = () => layout(false);
    listBtn.onclick = () => layout(true);
    document.getElementById('resetFilters').onclick = () => {
        searchInput.value = '';
        if (stateFilter) stateFilter.value = '';
        if (collectionFilter) collectionFilter.value = '';
        categoryButtons[0].click();
        searchInput.focus();
    };
    const favoriteCount = document.getElementById('favoriteCount');
    const stateFilter = document.getElementById('stateFilter');
    stateFilter?.addEventListener('change', filterBooks);
    const collectionFilter = document.getElementById('collectionFilter');
    if (collectionFilter) bindCollections(filterBooks);
    let favoritesOnly = false;
    function updateNav() {
        const next = !!favoriteCount && location.hash === '#favorites';
        if (next !== favoritesOnly) {
            favoritesOnly = next;
            document.getElementById('shelfTitle').textContent = next ? 'Favorilerim' : 'Kitaplığım';
            searchInput.value = '';
            categoryButtons.forEach(item => item.classList.toggle('active', item.dataset.category === 'all'));
            filterBooks();
        }
        sidebar.querySelectorAll('.nav-link').forEach(link => {
            const current = link.hash === (location.hash || '#home');
            link.classList.toggle('active', current);
            if (current) link.setAttribute('aria-current','location');
            else link.removeAttribute('aria-current');
        });
    }
    updateNav();
    window.addEventListener('hashchange', updateNav);
    document.querySelectorAll('.flash-message button').forEach(button => {
        button.onclick = () => button.parentElement.remove();
    });
    const removal = document.getElementById('removePanel');
    document.querySelectorAll('.removeForm').forEach(form => {
        form.querySelector('button').onclick = event => {
            event.preventDefault();
            document.getElementById('removeName').textContent = form.dataset.title;
            removal.returnValue = '';
            removal.onclose = () => {
                if (removal.returnValue === 'remove') form.submit();
            };
            removal.showModal();
        };
    });
    document.addEventListener('keydown', event => {
        if (event.key === 'Escape') {
            if (editBookModal && !editBookModal.hidden) closeEditBookModal();
            sidebar.classList.remove('active');
        }
    });
    function setFileError(message) {
        document.getElementById('fileError').textContent = message;
    }
    pdfInput?.addEventListener('change', () => setFileError(''));


    // ARAMA VE KATEGORİ FİLTRESİ
    function filterBooks() {
        const term = searchInput?.value.toLocaleLowerCase("tr").trim() || "";
        const activeButton = document.querySelector(".category-button.active");
        const selectedCategory = activeButton?.dataset.category || "all";
        let visibleCount = 0, savedCount = 0;

        bookCards.forEach(card => {
            const title = (card.dataset.title || "").toLocaleLowerCase("tr");
            const author = (card.dataset.author || "").toLocaleLowerCase("tr");
            const category = card.dataset.category || "Genel";
            const matchesSearch = title.includes(term) || author.includes(term);
            let matchesCategory = selectedCategory === "all" || category === selectedCategory;

            if (selectedCategory === "Genel" && (category === "Genel" || category === "Diğer")) {
                matchesCategory = true;
            }

            const saved = card.dataset.saved === '1';
            if (saved) savedCount++;
            const matchesState = !stateFilter?.value || stateFilter.value === card.dataset.state;
            const inCollection = !collectionFilter?.value || card.dataset.collections.split(',').includes(collectionFilter.value);
            card.hidden = !(inCollection && matchesState && matchesSearch && matchesCategory && (!favoritesOnly || saved));
            if (!card.hidden) visibleCount++;
        });

        if (favoriteCount) favoriteCount.textContent = savedCount;
        document.getElementById('emptyFavorites').hidden = !favoritesOnly || savedCount > 0;
        document.getElementById('emptyState').hidden = favoritesOnly || bookCards.length > 0;
        if (noResults) noResults.hidden = visibleCount !== 0 || !(favoritesOnly ? savedCount : bookCards.length);
        document.getElementById('resultCount').textContent = visibleCount + ' kitap';
        categoryButtons.forEach(item => item.setAttribute('aria-pressed', String(item === activeButton)));
    }

    filterBooks();
    searchInput?.addEventListener("input", filterBooks);
    categoryButtons.forEach(button => button.addEventListener("click", () => {
        categoryButtons.forEach(item => item.classList.remove("active"));
        button.classList.add("active");
        filterBooks();
    }));

    // ANA MENÜ
    menuButton?.addEventListener("click", () => sidebar?.classList.toggle("active"));

    sidebar?.querySelectorAll(".nav-link").forEach(link => {
        link.addEventListener("click", () => sidebar.classList.remove("active"));
    });

    document.addEventListener("click", event => {
        if (window.innerWidth <= 700 && sidebar && menuButton &&
            !sidebar.contains(event.target) && !menuButton.contains(event.target)) {
            sidebar.classList.remove("active");
        }
    });

    // KİTAP BİLGİLERİNİ DÜZENLE
    function closeEditBookModal() {
        if (editBookModal) editBookModal.hidden = true;
        document.body.style.overflow = "";
    }

    document.querySelectorAll(".edit-book").forEach(button => button.addEventListener("click", () => {
        if (!editBookModal || !editBookForm) return;

        editBookForm.action = `/edit/${button.dataset.bookId}`;
        document.getElementById("editBookTitle").value = button.dataset.title || "";
        document.getElementById("editBookAuthor").value = button.dataset.author || "";
        document.getElementById("editBookCategory").value = button.dataset.category || "Genel";
        document.getElementById("editBookDescription").value = button.dataset.description || "";

        editBookForm.querySelector('.publicationFields').open = false;
        for (const input of editBookForm.querySelectorAll('[data-publication]')) {
            input.value = button.dataset[input.name] || '';
        }
        editBookModal.hidden = false;
        document.body.style.overflow = "hidden";
    }));

    closeEditModal?.addEventListener("click", closeEditBookModal);
    cancelEditBook?.addEventListener("click", closeEditBookModal);
    editBookModal?.addEventListener("click", event => {
        if (event.target === editBookModal) closeEditBookModal();
    });

    // PDF YÜKLEME FORMU
    pdfInput?.addEventListener("change", () => {
        const file = pdfInput.files[0];

        if (!file) {
            if (fileNameDisplay) fileNameDisplay.textContent = "Bilgisayarından bir PDF yükle";
            return;
        }

        if (!file.name.toLowerCase().endsWith(".pdf")) {
            setFileError("Lütfen yalnızca PDF dosyası seç.");
            pdfInput.value = "";
            fileNameDisplay.textContent = "Bilgisayarından bir PDF yükle";
            return;
        }

        if (file.size > Number(pdfInput.dataset.limit)) {
            setFileError("PDF en fazla 1 GB olabilir.");
            pdfInput.value = "";
            fileNameDisplay.textContent = "Bilgisayarından bir PDF yükle";
            return;
        }

        fileNameDisplay.textContent = `${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`;
    });

    uploadForm?.addEventListener("submit", event => {
        if (!pdfInput?.files.length) {
            event.preventDefault();
            setFileError("Önce bir PDF dosyası seçmelisin.");
            return;
        }

        event.preventDefault();
        if (uploadForm.getAttribute("aria-busy") === "true") return;
        const formData = new FormData(uploadForm);
        const meter = document.getElementById("uploadMeter");
        const bar = meter.querySelector("progress");
        const label = meter.querySelector("span");
        const xhr = new XMLHttpRequest();
        const controls = [...uploadForm.elements, closeModalButton].filter(el => el && !el.disabled);
        function fail(message) {
            controls.forEach(el => el.disabled = false);
            uploadForm.removeAttribute("aria-busy");
            meter.hidden = true;
            setFileError(message);
        }
        setFileError("");
        meter.hidden = false;
        bar.value = 0;
        label.textContent = "Aktarım başlıyor…";
        uploadForm.setAttribute("aria-busy", "true");
        controls.forEach(el => el.disabled = true);
        document.getElementById("submitUpload").textContent = "Yükleniyor…";
        const submit = document.getElementById("submitUpload");
        xhr.upload.onprogress = e => {
            if (!e.lengthComputable) return;
            bar.value = Math.floor(e.loaded / e.total * 100);
            label.textContent = "Yükleniyor · %" + bar.value;
        };
        xhr.upload.onload = () => {
            bar.removeAttribute("value");
            label.textContent = "Aktarım tamamlandı. PDF sayfaları işleniyor…";
        };
        xhr.open("POST", uploadForm.action);
        xhr.responseType = "json";
        xhr.setRequestHeader("X-Upload", "1");
        xhr.setRequestHeader("X-Library-CSRF", formData.get("library_csrf"));
        xhr.onload = () => {
            if (xhr.status === 200 && xhr.response?.success) {
                location.assign("/");
                return;
            }
            fail(xhr.response?.error || (xhr.status === 403 ? "Oturumunu yenile ve yönetici yetkini kontrol et." : "PDF yüklenemedi."));
        };
        xhr.onerror = () => fail("Bağlantı kesildi. Kitaplığı kontrol edip tekrar dene.");
        xhr.onloadend = () => { submit.textContent = "Kitaplığa ekle"; };
        xhr.send(formData);
    });

    // TEMA AYARLARI: VARSAYILAN KARANLIK
    function getSavedTheme() {
        try {
            return localStorage.getItem("bibliotheca_reader_theme") || "dark";
        } catch (_) {
            return "dark";
        }
    }

    const readingStyle = readerRoot ? window.createReadingStyle(readerRoot,readerContent) : null;
    function applyReaderTheme() {
        if (!readerRoot) return;

        const theme = getSavedTheme();
        readerRoot.dataset.theme = theme;
        readerRoot.classList.toggle("pdf-dark-enabled", theme === "dark");

        if (themeToggle) {
            themeToggle.textContent = theme === "dark" ? "☼" : "☾";
            themeToggle.title = theme === "dark" ? "Özgün PDF’ye dön" : "Okuma paletine dön";
        }

        if (drawerThemeToggle) {
            drawerThemeToggle.textContent = theme === "dark" ? "Özgün PDF’ye dön" : "Okuma paletine dön";
        }

        readingStyle?.refresh();
    }

    function toggleTheme() {
        const nextTheme = getSavedTheme() === "dark" ? "light" : "dark";

        try {
            localStorage.setItem("bibliotheca_reader_theme", nextTheme);
        } catch (_) {}

        applyReaderTheme();
    }

    themeToggle?.addEventListener("click", toggleTheme);
    drawerThemeToggle?.addEventListener("click", toggleTheme);


    applyReaderTheme();

    // OKUMA PANELİ
    function openDrawer(tab = "outline") {
        readerDrawer?.classList.add("open");
        readerDrawer?.setAttribute("aria-hidden", "false");

        if (readerDrawerBackdrop) readerDrawerBackdrop.hidden = false;

        setDrawerTab(tab);
    }

    function closeDrawer() {
        readerDrawer?.classList.remove("open");
        readerDrawer?.setAttribute("aria-hidden", "true");

        if (readerDrawerBackdrop) readerDrawerBackdrop.hidden = true;
    }

    function setDrawerTab(tab) {
        drawerTabs.forEach(button => button.classList.toggle("active", button.dataset.readerTab === tab));
        outlinePanel?.classList.toggle("active", tab === "outline");
        bookmarksPanel?.classList.toggle("active", tab === "bookmarks");
        settingsPanel?.classList.toggle("active", tab === "settings");
        annotationsPanel?.classList.toggle("active", tab === "annotations");
    }

    readerMenuButton?.addEventListener("click", () => openDrawer("outline"));
    closeReaderDrawerButton?.addEventListener("click", closeDrawer);
    readerDrawerBackdrop?.addEventListener("click", closeDrawer);

    drawerTabs.forEach(button => {
        button.addEventListener("click", () => setDrawerTab(button.dataset.readerTab));
    });

    // OKUMA KONUMU
    function saveReadingPosition() {
        if (!activeBookId || !pdfDocument) return;

        const percent = Math.round((currentPage / pdfDocument.numPages) * 100);

        queuePosition();

        if (readerStatus) readerStatus.textContent = `Okuma konumu: ${currentPage}. sayfa · %${percent} tamamlandı`;
        if (readerProgress) readerProgress.textContent = `%${percent}`;
        if (pageNumberInput) pageNumberInput.value = currentPage;
    }

    function loadReadingPosition() {
        try {
            const saved = Number(localStorage.getItem(storageKey("progress")));

            if (Number.isInteger(saved) && saved >= 1 && saved <= pdfDocument.numPages) {
                return saved;
            }
        } catch (_) {}

        return 1;
    }

    function updateCurrentPageFromScroll() {
        if (!reading?.ready || isClosing || !pdfDocument || !pagesList.children.length) return;

        const areaRect = readerContent.getBoundingClientRect();
        const marker = areaRect.top + Math.min(areaRect.height * 0.28, 180);
        const found = pageAt(marker) + 1;
        schedulePages();

        if (found !== currentPage) {
            currentPage = found;
            saveReadingPosition();
        }
    }

    // PDF SAYFALARINI TANIYIP GEREKTİĞİNDE ÇİZ
    // Sayfa konumları sıralı. Uzun kitapta her kaydırmada tüm listeyi dolaşma.
    function pageAt(y) {
        const pages = pagesList.children;
        let lo = 0, hi = pages.length;
        while (hi - lo > 1) {
            const mid = (lo + hi) >> 1;
            if (pages[mid].getBoundingClientRect().top <= y) lo = mid;
            else hi = mid;
        }
        return lo;
    }

    function releasePage(number, job) {
        const el = job.el;
        renderingPages.delete(number);
        job.task?.cancel?.();
        readingStyle?.release(el);
        bookSearch.unregister(el);
        const canvas = el.querySelector("canvas");
        if (canvas) canvas.width = canvas.height = 0;
        el.replaceChildren();
        el.classList.remove("page-render-error");
        job.page?.cleanup();
    }

    let jumpTimer, lastScroll, lastLeap = -Infinity;
    function clearPageRendering() {
        clearTimeout(jumpTimer);
        jumpTimer = lastScroll = undefined;
        lastLeap = -Infinity;
        cancelAnimationFrame(renderFrame);
        renderFrame = 0;
        for (const [n, job] of renderingPages) releasePage(n, job);
        readingStyle?.clear();
        pagesList.replaceChildren();
    }

    function schedulePages() {
        if (!renderFrame && pdfDocument && !isClosing) renderFrame = requestAnimationFrame(updatePages);
    }

    function updatePages() {
        renderFrame = 0;
        if (!pdfDocument || isClosing || !pagesList.children.length) return;
        const {top, bottom} = readerContent.getBoundingClientRect();
        // Tek atlamayı hemen çiz. Art arda ekranlar aşılırsa son konumu bekle.
        const position = readerContent.scrollTop;
        if (Math.abs(position-lastScroll) > (bottom-top)*1.5) {
            const now = performance.now();
            if (now-lastLeap < 95) {
                clearTimeout(jumpTimer);
                jumpTimer=setTimeout(()=>{jumpTimer=undefined; schedulePages();},65);
            }
            lastLeap=now;
        }
        lastScroll=position;
        if (jumpTimer) return;
        const pages = pagesList.children, candidates = [];
        // Önce görünür alan, ardından yakın sayfalar. Geri dönüşlerde küçük bir tampon bırak.
        // Büyük tuvalleri görünür alana yaklaştıklarında hazırla.
        const density = Math.min(window.devicePixelRatio || 1, 1.7);
        const large = pageWidth*density >= 1250;
        const ahead = large ? 110 : 360;
        const retain = large ? 230 : 660;
        for (let i = pageAt(top - ahead); i < pages.length; i++) {
            const rect = pages[i].getBoundingClientRect();
            if (rect.top > bottom + ahead) break;
            if (!renderingPages.has(i + 1)) {
                candidates.push({el:pages[i], number:i+1, distance:Math.max(top-rect.bottom+1, rect.top-bottom+1, 0)});
            }
        }
        const selection = window.getSelection();
        for (const [n, job] of renderingPages) {
            const rect = job.el.getBoundingClientRect();
            const margin = job.done ? retain : ahead;
            if (rect.bottom >= top-margin && rect.top <= bottom+margin) continue;
            if (selection && !selection.isCollapsed && selection.containsNode(job.el, true)) continue;
            releasePage(n, job);
        }
        candidates.sort((a,b) => a.distance-b.distance);
        for (const job of candidates) {
            if (running >= 2) break;
            renderingPages.set(job.number, job);
            running++;
            renderPage(job).finally(() => {
                running--;
                schedulePages();
            });
        }
    }

    document.addEventListener("selectionchange", () => {
        if (reading?.ready && window.getSelection()?.isCollapsed) schedulePages();
    });

    async function renderPage(job) {
        const {number:pageNumber, el:pageElement} = job;
        const valid = () => renderingPages.get(pageNumber) === job;
        try {
            const page = await pdfDocument.getPage(pageNumber);
            if (!valid()) return;
            job.page = page;
            const base = page.getViewport({scale:1});
            const viewport = page.getViewport({scale:pageWidth/base.width});
            const ratio = base.height/base.width;
            if (pageElement.style.getPropertyValue("--ratio") !== String(ratio)) {
                const before = pageElement.getBoundingClientRect();
                pageElement.style.setProperty("--ratio", String(ratio));
                if (before.bottom <= readerContent.getBoundingClientRect().top) {
                    readerContent.scrollBy({top:pageElement.getBoundingClientRect().height-before.height, behavior:"instant"});
                }
            }
            const canvas = createLayers(pageElement, pageNumber);
            // Yüksek DPI ve büyük yakınlaştırmada tek tuval için yaklaşık 24 MiB üst sınırı.
            const pixelRatio = Math.min(window.devicePixelRatio || 1, 1.7,
                Math.sqrt(6291456 / (viewport.width * viewport.height)), 16384 / viewport.height);

            canvas.width = Math.floor(viewport.width * pixelRatio);
            canvas.height = Math.floor(viewport.height * pixelRatio);
            canvas.style.width = `${Math.floor(viewport.width)}px`;
            canvas.style.height = `${Math.floor(viewport.height)}px`;
            if(canvas.parentElement?.classList.contains('paperSurface')) layoutPaper(canvas,pageTools,readerContent,false);

            const stopTracking = readingStyle?.track(canvas);
            try {
                const task = page.render({
                    canvasContext: canvas.getContext("2d", { alpha: false }),
                    viewport,
                    transform: pixelRatio !== 1 ? [pixelRatio, 0, 0, pixelRatio, 0, 0] : null,
                    background: "#ffffff"
                });

                job.task = task;
                await task.promise;
            } finally {
                stopTracking?.();
            }
            if (!valid()) return;
            job.task = null;
            if(canvas.parentElement?.classList.contains('paperSurface')) layoutPaper(canvas,pageTools,readerContent,true);
            readingStyle?.render(pageElement);

            const textLayer = pageElement.querySelector(".textLayer");
            const highlightsLayer = pageElement.querySelector(".reader-highlights-layer");

            if (highlightsLayer) {
                highlightsLayer.style.width = `${Math.floor(viewport.width)}px`;
                highlightsLayer.style.height = `${Math.floor(viewport.height)}px`;
            }

            if (textLayer) {
                // PDF.js 3.11 text layer: it must exactly match the canvas viewport.
                textLayer.innerHTML = "";
                textLayer.style.width = `${Math.floor(viewport.width)}px`;
                textLayer.style.height = `${Math.floor(viewport.height)}px`;
                textLayer.style.setProperty("--scale-factor", String(viewport.scale));
                textLayer.style.pointerEvents = "auto";
                textLayer.style.userSelect = "text";
                textLayer.style.webkitUserSelect = "text";

                try {
                    const textContent = await page.getTextContent();
                    if (!valid()) return;

                    if (typeof pdfjsLib.renderTextLayer === "function" && textContent.items.length) {
                        const textDivs = [];
                        const textTask = pdfjsLib.renderTextLayer({
                            textContentSource: textContent,
                            container: textLayer,
                            viewport,
                            textDivs
                        });

                        job.task = textTask;
                        if (textTask?.promise) await textTask.promise;
                        if (!valid()) return;
                        bookSearch.register(pageElement,textContent.items,textDivs);

                        // Explicitly make generated text runs selectable and interactive.
                        textLayer.querySelectorAll("span").forEach(span => {
                            span.style.pointerEvents = "auto";
                            span.style.userSelect = "text";
                            span.style.webkitUserSelect = "text";
                        });
                    } else if (!textContent.items.length) {
                        console.info(`Sayfa ${pageNumber}: PDF içinde seçilebilir metin yok; sayfa taranmış görüntü olabilir.`);
                    } else {
                        console.error("PDF.js renderTextLayer API bulunamadı.");
                    }
                } catch (textError) {
                    if (!valid()) return;
                    console.error(`Sayfa ${pageNumber} metin katmanı oluşturulamadı:`, textError);
                }
            }

            renderPageHighlights(pageNumber, pageElement);

        } catch (error) {
            if (valid() && error?.name !== "RenderingCancelledException") {
                console.error(`Sayfa ${pageNumber} çizilemedi:`, error);
                pageElement.classList.add("page-render-error");
            }
        } finally {
            job.done = true;
            job.task = null;
        }
    }

    function createLayers(wrapper, page) {
        const canvas = document.createElement("canvas");
        canvas.setAttribute("aria-label", `${page}. sayfa`);

        const textLayer = document.createElement("div");
        textLayer.className = "textLayer";
        textLayer.dataset.pageNumber = String(page);

        const highlightsLayer = document.createElement("div");
        highlightsLayer.className = "reader-highlights-layer";

        const pageNumber = document.createElement("span");
        pageNumber.className = "reader-page-number";
        pageNumber.textContent = String(page);

        if (pageTools.angle || pageTools.trim) {
            const clip=document.createElement('div'), surface=document.createElement('div');
            clip.className='paperClip';
            surface.className='paperSurface';
            surface.append(canvas,highlightsLayer,textLayer);
            clip.append(surface);
            wrapper.append(clip,pageNumber);
        } else wrapper.append(canvas, highlightsLayer, textLayer, pageNumber);
        return canvas;
    }

    function setPageWidth() {
        pageWidth = Math.max(260, Math.min(readerContent.clientWidth - 24, 920)) * zoom;
        pagesList.style.setProperty("--page-width", pageWidth + "px");
    }

    function buildPageList() {
        clearPageRendering();
        setPageWidth();
        const fragment = document.createDocumentFragment();
        for (let page = 1; page <= pdfDocument.numPages; page++) {
            const wrapper = document.createElement("section");
            wrapper.className = "reader-page";
            wrapper.dataset.pageNumber = String(page);
            fragment.appendChild(wrapper);
        }
        pagesList.appendChild(fragment);
    }

    function goToPage(pageNumber) {
        if (!pdfDocument || isClosing) return;
        const safePage = Math.max(1, Math.min(pdfDocument.numPages, Math.trunc(Number(pageNumber)) || 1));
        const target = pagesList.children[safePage - 1];
        if (!target) return;
        currentPage = safePage;
        target.scrollIntoView({ behavior: "instant", block: "start" });
        schedulePages();
        saveReadingPosition();
        closeDrawer();
    }

    const bookSearch=createBookSearch(()=>pdfDocument,goToPage,pagesList);

    // PDF İÇİNDEKİLER
    async function loadOutline(owner=pdfDocument) {
        readerOutline.innerHTML = "";

        try {
            const outline = await owner.getOutline();
            if (owner !== pdfDocument || isClosing) return;

            if (!outline?.length) {
                readerOutline.innerHTML = '<p class="reader-muted">Bu PDF dosyasında içindekiler bilgisi bulunmuyor.</p>';
                return;
            }

            async function addItems(items, container, depth = 0) {
                for (const item of items) {
                    const button = document.createElement("button");
                    button.textContent = item.title || "Başlıksız bölüm";
                    button.style.paddingLeft = `${10 + depth * 14}px`;

                    button.addEventListener("click", async () => {
                        try {
                            const destination = typeof item.dest === "string"
                                ? await pdfDocument.getDestination(item.dest)
                                : item.dest;

                            if (!destination) return;

                            const pageIndex = await pdfDocument.getPageIndex(destination[0]);
                            await goToPage(pageIndex + 1);
                        } catch (error) {
                            console.warn("İçindekiler bağlantısı açılamadı:", error);
                        }
                    });

                    container.appendChild(button);

                    if (item.items?.length) await addItems(item.items, container, depth + 1);
                }
            }

            await addItems(outline, readerOutline);
        } catch (error) {
            if (owner !== pdfDocument || isClosing) return;
            console.warn("PDF içindekileri okunamadı:", error);
            readerOutline.innerHTML = '<p class="reader-muted">İçindekiler bilgisi okunamadı.</p>';
        }
    }

    // YER İMLERİ
    function getBookmarks() {
        if (signedIn) return reading?.marks || [];
        try {
            return JSON.parse(localStorage.getItem(storageKey("bookmarks")) || "[]");
        } catch (_) {
            return [];
        }
    }

    const editor = document.getElementById('readingEditor');
    const editForm = document.getElementById('readingEditForm');
    const editValue = document.getElementById('editorValue');
    const editMessage = document.getElementById('editorMessage');
    const editSave = document.getElementById('editorSave');
    editor.onclose = () => {
        editForm.onsubmit = null;
        editValue.value = '';
        editMessage.textContent = '';
    };
    document.getElementById('editorCancel').onclick = () => editor.close();
    function editReadingItem(item, isNote) {
        const owner = reading;
        if (!owner || editor.open) return;
        const page = isNote ? item.page_number : item.page;
        document.getElementById('editorTitle').textContent =
            (isNote ? 'Notu düzenle' : 'Yer imini adlandır') + ' · Sayfa ' + page;
        document.getElementById('editorLabel').textContent = isNote ? 'Notun' : 'Yer imi adı';
        editValue.rows = isNote ? 6 : 1;
        editValue.maxLength = isNote ? 5000 : 80;
        editValue.value = isNote ? item.note_text : item.label || '';
        editMessage.textContent = isNote ? 'Kitaptan seçtiğin alıntı aynı kalır.' : 'Adı kaldırmak için alanı boş bırak.';
        editSave.disabled = false;
        editForm.onsubmit = async event => {
            event.preventDefault();
            if (owner !== reading || editSave.disabled) return;
            const value = editValue.value.trim();
            if (isNote && !value) { editMessage.textContent = 'Not boş olamaz.'; return; }
            if (!isNote && /[\r\n]/.test(value)) { editMessage.textContent = 'Tek satırlık bir ad yaz.'; return; }
            editSave.disabled = true;
            const submit = editForm.onsubmit;
            try {
                if (isNote || signedIn) {
                    const url = isNote ? '/api/annotations/' + item.id :
                        '/api/book/' + owner.id + '/bookmarks/' + page;
                    await readerRequest(url, {method:'PATCH', headers:{'Content-Type':'application/json'},
                        body:JSON.stringify(isNote ? {note_text:value} : {label:value})});
                } else {
                    const saved = getBookmarks();
                    const mark = saved.find(entry=>entry.page === page);
                    if (!mark) throw new Error('Yer imi bulunamadı.');
                    mark.label = value;
                    localStorage.setItem(storageKey('bookmarks'), JSON.stringify(saved));
                }
                if (owner !== reading) return;
                if (isNote) {
                    item.note_text = value;
                    renderAnnotationsList();
                } else {
                    item.label = value;
                    renderBookmarks();
                }
                if (editForm.onsubmit === submit) editor.close();
            } catch (error) {
                if (editForm.onsubmit === submit) {
                    editMessage.textContent = error.status ? error.message : 'Kaydedilemedi. Tekrar dene.';
                    editSave.disabled = false;
                }
            }
        };
        editor.showModal();
        editValue.focus();
        editValue.select();
    }

    function editButton(item, isNote) {
        const button = document.createElement('button');
        button.type = 'button';
        button.textContent = isNote || item.label ? 'Düzenle' : 'Ad ver';
        button.onclick = () => editReadingItem(item, isNote);
        return button;
    }

    function renderBookmarks() {
        if (!readerBookmarks) return;

        const bookmarks = getBookmarks();
        readerBookmarks.innerHTML = "";

        if (!bookmarks.length) {
            readerBookmarks.innerHTML = '<p class="reader-muted">Henüz yer imi eklenmedi.</p>';
            return;
        }

        bookmarks.forEach(bookmark => {
            const row = document.createElement("div");
            row.style.display = "flex";
            row.style.alignItems = "center";
            row.style.gap = "5px";

            const openButton = document.createElement("button");
            openButton.textContent = (bookmark.label ? bookmark.label + " · " : "") + "Sayfa " + bookmark.page;
            openButton.style.flex = "1";
            openButton.addEventListener("click", () => goToPage(bookmark.page));

            const deleteButton = document.createElement("button");
            deleteButton.textContent = "×";
            deleteButton.title = "Yer imini sil";
            deleteButton.style.width = "38px";
            deleteButton.style.textAlign = "center";

            deleteButton.addEventListener("click", () => {
                changeBookmark(bookmark.page, true);
            });

            row.className = 'named-bookmark';
            row.append(openButton, editButton(bookmark, false), deleteButton);
            readerBookmarks.appendChild(row);
        });
    }

    function addCurrentBookmark() {
        if (!pdfDocument) return;

        const bookmarks = getBookmarks();

        if (bookmarks.some(item => item.page === currentPage)) {
            alert("Bu sayfa zaten yer imlerinde kayıtlı.");
            return;
        }

        changeBookmark(currentPage, false);
    }

    addBookmarkButton?.addEventListener("click", addCurrentBookmark);
    addBookmarkFromPanel?.addEventListener("click", addCurrentBookmark);

    // VURGULAMA VE NOTLAR
    async function loadAnnotations() {
        if (!activeBookId) return;
        const owner = reading;
        const revision = owner.notesRevision = (owner.notesRevision || 0) + 1;
        try {
            const response = await readerRequest(`/api/book/${activeBookId}/annotations`);
            const data = await response.json();

            if (owner !== reading || revision !== owner.notesRevision) return;
            annotations = data.annotations || [];
            for (const entry of sync.pending(owner.id,'annotations')) {
                annotations.push({...entry.body,pending:entry.id});
            }
            renderAnnotationsList();

            renderingPages.forEach(({el}) => {
                renderPageHighlights(Number(el.dataset.pageNumber), el);
            });
        } catch (error) {
            if (owner !== reading || revision !== owner.notesRevision) return;
            readerAnnotations.textContent = "Notlar yüklenemedi. Kitabı yeniden aç.";
        }
    }

    function renderPageHighlights(pageNumber, pageElement) {
        const layer = pageElement?.querySelector(".reader-highlights-layer");
        if (!layer) return;

        layer.innerHTML = "";

        annotations
            .filter(item => item.kind === "highlight" && Number(item.page_number) === pageNumber)
            .forEach(item => (item.rects || []).forEach(rect => {
                const mark = document.createElement("div");
                mark.className = "reader-saved-highlight";

                mark.style.left = `${rect.x * 100}%`;
                mark.style.top = `${rect.y * 100}%`;
                mark.style.width = `${rect.w * 100}%`;
                mark.style.height = `${rect.h * 100}%`;

                // Eski vurgulamalarda renk bilgisi yoksa kırmızı kullan.
                const color = highlightColors.some(item => item.value === rect.color)
                    ? rect.color
                    : defaultHighlightColor;

                // Renge yaklaşık %40 saydamlık uygula.
                mark.style.setProperty("--highlight-color", `${color}66`);

                layer.appendChild(mark);
            }));
    }

    const notesFind = document.getElementById('notesFind');
    const notesFilters = document.getElementById('notesFilters');
    const notesQuery = document.getElementById('notesQuery');
    const notesKind = document.getElementById('notesKind');
    const notesCount = document.getElementById('notesCount');

    function resetNotesSearch() {
        notesFilters.hidden = true;
        notesFind.setAttribute('aria-expanded', 'false');
        notesQuery.value = notesKind.value = notesCount.textContent = '';
    }
    function toggleNotesSearch() {
        if (notesFilters.hidden) {
            notesFilters.hidden = false;
            notesFind.setAttribute('aria-expanded', 'true');
            notesQuery.focus();
        } else {
            resetNotesSearch();
            notesFind.focus();
        }
        renderAnnotationsList();
    }
    notesFind.onclick = toggleNotesSearch;
    notesQuery.oninput = notesKind.onchange = renderAnnotationsList;

    function renderAnnotationsList() {
        if (!readerAnnotations) return;

        readerAnnotations.replaceChildren();
        const query = notesQuery.value.trim().split(/\s+/)
            .map(word => word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
            .join('\\s+');
        const pattern = query ? new RegExp(query.toLocaleLowerCase('tr-TR'), 'g') : null;
        const matching = annotations.filter(item =>
            (!notesKind.value || item.kind === notesKind.value) &&
            (!pattern || [item.note_text, item.selected_text].some(value =>
                (value || '').toLocaleLowerCase('tr-TR').search(pattern) !== -1)));
        notesCount.textContent = matching.length + ' / ' + annotations.length + ' kayıt';

        function showText(target, value) {
            if (!pattern) { target.textContent = value; return; }
            let start = 0;
            for (const match of value.toLocaleLowerCase('tr-TR').matchAll(pattern)) {
                const end = match.index + match[0].length;
                const mark = document.createElement('mark');
                mark.textContent = value.slice(match.index, end);
                target.append(value.slice(start, match.index), mark);
                start = end;
            }
            target.append(value.slice(start));
        }

        if (!annotations.length) {
            readerAnnotations.innerHTML = '<p class="reader-muted">Henüz not veya vurgulama yok.</p>';
            return;
        }

        if (!matching.length) {
            readerAnnotations.textContent = 'Eşleşme bulunamadı. Aramayı veya kayıt türünü değiştir.';
            return;
        }
        matching.forEach(item => {
            const card = document.createElement("article");
            card.className = "reader-annotation-card";

            const head = document.createElement("div");
            head.className = "reader-annotation-head";

            const label = document.createElement("strong");
            label.textContent = `${item.kind === "highlight" ? "Vurgulama" : "Not"} · Sayfa ${item.page_number}`;

            const remove = document.createElement("button");
            remove.type = "button";
            remove.textContent = "Sil";

            remove.addEventListener("click", async () => {
                const owner = reading;
                const response = await readerRequest(`/api/annotations/${item.id}`, { method: "DELETE" })
                    .catch(error => alert(error.message));
                if (!response || owner !== reading) return;

                if (response.ok) {
                    annotations = annotations.filter(a => a.id !== item.id);
                    renderAnnotationsList();

                    const pageEl = pagesList.querySelector(`[data-page-number="${item.page_number}"]`);
                    renderPageHighlights(Number(item.page_number), pageEl);
                }
            });

            head.append(label);
            if (item.pending) label.textContent += ' · Eşitleme bekliyor';
            else {
                if (item.kind === 'note') head.append(editButton(item, true));
                head.append(remove);
            }
            card.appendChild(head);

            if (item.selected_text) {
                const quote = document.createElement("blockquote");
                showText(quote, item.selected_text);
                card.appendChild(quote);
            }

            if (item.note_text) {
                const note = document.createElement("p");
                showText(note, item.note_text);
                card.appendChild(note);
            }

            const go = document.createElement("button");
            go.type = "button";
            go.className = "reader-annotation-go";
            go.textContent = "Sayfaya git";
            go.addEventListener("click", () => goToPage(Number(item.page_number)));

            card.appendChild(go);
            readerAnnotations.appendChild(card);
        });
    }

    function getSelectedTextData() {
        const selection = window.getSelection();
        const text = selection ? selection.toString().trim() : "";

        if (!text || !selection.rangeCount) return null;

        const range = selection.getRangeAt(0);

        const pageElement = range.commonAncestorContainer.nodeType === 1
            ? range.commonAncestorContainer.closest?.(".reader-page")
            : range.commonAncestorContainer.parentElement?.closest(".reader-page");

        if (!pageElement) return null;

        const pageRect = pageElement.querySelector("canvas")?.getBoundingClientRect()
            || pageElement.getBoundingClientRect();

        const rects = [...range.getClientRects()].map(r => ({
            x: Math.max(0, (r.left - pageRect.left) / pageRect.width),
            y: Math.max(0, (r.top - pageRect.top) / pageRect.height),
            w: Math.min(1, r.width / pageRect.width),
            h: Math.min(1, r.height / pageRect.height)
        })).filter(r => r.w > 0 && r.h > 0).map(r=>originalRect(r,pageTools.angle));

        return {
            text,
            page: Number(pageElement.dataset.pageNumber),
            rects
        };
    }

    async function saveAnnotation(kind) {
        if (!activeBookId) return;

        const selected = getSelectedTextData();

        if (!selected) {
            alert("Önce kitap metninden bir bölümü fareyle seçmelisin.");
            return;
        }

        let noteText = "";

        if (kind === "note") {
            noteText = prompt("Bu bölüm için notunu yaz:", "") || "";
            if (!noteText.trim()) return;
        }

        // Her dikdörtgene seçilen rengi ekle.
        const coloredRects = kind === "highlight"
            ? selected.rects.map(rect => ({
                ...rect,
                color: selectedHighlightColor
            }))
            : [];

        const owner = reading;
        if (!owner || isClosing) return;
        if (noteText.length > 5000 || selected.text.length > 5000 || coloredRects.length > 100) {
            alert('Kayıt çok uzun. Daha kısa bir bölüm seç. Not ve alıntı en fazla 5.000 karakter olabilir.');
            return;
        }
        await sync.add(owner.id,'annotations',{
            kind, page_number:selected.page, selected_text:selected.text,
            note_text:noteText, rects:coloredRects
        });
        sync.flush();
        if (owner !== reading || isClosing) return;
        window.getSelection()?.removeAllRanges();
        openDrawer("annotations");
    }

    // Toolbar'a tıklarken tarayıcının metin seçimini kaldırmasını önle.
    [highlightSelectionButton, noteSelectionButton].forEach(button => {
        button?.addEventListener("mousedown", event => event.preventDefault());
    });

    highlightSelectionButton?.addEventListener("click", () => saveAnnotation("highlight"));
    noteSelectionButton?.addEventListener("click", () => saveAnnotation("note"));

    // PDF AÇ
    const pageTools=bindPageTools(()=>({book:activeBookId,page:currentPage}),readerRequest,redrawAtPosition);

    async function openReader(url, title, bookId) {
        if (reading || isClosing) return;
        if (!window.pdfjsLib) {
            alert("PDF okuyucu yüklenemedi. İnternet bağlantını kontrol et.");
            return;
        }

        readerOverlay.hidden = false;
        document.body.style.overflow = "hidden";
        readerTitle.textContent = title || "Kitap okunuyor";
        readerSubtitle.textContent = "PDF · Bibliotheca okuyucu";
        readerLoading.hidden = false;
        readerLoading.textContent = "PDF yükleniyor...";
        readerError.hidden = true;
        pagesList.innerHTML = "";

        activeBookId = bookId || title || "kitap";
        const state = {id:activeBookId, ready:false, marks:[], version:null};
        reading = state;
        annotations = [];
        resetNotesSearch();
        renderAnnotationsList();
        readerBookmarks.replaceChildren();
        readerStatus.textContent = "Okuma konumu yükleniyor…";
        activeBookTitle = title || "Kitap";
        currentPage = 1;
        zoom = preferredZoom / 100;
        displayZoom();
        readerContent.scrollTop = 0;
        pdfDocument = null;

        applyReaderTheme();
        closeDrawer();
        updateHighlightPalette();

        try {
            pdfjsLib.GlobalWorkerOptions.workerSrc =
                "https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js";

            const readerUrl = new URL(url,location.href);
            readerUrl.searchParams.set('reader','1');
            const loadingTask = pdfjsLib.getDocument({ url:readerUrl.href, isEvalSupported: false, withCredentials: true, disableStream: true, disableAutoFetch: true, rangeChunkSize: 1024 * 1024 });
            state.loadingTask = loadingTask;
            const position = signedIn ? (async()=>{
                await sync.ready;
                if (sync.pending(state.id,'progress').length) await sync.flush();
                if (reading !== state || isClosing) return null;
                return (await readerRequest('/api/book/' + state.id + '/state')).json();
            })().catch(()=>null) : null;
            const doc = await loadingTask.promise;
            state.loadingTask = null;
            if (reading !== state || isClosing) { await doc.destroy(); return; }
            pdfDocument = doc;

            pageCountDisplay.textContent = pdfDocument.numPages;
            if (signedIn) {
                try {
                    const data = await position;
                    if (!data) throw Error();
                    if (state !== reading || isClosing) return;
                    state.version = data.version;
                    state.marks = data.bookmarks.map(page => ({page, label:data.labels?.[page] || ''}));
                    const local = sync.pending(state.id,'progress').at(-1);
                    currentPage = Math.max(1, Math.min(pdfDocument.numPages, local?.body.page || data.progress));
                    if (local) state.pending = currentPage;
                } catch (error) {
                    if (state !== reading) return;
                    readerLoading.hidden = true;
                    readerError.hidden = false;
                    readerError.textContent = "Okuma bilgileri alınamadı. Kitaplığı yenileyip tekrar dene.";
                    return;
                }
            } else {
                currentPage = loadReadingPosition();
                readerSubtitle.textContent = "Misafir · Konum ve yer imleri bu tarayıcıda";
            }

            buildPageList();
            renderBookmarks();
            void loadOutline();
            void loadAnnotations();

            if (reading !== state || isClosing) return;
            readerLoading.hidden = true;
            await goToPage(currentPage);
            if (reading !== state || isClosing) return;
            state.ready = true;
            autoTools.start();
            activity?.start();
            saveReadingPosition();
            flushPosition(state);
        } catch (error) {
            if (reading !== state || isClosing) return;
            console.error("PDF yükleme hatası:", error);
            readerLoading.hidden = true;
            readerError.textContent = "PDF açılamadı. Dosya bozuk olabilir veya sunucuya erişilemiyor.";
            readerError.hidden = false;
        }
    }

    shelf?.addEventListener('click', event => {
        const button = event.target.closest('.recent-entry');
        if (button) openReader(button.dataset.pdfUrl, button.dataset.bookTitle, button.dataset.bookId);
    });
    bindArchive(openReader, filterBooks);

    // SAYFA NUMARASI VE KAYDIRMA TAKİBİ
    readerContent?.addEventListener("scroll", () => {
        if (scrollUpdateTimer) cancelAnimationFrame(scrollUpdateTimer);

        scrollUpdateTimer = requestAnimationFrame(updateCurrentPageFromScroll);

        if (savePositionTimer) clearTimeout(savePositionTimer);

        savePositionTimer = setTimeout(saveReadingPosition, 500);
    }, { passive: true });

    prevPageButton?.addEventListener("click", () => goToPage(currentPage - 1));
    nextPageButton?.addEventListener("click", () => goToPage(currentPage + 1));

    pageNumberInput?.addEventListener("change", () => {
        const requested = Number(pageNumberInput.value);

        if (Number.isInteger(requested) && requested >= 1 && pdfDocument && requested <= pdfDocument.numPages) {
            goToPage(requested);
        } else {
            pageNumberInput.value = currentPage;
        }
    });

    // YAKINLAŞTIRMA
    function redrawAtPosition() {
        if (!pdfDocument || isClosing || !pagesList.children.length) return;
        const top = readerContent.getBoundingClientRect().top;
        const anchor = pagesList.children[pageAt(top + 20)];
        const rect = anchor.getBoundingClientRect();
        const fraction = (top - rect.top) / rect.height;
        for (const [n, job] of renderingPages) releasePage(n, job);
        setPageWidth();
        const next = anchor.getBoundingClientRect();
        readerContent.scrollBy({top:next.top - top + fraction * next.height, behavior:"instant"});
        schedulePages();
    }

    const pdfSize = document.getElementById('pdfSize');
    const pdfKey = 'bibliotheca.pdfSize.' + document.documentElement.dataset.themeUser;
    let preferredZoom = 100;
    try {
        const saved = Number(localStorage.getItem(pdfKey));
        if (saved >= 65 && saved <= 180 && saved % 5 === 0) preferredZoom = saved;
    } catch {}
    function displayZoom() {
        pdfSize.value = Math.round(zoom * 100);
        zoomValueDisplay.textContent = pdfSize.value + '%';
        document.getElementById('pdfSizeValue').textContent = '%' + pdfSize.value;
    }
    function chooseZoom(percent) {
        preferredZoom = percent;
        changeZoom(percent / 100 - zoom);
        try { localStorage.setItem(pdfKey, String(percent)); }
        catch { document.getElementById('pdfSizeNotice').textContent = 'Yalnızca bu sekmede geçerli.'; }
    }
    pdfSize.oninput = () => chooseZoom(Number(pdfSize.value));
    document.getElementById('pdfSizeReset').onclick = () => chooseZoom(100);

    function changeZoom(amount) {
        if (!pdfDocument || isClosing) return;
        zoom = Math.max(0.65, Math.min(1.8, Number((zoom + amount).toFixed(2))));
        displayZoom();
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(redrawAtPosition, 110);
    }

    zoomInButton?.addEventListener("click", () => changeZoom(0.1));
    zoomOutButton?.addEventListener("click", () => changeZoom(-0.1));

    // OKUYUCUYU KAPAT
    async function closeReader() {
        if (isClosing) return;

        const state = reading;
        if (state?.ready) saveReadingPosition();
        pageTools.reset();
        if (editor.open) editor.close();
        bookSearch.close();
        isClosing = true;
        activity?.stop();
        autoTools.stop();
        clearTimeout(savePositionTimer);
        clearTimeout(resizeTimer);
        cancelAnimationFrame(scrollUpdateTimer);
        const saving = flushPosition(state);
        clearPageRendering();

        if (state?.loadingTask) {
            try { await state.loadingTask.destroy(); } catch {}
        }
        if (pdfDocument) {
            try {
                await pdfDocument.destroy();
            } catch (_) {}

            pdfDocument = null;
        }

        await Promise.race([saving, new Promise(resolve=>setTimeout(resolve,600))]);
        reading = null;
        annotations = [];
        resetNotesSearch();
        readerAnnotations.replaceChildren();
        pagesList.replaceChildren();
        readerOverlay.hidden = true;
        document.body.style.overflow = "";
        readerError.hidden = true;
        readerLoading.hidden = false;

        closeDrawer();

        activeBookId = null;
        activeBookTitle = "";
        isClosing = false;

        if (signedIn) refreshShelf();
        else updateCards();
    }

    readerClose?.addEventListener("click", closeReader);

    // TAM EKRAN
    fullscreenButton?.addEventListener("click", async () => {
        try {
            if (!document.fullscreenElement) {
                await readerRoot.requestFullscreen();
            } else {
                await document.exitFullscreen();
            }
        } catch (error) {
            console.error("Tam ekran açılamadı:", error);
        }
    });

    // EKRAN BOYUTU DEĞİŞİNCE SAYFALARI YENİDEN ÇİZ
    let resizeTimer;

    window.addEventListener("resize", () => {
        if (!pdfDocument || readerOverlay.hidden) return;

        clearTimeout(resizeTimer);

        resizeTimer = setTimeout(redrawAtPosition, 250);
    });

    // KLAVYE KISAYOLLARI
    document.addEventListener("keydown", event => {
        if (editor.open || document.getElementById('wordTools').open) return;
        if (readerOverlay.hidden) {
            if (event.key === "Escape" && modal && !modal.hidden) closeModal();
            return;
        }

        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'f') {
            event.preventDefault();
            closeDrawer();
            bookSearch.open();
            return;
        }
        if (event.key === "Escape") {
            if (readerDrawer.classList.contains('open') && annotationsPanel.classList.contains('active') && !notesFilters.hidden) {
                event.preventDefault();
                toggleNotesSearch();
                return;
            }
            if (!bookSearch.bar.hidden) {
                event.preventDefault();
                bookSearch.close();
                return;
            }
            if (readerDrawer?.classList.contains("open")) {
                closeDrawer();
            } else if (!document.fullscreenElement) {
                closeReader();
            }
        }

        if (event.key === "ArrowUp" && !event.target.matches("input,select")) {
            goToPage(currentPage - 1);
        }

        if (event.key === "ArrowDown" && !event.target.matches("input,select")) {
            goToPage(currentPage + 1);
        }
    });

    // PWA SERVICE WORKER
    if ("serviceWorker" in navigator) {
        window.addEventListener("load", () => {
            navigator.serviceWorker.register("/static/service-worker.js")
                .catch(error => console.error("Service Worker hatası:", error));
        });
    }
});
