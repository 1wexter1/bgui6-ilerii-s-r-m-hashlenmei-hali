# Bibliotheca Bgui6 · Proje durumu

## Canlı yayın klasörü
Başlatma ve durdurma komutları, live.py, control.py, cloudflared.exe ve yayın sırasında oluşan Canli-Baglanti.txt artık canli klasöründedir. live.py ve bağlantı dosyasını özel tut.

## Geçici yayın dosyaları
Canli-Baslat.cmd ve Canli-Durdur.cmd canli klasöründe live.py ile çalışır. canli klasöründeki control.py ve cloudflared.exe gereklidir. Canli-Baglanti.txt geçici parola içerir, paylaşma. Yayını yalnız kullanıcı istediğinde başlat.

## 24 Aralık 2026 · Yedekleme ve kurtarma
Üç otomatik kopya doğrulandı. 24 Aralık manuel kopyası ayrı geçici klasöre geri yüklendi. 22 tablonun kayıt sayıları aynı. Üç PDF birebir eşleşti ve 745 sayfa düşük çözünürlükte çizildi. Üç sayfalık kitabın book_pages dizini boş, sayfa sayısı PDF üzerinden okunuyor. Yedek yerel diskte.

## 24 Aralık 2026 · Hesap ve oturum kontrolleri
Hesap ve cihaz testleri geçici SQLite ile geçti. Yerel HTTP korunur. Doğrudan HTTPS, yapılandırılmış HTTPS yayın alanı ve trycloudflare.com alt alanlarında Secure kullanılır. Gerçek tünelde doğrulama bekliyor. Manuel askıya alma davranışı değişmedi.

## 24 Aralık 2026 · SQLite sorguları
Ana sayfa ve okuma geçmişi aynı SQLite bağlantısını kullanıyor. Günlük sayfa sayıları mevcut anahtarla hesaplanıyor. Canlı şema ve kayıtlar değiştirilmedi. Geçici testte 30.000 sayfa kaydında yalnız istatistik sorgusunun 11 çalıştırmadaki ortanca süresi 11,177 ms düzeyinden 3,477 ms düzeyine indi.

## 24 Aralık 2026 · Kapak ve kitaplık performansı
300 örnek kitap ve 1280×950 Chrome testinde ilk ekran kapakları 300 istek ve 8.507.700 bayttan 10 istek ve 103.180 bayta indi. İkinci yüklemede 10 doğrulama ve sıfır görsel gövdesi aktarıldı. Son karta gerçek zamanlı kaydırma geçti. Tüm kartların HTML içeriği hâlâ ilk yanıtta gelir.

## 24 Aralık 2026 · Büyük PDF açılışı
16 MiB ve en az 20 sayfalık uygun PDF dosyaları için okuyucu isteğinde geçici kopya üretilir. Süreç başına 2 GiB sınır var. Disk veya dönüştürme sorunu halinde özgün dosya kullanılır. Yerel Chrome testinde 116 MiB dosyada ilk sayfaya kadarki 206 yanıtları 115,99 MiB yerine 1,91 MiB oldu. 1 GiB örneğinde ilk hazırlama dahil 16,53 sn ve 2,22 MiB ölçüldü. Zorla sonlandırmada geçici dosyalar kalabilir.

## 24 Aralık 2026 · Okuyucu performansı
Hızlı ve art arda uzak sayfa geçişlerinde son çizim için 65 ms beklenir. Tek atlama ve normal kaydırma hemen işlenir. Yüksek çözünürlükte ön yükleme mesafesi kısaltıldı. Chrome testinde 116 MiB PDF için tuval tepe tahmini 59,2 MiB düzeyinden 44,4 MiB düzeyine indi.

## 24 Aralık 2026 · Kesintide okuma kayıtları
Okuma süresi ve günlük sayfa kayıtları aynı hesap, tarayıcı ve site adresinde şifreli kuyruktan geri yüklenir. Chrome testinde başarısız istek simüle edildi ve yenileme sonrası geçici sunucuda toplam doğrulandı. Sunucu yeniden başlatılınca reading_intervals tablosu oluşturulur. Tam çevrimdışı PDF desteği yok.

## 2026-12-24 · Mobil kitaplık ve hesap ekranları
Kitaplık, C4, giriş, profil, istatistikler, hesap ve yönetim ekranlarında mobil düzen güncellendi. Geçici verilerle 320, 360, 390, 430, 700 ve 844 piksel Chrome denetimleri geçti. Fiziksel telefon testi bekliyor.

## 24 Aralık 2026 · Sayfa araçları ve mobil okuyucu
Görünüm panelinde 90° adımlı dönüş ve ilk sayfayı koruyan isteğe bağlı simetrik beyaz kenar kırpma var. Kitap kapanınca sıfırlanır. Sözlük / OCR penceresinde TDK araması ve giriş yapanlara açık Türkçe tek sayfa tanıma, sonuçta arama ve kopyalama bulunur. OCR metni kalıcı dizine eklenmez. Sunucuyu yeniden başlat. PyMuPDF OCR desteği ile tessdata/tur.traineddata gerekir. Mobil tarayıcı kontrolleri yapıldı, fiziksel telefon kontrolü bekliyor.

## 23 Aralık 2026 · Satır takip cetveli
Görünüm panelinde varsayılan kapalı satır takip cetveli var. Bant 32–160 px. Konum, yükseklik ve açık/kapalı tercihi tarayıcıda hesap veya misafir bazında kaydedilir. 1.000 sayfalık metinli ve 116 MiB görselli PDF ile Chrome testleri geçti. Geçici Chrome profil kilidi temizlendi. Fiziksel telefon ve elle sürükleme testi açık.

## 23 Aralık 2026 · Okuma istatistikleri ve hedefleri
Yan menüde üyelere özel Okuma istatistiklerim var. Görünür ve odaklı PDF için yaklaşık süre, 10 saniye görünen sayfalar, günlük hedefler, hafta ve ay toplamları ile yedi günlük grafik eklendi. Beş dakika hareketsizlikte durur. Bağlantı koparsa kayıp olabilir. backups/istatistik-oncesi-8fe17a2236/books.db doğrulandı. 20 tablo sayımı korundu. Geçici Chrome üyesinde 13 sn ve 1 sayfa doğrulandı. 116 MiB görselli PDF, boyut ve konum testi, hesap, arşiv, okuma, kitaplık, istatistik ve Node testleri geçti. Fiziksel telefon testi açık.

## 23 Aralık 2026 · Koleksiyonlar ve yazı boyutu
Kişisel koleksiyonlar, Tema içinde arayüz yazı boyutu (%90–130) ve Görünüm içinde PDF büyütme (%65–180) eklendi. Tercihler tarayıcı ve hesap bazında. Yedek backups/koleksiyon-oncesi-42ff86248f/books.db doğrulandı. 18 tablonun kayıt sayısı korundu. İki yeni tablo boş. Chrome kitaplık testi, hesap, arşiv, okuma, kitaplık ve Node testleri geçti. PDF.js CDN erişimi başarısız olduğu için gerçek PDF büyütme testi tekrarlanmalı.

## 20 Aralık 2026 · Okuyucu araçları
Görünüm panelindeki isteğe bağlı gizleme, üst iki sırayı üç saniye sonra kaldırır. Sayfaya dokunma, fareyi üste götürme ve Tab geri getirir. Tercih tarayıcıda hesap veya misafir kapsamında tutulur. Chrome ile geçici 1.000 sayfalık metinli ve 116 MiB görselli PDF testleri geçti. Arama, seçim, panel ve klavye denendi. check_reader, check_render_queue, check_search, check_queue, check_reading, check_library, check_archive ve check_shelf geçti. Fiziksel telefon testi açık.

## 20 Aralık 2026 · Kişisel okuma özeti
C4 Okuma özetim satırında konum ve yüzde, açıldığında ilk ve son konum kayıt tarihleri, yer imi, not ve vurgu sayıları var. Misafire kapalı. Eski ilk tarih bilinmiyor. backups/okuma-ozeti-oncesi-2c1a75d5af/books.db doğrulandı. 18 tablo sayımı, eski konumlar, tekrar geçiş ve bütünlük geçti. check_archive, check_reading, check_library, check_shelf, check_accounts, check_states ve check_queue geçti. Chrome 1280 ve 390 piksel pencerede denendi. Fiziksel telefon testi açık.

## 20 Aralık 2026 · C4 yayın bilgileri
C4 yayın bilgileri tamamlandı. Yönetici yükleme ve düzenleme ekranında yayınevi, yayın yılı, çevirmen, dil ve ISBN girebilir. Dosya boyutu otomatik. Geçiş yedeği backups/kitap-bilgileri-oncesi-bbc4ea140f/books.db. 18 tablo sayımı, önceki kitap alanları, ikinci geçiş ve SQLite bütünlüğü doğrulandı. check_library.py, check_reading.py, check_archive.py ve Chrome check_shelf.py geçti. Fiziksel telefon kontrolü açık.

## 20 Aralık 2026 · C4 kapak ışığı
C4 kapak ışığı tamamlandı. Kapak tarayıcıda 24 × 32 örnekle incelenir. Nötr kapakta tema rengi kullanılır, eksik kapakta ışık yoktur. check_shelf.py ile 1280 ve 390 piksel Chrome testleri, check_archive.py, check_library.py, check_reading.py ve check_states.cjs geçti. Fiziksel telefon ve gerçek kapaklarla görsel değerlendirme açık.

## 20 Aralık 2026 · Kart ilerlemesi ve kitaplık sıralaması
Kitaplık ve Favorilerim için kapak altında ince ilerleme çizgisi ve yüzde ile altı sıralama seçeneği eklendi. Varsayılan son eklenenler. Sıra bu tarayıcıda hesap bazında saklanır. Eski misafir konumlarının tarihi yoksa sonraki okumaya kadar son okunanlar sırası bilinmez. Şema değişmedi. backups/kart-oncesi-4f728dd5f4/books.db bütünlük ve 18 tablo sayımıyla doğrulandı. Geçici Chrome testinde 1280 ve 390 piksel pencere, iki üye, misafir, durum, favori, arama, sıra ve benzetilmiş geçmiş yenilemesi geçti. Fiziksel telefon ve PDF açıp kapatarak uçtan uca kontrol açık.

## 20 Aralık 2026 · Manuel hesap moderasyonu
Yönetici panelinde IP ve kullanıcı adıyla arama, giriş ve çıkış geçmişi, açık cihazlar, tekil ve toplu kapatma, 1 saat, 1 gün, 7 gün, 30 gün veya kalıcı askı ve askıyı kaldırma var. Yaptırımlar manuel. Süre dolduğunda yeniden giriş mümkün. Eski oturumların IP bilgisi yok. IP 30 gün sonra gizlenir ve sonraki hesap olayında temizlenir. Geçiş yedeği backups/moderasyon-oncesi-e05d557ff7/books.db doğrulandı. 17 tablo sayımı korundu. 9 Python ve 2 Node test grubu geçti. Gerçek tarayıcı ve telefon kontrolü açık. Puan ve yorum ertelendi.

## Güncel durum · Yeni sohbet için devir
**Önceki çalışma** — C4 ve Favorilerim ardından kişisel okuma durumları. Üye C4 içinde seçim yapar, Durum yok ile temizler. Kitaplık ve Favorilerim aynı durum filtresini kullanır. reading_states tablosu hesap ve kitap başına tek kayıt tutar. Eski konumlar korunur.

**Ertelendi** — Kişisel puanlama. Ölçek ve ortak ortalama kararı açık. Ardından koleksiyonlar ve istatistikler.

Geçiş öncesi backups/durum-oncesi-6b34821e71/books.db doğrulandı. 16 tablonun kayıt sayıları değişmedi. Yeni tablo boş. SQLite bütünlük kontrolü geçti. check_archive.py, check_library.py, check_reading.py, check_accounts.py, check_devices.py ve Node ile check_states, check_reader, check_render_queue, check_search, check_queue geçti. Yeni arayüz DOM benzetimiyle sınandı. Masaüstü tarayıcı ve telefon kontrolü açık.

### Nereden devam edilmeli?
- Etkin dizin `C:\Users\user\Desktop\python\biblo\bgui6`. Sunucu `bgui6_server.py`, veri kaynağı `database/books.db`. Önceki sürüm Bgui5 korunuyor.
- `index()` oturum sahibinin favorilerini kartlara aktarır. `book_details()` kitap ayrıntılarını ve kişisel seçimleri işler. `book_marks` yalnızca beğeni ve favori için kullanılır. `book_views` ayrıntı açılışlarını sayar. Okur sayısı `reading_progress` kayıtlarına dayanır. Bunlar okuma durumunu veya okuma süresini göstermez.
- `templates/archive.html`, `static/js/archive.js`, `static/css/archive.css` C4 ekranını oluşturur. `templates/index.html`, `static/js/app.js` ve `static/css/library.css` kitaplık, arama ve Favorilerim görünümünü yönetir. Son okunanlar C4'ü atlayarak okuyucuyu açar.
- Değişiklikten önce yeni SQLite yedeği al ve doğrula. `backups/C4-oncesi` daha eski bir kopyadır. Geçici SQLite ile `check_archive.py`, `check_library.py` ve `check_reading.py` kullan. `check_archive.py --live` yerel deneme kitaplığını başlatır.
- Açık kontroller arasında fiziksel telefon, gerçek bağlantı kesintisi, büyük gerçek PDF performansı ve güvenlik incelemesi var. Kritik güvenlik sorunlarına öncelik ver.

## Önceki geliştirme ve test kayıtları
Aşağıdaki notlar yazıldıkları sürümü anlatır. Eski görev sıraları ve test eksikleri için yukarıdaki özeti ve güncel yol haritasını esas al.

## Bgui6 · Favorilerim
Yan menüde hesaba özel Favorilerim filtresi mevcut. Geçici SQLite ve canlı masaüstü tarayıcıda ekleme, sayaç, yenileme, kategori, yazar araması, çıkarma ve kitaplığa dönüş test edildi.
## Bgui6 · C4 Arşiv
C4 tam sayfa ayrıntıları eklendi. Yedek backups/C4-oncesi altında. Geçici SQLite ile check_archive.py ve check_library.py geçti. Tarayıcıda kapak, başlık, beğeni, favori, yönetici formu ve ikinci sayfa doğrulandı. Fiziksel telefon testi yapılmadı.
## 17 Aralık 2026 · Kesintilerde eşitleme
- Yeni not ve vurgular ile üye konumu bağlantı kesilirse tarayıcıda AES-GCM ile saklanır. Uygulama açıkken yeniden deneme yapılır. Aynı hesapla yeniden açıldığında kuyruk yüklenir. Misafirler oturumlarına bağlıdır. Web Crypto veya depolama kullanılamıyorsa bekleyen kayıtlar yalnızca sekmede kalır.
- Geçiş yedeği database/bgui6-esitleme-oncesi-844a3b9bd32f4e258bdb276dc43bb3ce.db. SQLite bütünlüğü ve mevcut 12 tablonun sayıları kontrol edildi. Tekrarlı istek, hesap ayrımı, sürüm, depolama ve kesinti benzetimleri geçti. Gerçek tarayıcıda bağlantı kesme testi bekliyor.
- Kayıt sorgusunun eksik şifre özeti parametresi düzeltildi. check_registration.py geçti.
## 17 Aralık 2026 · Hesap hareketleri ve deneme kitaplığı
- Hesap hareketlerinde bağlantı IP’si ve tarayıcı etiketi tutuluyor. Yönetim panelinde 30 gün içindeki en yeni 100 olay listeleniyor. Eski kayıtlar yeni olayda temizlenir. Önceki olaylar geriye dönük eklenmez.
- Geçiş yedeği database/bgui6-gunluk-oncesi-daf1632ad2c848fbb90d965a64b2dc63.db. 11 tablonun kayıt sayıları ve SQLite bütünlüğü doğrulandı.
- deneme.py yalnızca 127.0.0.1:5001 üzerinde geçici kitaplık sağlar. İki geçici hesabın parolaları başlangıçta terminale yazılır. Gerçek posta gönderilmez. Normal sunucuda şifre özetleri korunur.
- Flask denetimleri ve klavye benzetimi geçti. Fiziksel Türkçe klavye ve canlı arayüz testi bekliyor.
## 16 Aralık 2026 · Aktif oturumlar
- Hesap ayarları aktif oturumları gösterir. Cihaz adı tarayıcıdan tahmin edilir. IP ve konum saklanmaz. Son etkinlik hesap kontrolünde en fazla dakikada bir güncellenir. Oturum süresi 30 gündür. Güncellemeden önceki oturumlar yeniden giriş gerektirir.
- Bgui6 geçiş yedeği database/bgui6-oturum-oncesi-e7c854c5a0de4fd1832aec01891acb1f.db. SQLite bütünlüğü ve 10 tablonun kayıt sayıları doğrulandı. Tekrar geçiş yeni yedek üretmedi.
- Geçici Flask istemcileriyle cihazlar, hesaplar, kayıt, okuma, kitaplık, kurtarma ve yedekleme testleri geçti. Ayarlar sayfası HTML çıktısı denetlendi. Gerçek telefon ve masaüstü tarayıcıda görsel test bekliyor.
## 16 Aralık 2026 · Büyük PDF ve güvenlik
- 1.073.741.824 bayt sentetik PDF, 1.000 sayfa. Flask test istemcisiyle yükleme 48,5 sn (200), bir bayt fazlası 413. Tarayıcıda ilk sayfa 41,286 sn, o ana kadar 1.001 kısmi yanıt. Hızlı geçiş, yakınlaştırma, konum, kapanış geçti. En fazla 6 tuval ve 17,3 MiB tahmini piksel verisi.
- Windows sistem RAM örnekleri açılış civarı yaklaşık 9.018 MiB, tepe 10.429 MiB, kapandıktan yaklaşık 5 sn sonra 9.155 MiB. Flask test süreci 67–83 MiB. Tek sekme RAM ölçümü değildir.
- İkinci tarayıcı oturumu zaman aşımına uğradı. Node ile aynı PDF.js sürümünde yerel aralık okuyucusu üzerinden ilk sayfa çizim komutları için toplu sayfa sözlükleri 3 MiB, dağınık sözlükler 1.001 MiB istedi. Orijinal kitaplar dönüştürülmedi.
- Kayıt, hesap, okuma, kitap yönetimi, kurtarma, yedekleme, renk, çizim kuyruğu ve arama testleri geçti. PDF.js 3.11.174 için Mozilla GHSA-wgrm-67xf-hhpq geçici önlemi etkin. Güncel sürüme geçiş ve tam güvenlik değerlendirmesi açık.
## 16 Aralık 2026 · Yedek izinleri
- 16 Aralık yedeği doğrulandı. Windows kullanıcı izinleri ve geçici klasöre geri yükleme kontrol edildi. VS Code oturumu ayrıca denenmedi.
## 16 Aralık 2026 · Okuyucu performansı
- 1.000 sayfalık iki geçici PDF ile tarayıcı testi geçti. Metinli kitapta en fazla 6 tuval, 116 MiB görselli kitapta 5 tuval gözlendi. İkisinde de örneklenen piksel alanı en çok 59,2 MiB idi. Toplam RAM ölçülmedi. Büyük belgede 116 kısmi yanıt alındı, ağ tasarrufu kanıtlanmadı.
- 10.000 sayfalık kuyruk benzetimi, check_reader.cjs, check_search.cjs, check_library.py ve check_reading.py geçti. Sonraki adım yüksek boyutlu belgelerde aktarım ve bellek ölçümü.
## 16 Aralık 2026 · Bgui6 yedekleme
- python bgui6_server.py ile açılışta ve gün değişiminden sonraki ilk saatlik kontrolde yerel yedek alınır. Son üç otomatik kopya tutulur. Hatalar terminale yazılır. Sunucu kapalıyken çalışmaz. Her kopya için tam kitaplık boyutunda boş alan gerekir.
- Örnek kurtarma komutu: python backup.py backups/otomatik-2026-12-16 ../kurtarma-deneme-01
- Hedef yeni olmalı. Bu işlem uygulamayı değiştirmez. Yedekler şifresizdir. Tarayıcıya özgü veriler, .env ve .flask_secret_key dahil değildir.
- Üç PDF ve SQLite geçici klasöre geri yüklendi. SHA-256, SQLite bütünlüğü ve ilk sayfa çizimleri doğrulandı. Yedi test grubu geçti. Gün geçişi canlı izlenmedi.
## 15 Aralık 2026 · Bgui6
- Bgui6 aktif. Giriş noktası bgui6_server.py. Notu düzenleme ve yer imine ad verme eklendi. Hesapların yer imi adları SQLite içinde, misafirlerinki tarayıcıda saklanır. Bgui6 yedeği database/bgui6-yer-imi-oncesi-f900fc4fc6104ef19c51ff3b5c60f98f.db. Geçiş, bütünlük ve kayıt sayıları doğrulandı. Altı otomatik test grubu geçti. Geçici misafir oturumuyla tarayıcıda iki düzenleme denendi. Sırada büyük PDF performansı ve mobil testler var.
## 15 Aralık 2026 · Not araması ve güvenlik
- Notlar sekmesinde büyüteç, not ve alıntı araması, tür filtresi ve sonuç sayacı var. Canlı testte geçici SQLite ve örnek misafir kayıtlarıyla Türkçe arama, tür seçimi, boş sonuç ve sayfaya atlama doğrulandı. check_library.py, check_reading.py, check_accounts.py, check_recovery.py, check_reader.cjs ve check_search.cjs geçti. Sırada not düzenleme, yer imi yönetimi ve kalan güvenlik incelemesi var.
## 15 Aralık 2026 · Kitap içi arama
- Kitap içi arama eklendi. Geçici SQLite ve beş sayfalık test belgesinde canlı tarayıcıyla sekiz sonuç, ilk ve son eşleşme, metinsiz sayfa sayacı ve Görünüm paneli kontrol edildi. check_reader.cjs, check_search.cjs ve check_reading.py geçti. Büyük PDF arama performansı henüz ölçülmedi. Sırada kalan güvenlik kontrolleri var.
## 15 Aralık 2026 · Ortak paletler
- 15 ortak palet ve okuyucuda ayrıca Klasik Siyah var. İlk okuma paleti Yumuşak Grafit. Kontrast %80 iken önizleme renkleri kullanılır. Node renk testleri, benzetimli seçim ve yeniden açılış geçti. Yeni arayüz canlı tarayıcıda sınanmadı.
## 15 Aralık 2026 · Tarama zemini
- Canlı yerel test sayfasında PDF.js 3.11.174 ve gerçek reading-style.js ile 3 PDF, 9 sayfa, %75/100/150/200 sınandı. 69. sayfanın metin örneğinde turuncu piksel oranı %64’ten %0–2’ye indi. 36, 40, 69 ve 80. sayfalarda seçili fotoğraf örnekleri aynı kaldı. Oturumlu Flask arayüzü bu testin dışında.
## 15 Aralık 2026 · Karanlık mod düzeltmesi
- Karanlık görünümde tarama ve gömülü görsel ayrıldı. Üç PDF’den 51 görüntüyle benzetimli tuval testi, seçili fotoğraf ve başlık denetimleri geçti. Canlı PDF.js ve uç tarama örnekleri ayrıca sınanmalı.
## 15 Aralık 2026 · İki okuma modu
- Önceki palet kararının yerini iki mod aldı. 36. sayfa yedi genişlikte bölge testinden geçti. Özgün fotoğraf, siyah zemin ve aydınlık geçişi benzetimli tuvalde sınandı. Canlı PDF.js ve farklı taramalar doğrulanmalı.
## 15 Aralık 2026 · Fotoğraf sınırları
- 36. sayfa örneğinde dört bölge ve yapay kenar testi geçti. Farklı taramalar ve canlı tarayıcı kontrolü bekliyor.
## 14 Aralık 2026 · Özgün fotoğraflar
- A görünümü kalıcı. Eski B ayarları yok sayılır, palet ve metin parlaklığı korunur. 36. sayfa verisiyle benzetimli tuvalde dört bölgenin tüm pikselleri, eski tercih, paletler, kapak ve katmanın kaldırılması sınandı. Canlı okuyucu testi bekliyor.
## 14 Aralık 2026 · Okuma görünümü
- Okuyucu ayarlarında arayüzle eşleşen veya bağımsız dokuz palet, özgün fotoğraf ve metin parlaklığı ayarı var. Yeni tercihler tarayıcıda hesap bazında saklanır. Taramalarda yoğun blok tespiti yaklaşık sonuç verir. JS sözdizimi ve 36. sayfa pikselleriyle benzetimli tuval testi geçti. Tarayıcı denemesi zaman aşımına uğradı. Sırada gerçek okuyucuda seçim, vurgu, notlar, yakınlaştırma ve farklı taramalarda kontrol var.
PDF renk filtresi artık varsayılan olarak kapalıdır. İlk sayfa filtresiz kalır. Yeni tercih tarayıcıda hesap başına saklanır. Gerçek kapakla tarayıcı karşılaştırması bekliyor.
## 14 Aralık 2026 · Hesap kurtarma
Giriş ekranında Şifremi unuttum bağlantısı mevcut. Varsayılan adres http://127.0.0.1:5000 olduğundan e-posta bağlantısı sunucunun çalıştığı bilgisayardan açılır. Dış yayına geçilirse PUBLIC_BASE_URL güvenilen HTTPS kök adresi olarak yapılandırılmalı.
Bağlantı 15 dakika ve tek kullanımlık. Yeni bağlantı eski bağlantıyı geçersiz kılar. Başarı tüm eski oturumları ve bekleyen e-posta değişimini iptal eder. password_resets tablosu eklendi. Yedek database/sifirlama-oncesi-baf8b20a37e24497b3b83a979ddd3548.db.
Geçici veritabanı ve sahte SMTP ile sunucu testleri geçti. Gerçek e-posta ve fiziksel cihaz kontrolü bekliyor.
## Önceki güncellemeler
Aşama 4 tamamlandı. Giriş yapanlar için reading_progress ve bookmarks kullanılıyor. Hesaba bağlı annotations korundu. Son kitap, sayfa, yüzde ve her kitabın son okunma tarihi ana sayfada. Güncel konum, yer imleri ve notlar kitap açıldığında yüklenir. Eşzamanlı eski yazmalar 409 döndürür. Önceki tarayıcı kayıtları değişmedi ve hesaplara atanmadı. Misafir konum ve yer imleri bu tarayıcıda ayrı tutuluyor.
check_reading.py ve check_accounts.py geçti. Geçici PDF ile tarayıcıda 3. sayfadan 4. sayfaya geçiş, yer imi ekleme, %67 ilerleme ve yeniden açılış doğrulandı. İki fiziksel cihaz denenmedi.
/hesap ve /yonetim eklendi. Şifre ve doğrulamalı e-posta değişimi diğer oturumları, rol değişimi hedefin tüm oturumlarını kapatır. profiles.session_version ve email_changes geçişi öncesi yedek database/hesap-oncesi-c2b2478657af490dacc57d89a0b9649d.db oluşturuldu.
check_accounts.py geçici veritabanında geçti. Tarayıcıda örnek sayfalarda şifre alanları, kullanıcı arama ve rol onay formu denendi. Gerçek SMTP ile adres değişikliği ve fiziksel telefon henüz denenmedi.
Profil fotoğrafı kırpma, büyütme, değiştirme ve kaldırma eklendi. profiles.avatar_png sütunu için yedek database/fotograf-oncesi-da7743c59fb64da19dc0b56bd6579488.db. Sunucuda iki hesapla test edildi. Gerçek tarayıcıda dokunmatik ve masaüstü kırpma testi bekliyor.
Okuyucu çerçevesi altı temadan renk alıyor. Açık okuma modu açık tonları kullanıyor. PDF yükleme sınırı 1.073.741.824 bayt. Aktarım yüzdesi ve işleme durumu ayrı gösteriliyor. Tam sınır, 52 MB ve sınır artı bir bayt denemeleri geçici SQLite üzerinde tek sayfalı sentetik PDF ile yapıldı. HTTP 206 ve metin indeksleme doğrulandı. Büyük taramalar ve gerçek tarayıcı kontrolü bekliyor.
Profil penceresi üst çubuktaki baş harf üzerinden açılır. Görünen ad ve biyografi profiles tablosuna eklendi. Yedek database/profil-oncesi-4bbb38c186ef4617aadbe3c4b80e229a.db. İki hesap ve yetki testleri geçti. Şifre ve e-posta değişimi hesap ayarlarında.
## Arayüz temaları
Üst çubukta Tema düğmesi bulunuyor. Dar ekranlarda palet simgesi görünür. Varsayılan Saray. Gece Mavisi, Bordo Mürekkep, Grafit, Siyah Krom ve Açık Beton seçilebilir.
Tercihler bu tarayıcıda hesap numarası veya misafir anahtarıyla tutulur. Cihazlar arası eşitleme yok. Okuyucu teması bağımsız.
Ayrı Flask kopyasında misafir ve iki örnek profil ile HTML ve statik dosya testleri geçti. Benzetilmiş tarayıcı nesneleriyle altı seçimin yeniden yüklenmesi ve farklı hesaplar sınandı. Görsel tarayıcı testi bekliyor.

Klasör bgui6, giriş noktası bgui6_server.py. requirements.txt boş. Kurulu ortamı koru.
Kullanıcının daha önce çalıştığını bildirdiği özellikler PDF yönetimi, kapaklar, arama ve filtreler, dikey okuyucu, notlar, seçim, yer imleri, temalar ve Gmail doğrulamalı üyelik.
## Bu oturum
Dört üyelik ekranı yenilendi. Okuyucuda alt %18 çizgi, 10 renk ve varsayılan #EF4444 zaten var.
Ayrı SQLite ve taklit e-posta gönderimiyle Flask testleri geçti. 6 hane, 59/60 saniye, 299/300 saniye, beş yanlış deneme sonrası engel, kodun tekrar kullanılamaması, kayıt, adla ve e-postayla giriş ve çıkış sınandı.
Gerçek Gmail, canlı veriler, PDF ve telefon denenmedi. Edge arayüz testi henüz doğrulanmadı. Service Worker kaydı /static/ kapsamındadır. Kişisel ana sayfanın kurulum sırasında saklanması kaldırıldı.
## İlk yönetici ve kitap yönetimi · Tarihçe
Ana sayfa, menü, kartlar, bildirimler, silme onayı ve ızgara/liste seçimi yenilendi. İlk doğrulanmış hesap, kullanıcının onayıyla yerel ilk-admin komutuyla yönetici oldu. database/ilk-admin-oncesi-78c8c641f5ad415086e0d9a6ed7ee722.db atama öncesi yedektir. Şema değişmedi.
Yükleme, düzenleme ve silme yalnızca yöneticiye açık. Bu üç formda CSRF kontrolü var. Ayrı SQLite ve örnek PDF ile üyelerin ve misafirlerin engellenmesi, yönetici işlemleri, yetki geri alındığında erişimin kesilmesi ve ikinci ilk-admin denemesinin reddi sınandı.
Güvenlik incelemesinin kalan maddeleri yol haritasında izleniyor.
