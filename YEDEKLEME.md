# Bibliotheca yedekleme

Yedek-Al.cmd dosyasına çift tıkla. Başarı mesajını bekle. Yeni kopya backups altında manuel- ile başlayan klasördedir. Bu klasörler otomatik silinmez. Boş disk alanını izle.

bgui6_server.py doğrudan çalışırken aynı günün ilk kontrolünde otomatik kopya alınır. Normal koşullarda son üç geçerli günlük kopya tutulur. Uygulama kapalıyken yedek alınmaz.

Kopya database/books.db, kayıtlı PDF dosyaları ve doğrulama listesini içerir. Kaynak kodu, .env, sunucu anahtarı ve henüz eşitlenmemiş tarayıcı kayıtları dahil değildir. Kopya şifreli değildir. Özel tut ve disk arızasına karşı ayrı, şifreli bir diskte ikinci kopya sakla.

## Kurtarma denemesi

Proje klasöründe aşağıdaki örnekte YEDEK_ADI yerine tam klasör adını yaz. KurtarmaDeneme önceden var olmamalı.

 python backup.py --kontrol "backups/YEDEK_ADI"

 python backup.py "backups/YEDEK_ADI" "KurtarmaDeneme"

Bu işlem yalnızca ayrı bir veri kopyası oluşturur. Çalışan kitaplığın dosyalarını değiştirmez. Geri yüklenen veriler eski hesap ve oturum bilgileri içerebilir. Yayına almadan önce oturumları iptal et ve yetkileri kontrol et.
