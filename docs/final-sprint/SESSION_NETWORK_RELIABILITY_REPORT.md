# Oturum ve ağ güvenilirliği — 1 Aralık 2026

Baz: `feature/phase10-ui-ux`, `983c56f06ab8ba62f5cc1874ab9913a4a7a5b177`. Issue #27; ilgili #2, #7, #11. Bu rapor önceki beş QA raporuna ektir; eski kanıtlar değiştirilmedi. Dal: `codex/session-network-reliability`; merge/deploy yapılmadı.

## Ortam ve koruma

Bütün kimlik doğrulama, refresh, rezervasyon ve finans yazmaları yalnız `washflow_qa_20261201_852be3ad4d`, `127.0.0.1:55439`, `washflow-final-sprint-tests` üzerinde. Gerçek socket proxy `127.0.0.1:5200` → mevcut QA API `5199`. API ve PostgreSQL'in orijinal süreçleri kesilmedi. Native test cihazı mevcut iPhone 18 Pro (`B46C9E93-8E89-47E1-AA7F-DA92D7C7987C`). Test oturumları gerçek iOS Keychain'de ayrı `rel_20261201_7_67vjq5` namespace'lerinde; asıl `washflow.auth.session.v1` anahtarına erişilmedi. Fixture parolaları yalnız özel QA Keychain alanında; repo/loglarda yok.

## Gerçek çalıştırılan senaryolar

| Aşama | Gerçek işlem ve sonuç |
|---|---|
| seed | Yeni belirgin QA-R owner ve customer/employee hesapları, e-posta doğrulama ve davet kabulü; gerçek Keychain oturumu kaydedildi. PASS. |
| restart | Host `simctl terminate` ile uygulama süreci sonlandırıldı; ayrı Flutter test süreci aynı Keychain'den geri açıldı. Refresh token döndü, customer/employee bağlamları arasında geçiş yapıldı. Gerçek Safari background/foreground sonrası rol tekrar sunucudan doğrulandı. PASS. |
| expiry | Sunucunun ürettiği access token'ın gerçek `2026-12-01T13:07:14Z` sonuna kadar beklendi; eski token ile contexts401, Keychain'den restore ile yeni access/refresh ve contexts başarı. Saat/token değiştirme yok. PASS. |
| logout/reopen | Gerçek logout, Keychain temizliği; yeni uygulama sürecinde restore false ve giriş formu; çalışan yetkisi görünmüyor. PASS. |
| network-auth | Gerçek TCP proxy üzerinden contexts503, yenileme/reconnect; refresh isteğinden önce socket kapanması, güvenli yerel çıkış ve eski refresh'in otomatik yeniden oynatılmaması; açık manuel girişle kurtarma. PASS. |
| network-mutations | Rezervasyon sunucuda commit olduktan sonra TCP yanıtı düşürüldü. UI başarı göstermedi; güvenli kaydedilmiş istek açık tekrarında aynı randevu ID'si/zamanı, toplam1 kayıt. PASS. |
| finance retry | 1,25 TRY gider commit sonrası yanıtı düşürüldü. Başarı gösterilmedi; ekran yeniden kurularak gerçek Keychain pending isteği okundu; açık tekrar aynı gider ID'si/tutarı, toplam1 gider ve rapor1,25 TRY. PASS. |

Beş oturum aşaması ve ayrı ağ mutation senaryosunun gerçek süreç/screenshot sonuçları `reliability-2026-12-01/` altında. Hücresel/Wi-Fi radyo kesme veya internet servisleri değil, hedefli loopback TCP/HTTP erişilemezliği test edildi. Başarılı yanıtı kaybolan refresh otomatik replay edilmez; güvenli yeniden giriş gerekir. Offline yazma/senkronizasyon eklenmedi.

## Yeniden üretilen hata ve düzeltme

Çok rollü kullanıcı background/resume sonrasında seçilmiş bağlamı kaybediyordu. Önce controller regresyonu ve gerçek native restart senaryosu başarısız oldu. `SessionController.suspend` yetkileri temizlerken yalnız UI tercih ID'sini saklıyor; refresh sonucunda tercih sadece yeni sunucu seçenekleri içindeyse geri seçiliyor. Oturum/kimlik değişimi, çıkış ve kaldırılan üyelik tercihten yetki üretemez. İki regresyon bu sınırı doğrular. Yeni kayıt/şifre/login politikası ve backend değişmedi.

## Son doğrulama

- Tam Flutter: **385 PASS, 0 fail/skip**, `flutter analyze --no-pub`: temiz.
- Launcher güvenlik unit testleri: **8 PASS**; ayrı CI job eklendi.
- Yalnız izole oturum anahtarı doğrulaması, geçersiz namespace ve eski default key koruması test edildi.
- Backend kaynak değişikliği yok; bu dalda önceki 466 backend testi gereksiz yere yeniden çalıştırılmadı; PR CI backend'i de çalıştırır.
- Gerçek iOS fazları PASS. `seed`, `restart`, `expiry`, `logged-out-reopen`, `network-auth`, `network-mutations-minute` sonuçları ve ekran görüntüleri kanıt dizininde.
- İlk restart hatası ve kırmızı regresyon kanıtı korundu. Mutation harness'te önce eksik `entries` sayfa argümanı, ardından dakika hizasız availability fixture400 görüldü; test fixture'ları düzeltildi, son gerçek senaryo geçti. Bunlar ürün başarısı sayılmadı; ham denemeler özel geçici kanıt dizininde korundu.

`read-only-integrity.json`: orijinal DB bütün34 tablo/schema hash'i aynı; kopyadaki bütün eski satırlar birebir aynı.71 FK,10 kullanıcı trigger'ı;0 unvalidated constraint/invalid index/disabled trigger. TEST WASH:1 işletme,2 hizmet,2 randevu. Başlangıçta korumaya alınan61 yerel kanıt/dosyanın hash'i aynı. Eski yedekler silinmedi veya üzerine yazılmadı; migration/reset/hesap sıfırlama yok.

## Sunum sınırı

Bu PR ile bağımsız çalışan devre dışı bırakma PR'si ayrı inceleme/merge gerektirir. Bu dalda çalışan yönetimi eklenmiş gibi sunulmamalı. QA launcher simülatörü yeni izole oturumla açar; mevcut TEST WASH hesabının parolası istenirse kullanıcı elle girer. Orijinal demo API'ye geri dönüş, deployment veya DB yazma bu sprintte yapılmadı.
