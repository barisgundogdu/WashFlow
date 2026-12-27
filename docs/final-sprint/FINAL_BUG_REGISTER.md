# FINAL BUG REGISTER — 2026-12-01

| ID | Tür/önem | Durum | Yeniden üretim / neden / doğrulama |
|---|---|---|---|
| QA-SEC-01 / #25 | Onaylı güvenlik gereksinimi boşluğu, P1 | PASS — fix dalında; merge bekler | Başlangıçta Registration length1/11 kabul etti: yeni test2 FAIL/7 PASS. Ortak NewPasswordPolicy ile yalnız yeni kayıt12–1024; üç endpoint gerçek HTTP400, no-write ve eski kısa login PG regresyonları PASS. SRS NFR-15, Flutter yönlendirmesi. Yeni migration yok. |
| QA-AUTO-01 | Test otomasyonu, P2 | PASS — düzeltildi | WidgetTester.pageBack İngilizce Back aradı; Türkçe iOS ekranda Geri düğmesi vardı. Test Türkçe tooltip’i kullanır; owner-calendar screenshot ve tüm yolculuk tekrar PASS. Ürün navigasyonu değiştirilmedi. |
| QA-DATA-01 | HTTP test fixture | PASS — test düzeltildi | Restore’da yalnız TEST WASH yayımlanmışken iki keşfedilebilir işletme varsayıldı. SQL yayımlanan hizmetleri doğruladı; beklenti düzeltildi. Çoklu işletme privacy başka gerçek PG testinde ve native listede ayrı doğrulanır. |
| QA-DATA-02 | HTTP test gövdesi | PASS — test düzeltildi | Supplemental reschedule yanlış clientRequestId/expectedVersion alanlarıyla400 aldı; sözleşme requestId/version. Doğru payload ile409, eski zaman/sürüm korundu, sonra API iptali doğrulandı. İlk iki QA fixture rezervasyonu izole ortamda korunur. |
| QA-DATA-03 | Başarılı kayıt fixture’ları | PASS — test düzeltildi | İki eski Flutter kayıt testi tek karakterlik örnek kullandığı için yeni politika UI’dan göndermedi; uygun fixture ile tüm381 test tekrar PASS. Login kısa şifre testleri korundu. |
| QA-LIMIT-01 / #2/#10 | Uygulanmamış özellik | BLOCKED | Şifre değiştirme/sıfırlama ve tam profil düzenleme endpoint/ekranı yok. Kural ortak tanımlandı; mevcut hesaplara reset uygulanmadı. Yeni recovery subsystem bu sprintte uydurulmadı. |
| QA-LIMIT-02 / #4 | Uygulanmamış özellik | BLOCKED | Walk-in kuyruğu ve geç gelen müşteri politikası yok. Geciken iş uyarısı ayrı doğrulandı. |
| QA-LIMIT-03 / #8 | Kısmi backlog | NOT RUN | Tekrarlayan vardiya/izin/mola ve tam employee yönetimi eksik; davet ve tarihli uygunluk doğrulandı. |
| QA-COVER-01 | Test kapsamı | NOT RUN | Native gerçek ağ timeout/reconnect, process-kill/secure Keychain persistence, fiziksel cihaz/Android ve tam performans benchmark yapılmadı. Widget/PG testleri bunların yerine native PASS yazılmadı. |
| QA-TRACK-01 | Araç/yetki doğrulaması | BLOCKED | Kanban Projects V2 aracı yok; gh CLI yok; milestone GET reddedildi. Gerçek yazma scope’u bilinmiyor; manuel liste hazır. |

Doğrulanan çekirdek rezervasyon/iş emri/finans yolculuğunda açık yeni P0/P1 işlev hatası gözlenmedi. Bu sonuç tüm uygulanmamış SRS işlevlerinin var olduğu anlamına gelmez. Issue25 fix henüz hedef dala merge edilmedi.
