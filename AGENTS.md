# Bibliotheca geliştirme kuralları

## Canlı yayın klasörü
Başlatma ve durdurma komutları, live.py, control.py, cloudflared.exe ve yayın sırasında oluşan Canli-Baglanti.txt artık canli klasöründedir. live.py ve bağlantı dosyasını özel tut.

## Geçici yayın dosyaları
Canli-Baslat.cmd ve Canli-Durdur.cmd canli klasöründe live.py ile çalışır. canli klasöründeki control.py ve cloudflared.exe gereklidir. Canli-Baglanti.txt geçici parola içerir, paylaşma. Yayını yalnız kullanıcı istediğinde başlat.

## 24 Aralık 2026 · Yedekleme ve kurtarma
Yedek değişikliklerini check_backup.py ile dene. Manuel yedekler otomatik temizliğe girmez. Yalnız yeni klasöre geri yükle. Yedek klasörünü veya özel dosyaları paylaşma.

## 24 Aralık 2026 · Hesap ve oturum kontrolleri
Oturum değişikliklerinde check_session_policy.py, check_devices.py, check_accounts.py, check_moderation.py, check_audit.py, check_registration.py ve check_recovery.py çalıştır. Kaynak denetimi mevcut CSRF kontrollerini tamamlar. Yerel HTTP ve HTTPS tünel ayrımını koru.

## 24 Aralık 2026 · SQLite sorguları
İstatistik sorgusu değiştiğinde check_db_performance.py ve check_statistics.py ile geçici SQLite üzerinde sonuçları karşılaştır. Süreler donanıma göre değişir.

## 24 Aralık 2026 · Kapak ve kitaplık performansı
Kapak değişikliklerinde check_covers.py, check_shelf.py, check_mobile.py ve check_archive.py çalıştır. C4 görseli ile kart görselini ayır. Koşullu istekleri PDF değişimi ve silinmesi açısından denetle.

## 24 Aralık 2026 · Büyük PDF açılışı
Büyük PDF deneylerinde check_reader_cache.py ve check_performance.py normal ve --buyuk kiplerini çalıştır. --open ilk sayfada bitirir, --member geçici üye oturumu açar. Asıl PDF yolunu, indirilen dosyayı ve sayfa numaralarını koru. Parçalı yanıt toplamı ağdaki tüm trafik değildir.

## 24 Aralık 2026 · Okuyucu performansı
Okuyucu performansı için check_render_queue.cjs, check_reader.cjs ve geçici Chrome ile check_performance.py normal ve --buyuk kiplerini çalıştır. Tuval bellek tahminini toplam RAM, renk işlem süresini toplam işlemci kullanımı olarak yorumlama.

## 24 Aralık 2026 · Kesintide okuma kayıtları
Okuma süresi ve sayfa kayıtlarını hesap kuyruğundan gönder. Gecikmiş aralıkların birleşimi, tekrar gönderim ve hesap ayrımı için check_statistics.py, node check_statistics.cjs ve node check_queue.cjs çalıştır.

## 2026-12-24 · Mobil kitaplık ve hesap ekranları
Mobil görünüm değişikliklerinde check_mobile.py ve check_shelf.py çalıştır. Chrome ölçümleri fiziksel cihaz kontrolünün yerini tutmaz.

## 24 Aralık 2026 · Sayfa araçları ve mobil okuyucu
Döndürme ve kırpma yalnız görünümü etkiler. Tuval, metin ve vurgu birlikte dönüşür. Vurgu koordinatlarını özgün sayfaya geri çevir. OCR yalnız oturumlu kullanıcının istediği sayfada yerel çalışır. check_ocr.py, check_shelf.py ve iki check_performance.py kipini çalıştır.

## 23 Aralık 2026 · Satır takip cetveli
Satır cetvelini PDF metin ve vurgu katmanlarından ayrı tut. Yalnız tutamaç işaretçi olaylarını alır. check_performance.py ve --buyuk ile araç gizleme, klavye konumu ve seçim denetimini koru.

## 23 Aralık 2026 · Okuma istatistikleri ve hedefleri
Süre ve hedefler için check_statistics.py ve node check_statistics.cjs çalıştır. Eski konumlardan süre ve sayfa sayısı üretme. Sunucunun yerel gününü ve hesap ayrımını koru. Aynı sayfa günde bir kez, çakışan süre bir kez sayılır.

## 23 Aralık 2026 · Koleksiyonlar ve yazı boyutu
Koleksiyon sahipliğini sunucuda oturum üzerinden denetle. Koleksiyon silmek kitap silmemeli. Arayüz ölçeğini PDF metin katmanına uygulama. check_archive.py, check_shelf.py, node check_sizes.cjs çalıştır.

## 20 Aralık 2026 · Okuyucu araçları
Okuyucunun otomatik gizleme tercihi varsayılan kapalıdır. Eşitleme uyarılarını görünür tut. static/js/reader-tools.js değişikliklerinde check_performance.py ve --buyuk sürümünü ayrı geçici Chrome profiliyle, check_reader.cjs ve check_render_queue.cjs ile dene.

## 20 Aralık 2026 · Kişisel okuma özeti
C4 okuma özeti yalnızca güncel hesap ve kitap için üretilir. İlk konumun kayıt tarihi first_read_at eski kayıtlarda NULL kalır. C4 açılışını okuma sayma. check_reading.py, check_archive.py ve check_shelf.py çalıştır.

## 20 Aralık 2026 · C4 yayın bilgileri
Yayın bilgilerini BOOK_FIELDS ile tanımla. Eksik form alanları mevcut değerleri korur, boş gönderilenler temizlenir. Dosya boyutunu PDF üzerinden al. check_library.py, check_archive.py ve check_shelf.py çalıştır.

## 20 Aralık 2026 · C4 kapak ışığı
C4 ışığını .archiveFrame zemininde tut. Özgün kapak piksellerini koru. check_archive.py ve check_shelf.py ile renk geçişini, gri ve eksik kapakları dene.

## 20 Aralık 2026 · Kart ilerlemesi ve kitaplık sıralaması
Kartları sıralarken mevcut DOM düğümlerini ve C4 bağlantılarını koru. Kart yüzdesi son sayfa konumudur. Üyeler için hesap geçmişini, misafirler için yalnız bu tarayıcıdaki misafir verisini kullan. check_shelf.py, check_archive.py, check_reading.py ve node check_states.cjs çalıştır.

## 20 Aralık 2026 · Manuel hesap moderasyonu
Moderasyon işlemlerinde güncel yönetici rolü, geçerli cihaz, CSRF, yönetici şifresi ve hedef hesap doğrulamasını koru. Kendi hesabına yaptırım uygulama. IP için yalnız request.remote_addr kullan. check_moderation.py, check_audit.py, check_devices.py ve check_accounts.py çalıştır. Puan ve yorum kullanıcının isteğiyle ertelendi.

## Yeni sohbet başlangıcı · Bgui6
- Çalışma alanının adı “kitap uygulaması” olsa da etkin kaynak dizini `C:\Users\user\Desktop\python\biblo\bgui6`. Bu dizindeki `bgui6_server.py` ve güncel kaynakları esas al. Bgui5'i değiştirme.
- Önce bu dosyayı, PROJECT_STATUS.md, ROADMAP.md ve CHANGELOG.md belgelerini oku. Görev sırasını ROADMAP.md başından al. Kişisel puanlama ertelendi. Okuma durumları yalnızca elle değiştirilir. reading_states için check_archive.py, check_reading.py ve node check_states.cjs çalıştır.
- C4 Arşiv'in düz kapaklı tasarımını, Favorilerim filtresini, mevcut okuma ayarlarını ve doğrudan devam kısayolunu koru. Yeni kişisel verileri oturumdaki hesaba bağla. Okuma konumu, beğeni ve favori ayrı kavramlardır.
- Geçici internet paylaşımı ayrı sohbette ele alınacak. Bu çalışma için tünel açma veya uygulamayı yayımlama.

## Bgui6 · Favorilerim
Favori filtresinde check_archive.py ile üye ve misafir ayrımını denetle. Favoriler book_marks tablosundaki saved kayıtlarını kullanır.
## Bgui6 · C4 Arşiv
C4 değişikliklerinde check_archive.py çalıştır. --live geçici kitaplık açar. Okuma geçmişi doğrudan okuyucuya gitmeli.
## 17 Aralık 2026 · Kesintilerde eşitleme
- Eşitlemede node check_queue.cjs ve Python check_reading.py çalıştır. Bekleyen verileri hesap veya misafir kapsamından çıkarma. Sunucuda yinelenen kayıtları ve eski konumları denetle. Yerel depolama kapalıyken kullanıcıyı uyar.
## 17 Aralık 2026 · Hesap hareketleri ve deneme kitaplığı
- Hesap hareketlerine parola, oturum anahtarı veya doğrulama kodu yazma. Gerçek hesaplardan ayrı denemeler için deneme.py kullan. check_audit.py ve node check_input.cjs çalıştır.
## 16 Aralık 2026 · Aktif oturumlar
- Oturumlu testlerde gerçek giriş veya geçici SQLite ile start_device kullan. Elle profile_id atamak yeterli değildir. check_devices.py ve check_accounts.py çalıştır. Ham oturum anahtarını veritabanına veya ekrana yazma.
## 16 Aralık 2026 · Büyük PDF ve güvenlik
- Büyük PDF denemelerini geçici klasörde check_gib_upload.py ve check_performance.py --gib ile yap. --toplu seçeneği sayfa sözlüklerini başa alır. Sistem belleği ile tek sekme kullanımını ayır. Kayıt kontrollerinde check_registration.py kullan. PDF.js sürüm geçişinde isEvalSupported kapalı kalsın.
## 16 Aralık 2026 · Yedek izinleri
- Windows yedekleme ve kurtarma işlemlerinde üst klasör izinlerini koru. Yalnız özel klasörlerde çalış.
## 16 Aralık 2026 · Okuyucu performansı
- Okuyucu değişikliklerinde node check_render_queue.cjs çalıştır. python check_performance.py --buyuk ile geçici kitaplık açıp terminaldeki yerel adresi masaüstü tarayıcısında ziyaret et. Tuval boyutundan hesaplanan tahmini belleği toplam RAM olarak raporlama.
## 16 Aralık 2026 · Bgui6 yedekleme
- Otomatik yedekler backups altında özel veridir. Yedekleme değişikliklerinde check_backup.py çalıştır. Kurtarmayı yalnızca yeni klasörde dene. Canlı verilerin üzerine yazma.
- Yalnız bgui6 klasöründe çalış. Bgui5 korunan önceki sürümdür. Sunucu ve Python testleri bgui6_server.py kullanır. Yer imi adları için geçiş öncesinde SQLite yedeğini doğrula.
- Okuma ekranının genel tasarımını koru. Not araması yalnızca etkin kitaba ait yetkili kayıtları süzmeli. Yükleme ve oturum değişikliklerinde geçici verilerle check_library.py çalıştır.
- Kitap aramasında node check_search.cjs çalıştır. Geçici arama işaretini kişisel vurgulardan ayrı tut.
- Temaları static/js/themes.js içinde tanımla. PDF için bağımsız seçim, isteğe bağlı eşleştirme ve özgün görünümü koru.
- Tarama dokusu değişikliklerinde açık çizgili renkli zemin, doygun ayraç ve özgün fotoğraf örneklerini birkaç yakınlaştırmada kontrol et.
- Okuyucu değişikliklerinde node check_reader.cjs çalıştır. Taramaları ve metin tabanlı PDF’leri ayrı dene. Sayfa veya kitap kimliğine özgü istisna ekleme.
- Yumuşak Grafit başlangıç paletidir. Kapak ve fotoğrafları koru.
- Fotoğraf sınırlarında kâğıt payını ayırırken fotoğrafın içindeki beyazları koru.
- Karanlık modda algılanan fotoğrafları %100 parlaklıkla, çerçevesiz ve doğrudan özgün tuvalden göster.
- Okuyucunun özgün tuvalini değiştirme. Karanlık görünümü static/js/reading-style.js ile uygula. İlk sayfa ve aydınlık mod özgün kalsın. Yeni arayüz temasını themes.js içine ekle.
- Şifre sıfırlama bağlantısını yalnızca PUBLIC_BASE_URL üzerinden oluştur. Ham anahtarı günlüklerde ve SQLite içinde tutma. check_recovery.py gerçek e-posta göndermeden geçici SQLite ile çalışır. Değişikliklerde tekrar kullanım ve süre sınırlarını doğrula.
- Okuma isteklerinde oturum belirtecini ve hesap sahipliğini koru. Konum kayıtlarında güncel sürümü gönder. Eski, hesapsız tarayıcı kayıtlarını otomatik içe aktarma. check_reading.py ve check_accounts.py testlerini ayrı veritabanlarında çalıştır.
- Hassas hesap işlemlerinde oturum sürümünü, CSRF değerini ve gerekiyorsa mevcut şifreyi kontrol et. Rol değişikliği için güncel yönetici yetkisi zorunlu. Kayıt kodlarını e-posta değişiminde kullanma. check_accounts.py yalnızca geçici veritabanında ve sahte göndericiyle çalışmalıdır.
- Profil fotoğrafı yalnızca oturum sahibine sunulur. Kaynak fotoğrafı göndermeden kırpılmış 256 × 256 RGB verisini kullan ve hesap izolasyonunu koru.
- Varsayılan okuma modu karanlık. Aydınlık tercihini koru.
- PDF çevresi seçili paleti izler. Sayfa filtresi ve vurgu renklerini arayüz paletinden bağımsız koru.
- PDF sınırının kaynağı bgui6_server.py içindeki PDF_LIMIT değeridir. Yönetici yükleme formunda tam 1 GiB kabul edilmeli. Form ek yükü için ayrı pay bırak. Profil alanlarını yalnızca oturumdaki hesap üzerinden güncelle.
- İlk yönetici terminalden atandı. Kitap yazma işlemlerinde sunucuda güncel yönetici rolünü ve CSRF belirtecini doğrula. Yedekleri ve SQLite dosyalarını paylaşma veya Git'e ekleme.
- Bgui6 klasöründe çalış. Yeni renk seçeneklerini static/js/themes.js içindeki palettes listesine benzersiz ve kalıcı anahtarla ekle. Arayüz renkleri için static/css/themes.css değişkenlerini kullan. PDF okuyucu tercihlerini ayrı tut.
- Kullanıcıyla ve arayüzde Türkçe kullan. Önce PROJECT_STATUS.md ve ilgili kaynakları oku.
- Bgui6 bu klasörde bgui6_server.py ile çalışır. Flask, SQLite, PyMuPDF, PDF.js ve Vanilla JS yapısını koru. Yeni bağımlılıkları gerekçelendir.
- Adım adım ilerle. Büyük mimari değişiklikler ve veri kaybı riski için önceden onay al. Veritabanını önce yedekle ve güvenli geçiş kullan. Eski misafir verilerini kimseye atama.
- .env ve .flask_secret_key içeriğini gösterme, Git'e ekleme. SMTP kurulumunu koru. Testlerde sentetik veri ve ayrı SQLite kullan.
- Okuyucuda tek sütun, dikey kaydırma, kalıcı küçük resim paneli olmaması, koyu/açık ve özgün görünüm tercihlerini koru. Seçim, not, ince vurgu, on renk ve varsayılan kırmızı için gerileme kontrolü yap.
- Yetki ve veri sahipliğini sunucuda denetle. Kritik güvenlik bulgularını hemen ele al.
- Önemli değişikliklerden sonra dört proje belgesini gözden geçir ve güncelle. Dosyaları, test kapsamını ve eksikleri bildir.
