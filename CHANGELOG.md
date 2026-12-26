# Değişiklik geçmişi

## Canlı yayın klasörü
Başlatma ve durdurma komutları, live.py, control.py, cloudflared.exe ve yayın sırasında oluşan Canli-Baglanti.txt artık canli klasöründedir. live.py ve bağlantı dosyasını özel tut.

## Geçici yayın dosyaları
Canli-Baslat.cmd ve Canli-Durdur.cmd canli klasöründe live.py ile çalışır. canli klasöründeki control.py ve cloudflared.exe gereklidir. Canli-Baglanti.txt geçici parola içerir, paylaşma. Yayını yalnız kullanıcı istediğinde başlat.

## 24 Aralık 2026 · Yedekleme ve kurtarma
Yedek-Al.cmd ve backup.py --al ile elle kopyalama, --kontrol ile doğrulama eklendi. Veritabanı kayıt ilişkileri denetleniyor. Bozuk otomatik kopyalar üç geçerli yedek kotasından düşülmüyor.

## 24 Aralık 2026 · Hesap ve oturum kontrolleri
Profil yazımı sırasında geçerli cihaz ve hesap sürümü yeniden doğrulanıyor. Tarayıcının başka kaynak bildirdiği yazma istekleri engelleniyor. Kalıcı çerez her yanıtta yenilenmez, cihaz etkinliği ve oturum değişiklikleriyle yenilenir.

## 24 Aralık 2026 · SQLite sorguları
İstatistikler için günlük satırların yeniden gruplanması ve geçici sıralama kaldırıldı. Ana sayfadaki okuma geçmişi için ek bağlantı gerekmiyor. check_db_performance.py eklendi.

## 24 Aralık 2026 · Kapak ve kitaplık performansı
Kart ve geçmiş görselleri 440×720 sınırında kayıpsız PNG kullanır. C4 ayrı yüksek çözünürlüklü kapak ister. Sunucu belleğinde en fazla 24 MiB PNG ve 256 kayıt tutulur. Tarayıcı dosya değişimini ETag ile denetler. Üye ve misafir kitaplık sorguları gerekli alanları alır.

## 24 Aralık 2026 · Büyük PDF açılışı
reader_cache.py eklendi. Okuma konumu PDF ile paralel istenir. Notlar ve içindekiler ilk sayfayı bekletmez. Okuyucu kapanınca bekleyen PDF yüklemesi iptal edilir. Özgün PDF ve veritabanı şeması değişmedi.

## 24 Aralık 2026 · Okuyucu performansı
PDF çizim tamponları daraltıldı. Gece modu düşük doygunluklu renklerde gereksiz hesapları atlıyor. Geçici piksel blokları yaklaşık 1 MiB ile sınırlandı. Performans testi çizim sayısı, piksel miktarı ve renk dönüşüm süresini raporluyor.

## 24 Aralık 2026 · Kesintide okuma kayıtları
İstatistikler bağlantı geri geldiğinde gerçekleştiği güne kaydedilir. reading_intervals tablosunda çakışan zaman aralıkları birleştirilir. Önceki günlük toplamlar korunur.

## 2026-12-24 · Mobil kitaplık ve hesap ekranları
Dar ekranlarda daha büyük dokunma alanları, C4 için kaydırırken erişilebilir geri düğmesi, satırlı istatistik özeti ve esnek hesap formları eklendi. check_mobile.py geçici kitaplıkta çalışır.

## 24 Aralık 2026 · Sayfa araçları ve mobil okuyucu
Okuyucuya sayfa dönüşü, sınırlı kenar kırpma, isteğe bağlı TDK araması ve yerel OCR eklendi. Türkçe model ve lisans kaynağı [Tesseract tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast). Mobil araç satırı, çekmece sekmeleri, dokunma boyutları ve web uygulaması bildirimi güncellendi. Veritabanı şeması değişmedi.

## 23 Aralık 2026 · Satır takip cetveli
templates/index.html, static/css/reader.css ve check_performance.py güncellendi. static/js/reading-guide.js eklendi. Okuyucu, kuyruk, arama, boyut, istatistik, okuma, kitaplık ve Chrome kontrolleri geçti. Şema değişmedi.

## 23 Aralık 2026 · Okuma istatistikleri ve hedefleri
bgui6_server.py içinde reading_daily, reading_page_days ve reading_goals ile /api/reading-stats eklendi. templates/index.html, static/js/app.js ve check_shelf.py güncellendi. templates/statistics.html, static/js/statistics.js, static/css/statistics.css, check_statistics.py ve check_statistics.cjs eklendi.

## 23 Aralık 2026 · Koleksiyonlar ve yazı boyutu
bgui6_server.py, templates/index.html, templates/archive.html, static/js/app.js, static/js/archive.js güncellendi. static/js/personal.js, static/css/personal.css ve check_sizes.cjs eklendi. check_archive.py, check_shelf.py, check_states.cjs ve check_performance.py genişletildi.

## 20 Aralık 2026 · Okuyucu araçları
static/js/reader-tools.js eklendi. templates/index.html, static/js/app.js ve static/css/reader.css güncellendi. check_performance.py C4 üzerinden açılış ve araç çubukları için genişletildi. Veritabanı değişmedi.

## 20 Aralık 2026 · Kişisel okuma özeti
bgui6_server.py içinde reading_progress.first_read_at, kişisel özet sorgusu ve annotations_owner_book_kind dizini eklendi. templates/archive.html, templates/index.html, static/css/archive.css ve static/js/archive.js güncellendi. check_reading.py ve check_shelf.py genişletildi.

## 20 Aralık 2026 · C4 yayın bilgileri
bgui6_server.py içinde books tablosuna beş isteğe bağlı alan, ISBN ve yıl kontrolü, PDF boyutu eklendi. templates/index.html ve archive.html, static/js/app.js ve archive.js, static/css/archive.css güncellendi. check_library.py ve check_shelf.py genişletildi.

## 20 Aralık 2026 · C4 kapak ışığı
static/js/archive.js kapaktan renk örnekler. static/css/archive.css kapak arkasına radyal geçiş ekler. templates/index.html dosyasında statik sürümler yenilendi. check_shelf.py dört kapak senaryosuyla genişletildi. Veritabanı değişmedi.

## 20 Aralık 2026 · Kart ilerlemesi ve kitaplık sıralaması
bgui6_server.py, templates/index.html, templates/recent.html, static/css/library.css ve static/js/app.js güncellendi. static/js/shelf.js ve check_shelf.py eklendi. Son ve ilk eklenenler, Türkçe kitap adı ve yazar sırası, sayfa sayısı ve son okunanlar destekleniyor. check_shelf, check_archive, check_library, check_reading, check_accounts, check_states, check_reader, check_render_queue, check_search ve check_queue geçti.

## 20 Aralık 2026 · Manuel hesap moderasyonu
bgui6_server.py içinde device_sessions.login_ip ve account_suspensions eklendi. templates/settings.html, static/css/settings.css ve static/js/settings.js yönetici takibi ve manuel onay formları için güncellendi. check_moderation.py eklendi ve check_audit.py genişletildi. Geçici hesaplarla yetki, saklama süresi, giriş engeli, cihaz iptali ve tekrar giriş sınandı.

## Bgui6 · Kişisel okuma durumları
bgui6_server.py içinde reading_states ve C4 durum işlemi eklendi. templates/archive.html, templates/index.html, static/js/archive.js, static/js/app.js ve static/css/library.css güncellendi. Durum seçimi, temizleme ve birleşik filtreler eklendi. check_archive.py ve check_reading.py genişletildi. check_states.cjs eklendi.

## Bgui6 · Sohbet devri
- Dört proje belgesi gözden geçirildi. C4 ve Favorilerim için kaynak dosyalar, veri ilişkileri ve test adımları kaydedildi. Eski görev sıraları tarihçe olarak ayrıldı.
- Okuma durumları, kişisel puanlama, özel koleksiyonlar ve istatistikler planlandı. Bu güncellemede uygulama kodu ve veritabanı değişmedi.

## Bgui6 · Favorilerim
Favorilerim bağlantısı, canlı sayaç ve boş liste mesajı eklendi. Kitaplık filtreleri favorilerle birlikte çalışıyor. Şema değişmedi.
## Bgui6 · C4 Arşiv
Kapak ve başlık C4 ekranını açıyor. Görüntülenme her ayrıntı açılışında artar. Okur sayısı kayıtlı okuma konumlarından gelir. book_views, book_marks ve progress_by_book eklendi. Kitap açıklaması mevcut yönetici formuna bağlı.
## 17 Aralık 2026 · Kesintilerde eşitleme
- static/js/reading-queue.js ve check_queue.cjs eklendi. static/js/app.js, static/css/reader.css, templates/index.html, bgui6_server.py ve check_reading.py güncellendi. annotation_requests tablosu tekrar gönderilen not ve vurguların çoğalmasını engeller. Üyelik sorgusu düzeltildi.
## 17 Aralık 2026 · Hesap hareketleri ve deneme kitaplığı
- bgui6_server.py, templates/index.html, templates/settings.html, static/js/account.js, static/css/account.css ve static/css/settings.css güncellendi. deneme.py, check_input.cjs ve check_audit.py eklendi.
## 16 Aralık 2026 · Aktif oturumlar
- bgui6_server.py sunucu tarafında cihaz oturumu denetimi ve geçiş yedeği ekler. templates/settings.html, static/css/settings.css ve static/js/settings.js güncellendi. check_devices.py eklendi. check_library.py, check_reading.py ve check_gib_upload.py oturum testleri uyarlandı.
## 16 Aralık 2026 · Büyük PDF ve güvenlik
- static/js/app.js içinde PDF.js dinamik kod üretimi kapatıldı. templates/index.html betik sürümü 18 oldu. check_performance.py güncellendi. check_ram.py, test_pdf_gib.py, check_gib_upload.py ve check_registration.py eklendi.
## 16 Aralık 2026 · Yedek izinleri
- backup.py üst klasör izinlerini devralıyor. check_backup.py erişim hatasında yarım yedeğin temizlenmesini denetliyor.
## 16 Aralık 2026 · Okuyucu performansı
- app.js, reading-style.js, book-search.js, reader.css ve index.html güncellendi. Sayfa katmanları gerektiğinde oluşturuluyor, uzaktaki tuval ve metin katmanları kaldırılıyor. Yakınlaştırma tıklamaları 110 ms boyunca birleştiriliyor. bgui6_server.py PDF yanıtında bayt aralığı desteğini bildiriyor. check_performance.py ve check_render_queue.cjs eklendi.
## 16 Aralık 2026 · Bgui6 yedekleme
- backup.py ve check_backup.py eklendi. bgui6_server.py günlük yedeklemeyi başlatıyor. .gitignore özel dosyaları dışarıda tutuyor. Veritabanı şeması değişmedi.
## 15 Aralık 2026 · Bgui6
- Sürüm 0.6. bgui6_server.py, dört Python testi, index.html, app.js ve reader.css güncellendi. Notlar ve yer imleri için düzenleme penceresi ve sahiplik denetimli PATCH uçları eklendi. SQLite yedeği doğrulandıktan sonra bookmarks.label eklendi.
## 15 Aralık 2026 · Not araması ve güvenlik
- Notlar paneli araması ve eşleşme işaretleri eklendi. API yanıtlarının önbelleğe alınması engellendi. Yükleyici CSRF başlığı gönderiyor. Sunucu vurgu verisini doğruluyor. Veritabanı şeması değişmedi.
## 15 Aralık 2026 · Kitap içi arama
- PDF.js ile Türkçe arama, Ctrl+F, sonuç sayacı, geçici işaret ve önceki/sonraki sonuç desteği eklendi. İlk 1000 sonuç gösterilir. Görünüm paneli değiştirilmedi.
## 15 Aralık 2026 · Ortak paletler
- 15 ortak palet, Klasik Siyah, arayüz eşleştirme ve kontrast ayarı eklendi. Önceki tema anahtarları korundu.
## 15 Aralık 2026 · Tarama zemini
- Tam sayfa taramalarda açık renkli kâğıt ve koyu pigment ayrımı güncellendi. check_reader.cjs çizgili zemin testi ve okuyucu betiği v6 eklendi.
## 15 Aralık 2026 · Karanlık mod düzeltmesi
- PDF maskeleri fotoğraf olarak alınmıyor. Yalnız sayfa ölçeğindeki taramalarda ton dağılımı, doku ve iç içe alanlar inceleniyor. Renk geçişi kademeli. Düşük kâğıt oranlı tam sayfa görseller özgün bırakılıyor.
## 15 Aralık 2026 · İki okuma modu
- PDF palet seçimi kaldırıldı. Arayüz temaları korundu. Gömülü görüntü sınırları kaydediliyor. Yakın, hizalı fotoğraf parçaları birleştiriliyor.
## 15 Aralık 2026 · Fotoğraf sınırları
- Fotoğraf kenarları görüntülenen çözünürlükte bir kez inceleniyor. Okuma paleti sayfa çevresine de uygulanıyor.
## 14 Aralık 2026 · Özgün fotoğraflar
- Fotoğraflar için A seçildi. B kontrolleri kaldırıldı. Renk tablosu ayar değişene kadar yeniden kullanılıyor. Bölge taramasında piksel başına komşu dizisi oluşturulmuyor.
## 14 Aralık 2026 · Okuma görünümü
- Okuma paleti ve fotoğraf seçenekleri eklendi. Genel ters renk filtresi yerine görünür sayfalara ayrı renk katmanı uygulanıyor. Yeni koyu okuma tercihinde palet açık, önceki açıkça kapatılmış ayar korunur. Veritabanı değişmedi.
## 14 Aralık 2026 · Şifremi unuttum
- recovery.py ve bgui4_server.py ile süreli sıfırlama, Gmail gönderimi, oturum iptali ve PDF içerik kontrolü eklendi.
- templates/index.html, templates/recovery.html, static/css/account.css, static/js/account.js ve static/js/recovery.js ile hesap kurtarma arayüzü ve çıkış koruması eklendi.
- check_recovery.py ve check_reading.py ile yalıtılmış testler güncellendi.
## 12 Aralık 2026 · Kişisel okuma geçmişi
- bgui4_server.py ve static/js/app.js ile hesap bazlı kayıt, eski kayıt çakışma kontrolü ve oturum koruması eklendi.
- templates/index.html, templates/recent.html ve static/css/library.css ile devam kartı ve geçmiş eklendi.
- check_reading.py ile geçici SQLite testleri eklendi. Canlı veritabanı şeması değişmedi.
## 12 Aralık 2026 · Hesap ayarları ve yönetim
- bgui4_server.py içinde şifre ve e-posta değişimi, oturum iptali, yönetici listesi ve rol yönetimi eklendi. SQLite yedeklendi.
- templates/index.html, templates/settings.html, static/css/settings.css, static/js/settings.js ve static/js/themes.js ile temalı hesap ve yönetim sayfaları eklendi.
- check_accounts.py ile yalıtılmış sunucu testleri eklendi.
## 12 Aralık 2026 · Profil fotoğrafı
- static/js/avatar.js, static/css/library.css ve templates/index.html ile profil fotoğrafı düzenleme eklendi. bgui4_server.py kırpılmış piksellerden PNG oluşturur ve yalnızca oturum sahibi için sunar.
## 12 Aralık 2026 · PDF renkleri
- static/js/app.js, static/css/reader.css ve templates/index.html güncellendi. Eski otomatik filtre tercihi taşınmadı. Kapak her zaman filtresiz.
## Bgui5 · 12 Aralık 2026 · Okuyucu, yükleme ve profil
- static/css/reader.css ile okuyucu çevresi ve panelleri uygulama renklerine uyarlandı.
- bgui4_server.py, templates/index.html, static/js/app.js ve static/css/library.css içinde 1 GB PDF, ilerleme, kısmi okuma ve düzenlenebilir profil eklendi.
- SQLite yedeklendi. profiles.display_name ve profiles.bio işlem içinde eklendi. Önceki hesap alanları yedekle karşılaştırıldı.
## Bgui5 · 12 Aralık 2026 · Ortak kitaplık
- templates/index.html, static/css/library.css ve static/js/app.js ile tema uyumlu karşılama, menü, filtreler, liste/ızgara, bildirimler ve silme onayı eklendi.
- bgui4_server.py içinde ilk-admin terminal komutu ve üç kitap yönetimi işlemine rol ve CSRF kontrolü eklendi. Mevcut tek doğrulanmış hesap yedek alınarak yönetici yapıldı.
## Bgui5 · 12 Aralık 2026 · Tema seçimi
- templates/index.html üst çubuğuna tema seçici eklendi.
- static/js/themes.js ve static/css/themes.css ile altı renk paleti, buton çeşitleri ve tarayıcıda hesap bazlı saklama eklendi.
- PDF okuyucu, sunucu ve veritabanı değiştirilmedi.

## Bgui5 · 12 Aralık 2026
- templates/index.html ve yeni static/css/account.css ile kitap amblemi, uyarlanabilir üyelik penceresi ve kayıt adımları eklendi.
- static/js/account.js içinde adım odağı, adres değiştirme, geri sayım ve kapanışta form temizliği eklendi.
- static/service-worker.js sürümü v7 oldu. Kişiselleştirilmiş ana sayfa önbellekten çıkarıldı. Eski önbellek temizliği Bibliotheca ile sınırlandı.
- Dört proje belgesi eklendi. Sunucu, okuyucu, veritabanı ve SMTP yapılandırması değişmedi.

## Önceki Bgui5
Kullanıcının doğruladığı temel sürümde Gmail koduyla kayıt, kullanıcı adı veya e-posta ile giriş, çıkış ve dikey PDF okuyucu bulunuyor.
