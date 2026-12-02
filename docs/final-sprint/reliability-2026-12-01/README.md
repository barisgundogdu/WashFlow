# Kanıt dizini — 1 Aralık2026

`restart-result.json` ilk, hatayı yeniden üreten FAIL'dir; başarı kanıtı `restart-fixed-result.json` ve `restart-fixed-native.log` dosyalarıdır. seed doğrudan Flutter test komutuyla çalıştırıldı; sonucu `seed-native.log` içinde; wrapper JSON üretilmedi. Diğer `*-result.json` dosyaları gerçek çalıştırma exit code0 içerir. `network-mutations-minute` son başarılı fixture sürümüdür. Başarısız eski harness logları özel geçici klasörde korunur.

Screenshot'lar QA hesapları gösterir. Ham native/Flutter launcher logları VMdebugURI içerebildiği için tam kopyalanmadı; native loglar sadece test durumları ve güvenli LIVE_CAPTURE/LIVE_EXPIRY satırlarıdır. Hiçbir parola/key/access veya refresh token bu dizine taşınmaz. JSON integrity kanıtı sadece sayımlar/koruma sonucu içerir; kişisel kayıt içermez.

Launcher'ın gerçek tekrar-start kaydı aynı API/Flutter/Runner PID+başlangıç zamanını doğrular; private runtime600/700. `read-only-integrity.json` orijinal34 tablo/schema değişmezliğini, tüm clone legacy satırlarını ve schema11 catalog kontrollerini kapsar. SHA256 manifest yalnız bu yeni dizin dosyalarını kapsar.
