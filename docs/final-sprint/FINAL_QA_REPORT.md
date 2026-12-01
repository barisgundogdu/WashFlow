# FINAL QA REPORT — 2026-12-01

## Sonuç ve sınır

Onaylı yeni şifre politikası düzeltildi ve izole ortamda kritik müşteri → owner → çalışan → finans yolculuğu gerçek iPhone 18 Pro simülatöründe geçti. Tam SRS/MVP tamamlandı veya üretime hazır iddiası yoktur: uygulanmamış işlevler ve gerçek ağ kesintisi/kalıcı oturum kapsamı matriste açık bırakıldı. Birleşim/deployment yapılmadı.

Temel uygulama: `feature/phase10-ui-ux`, `9d3001459044b124f12e0439277af5b3faa7a9e6`. QA/fix dalı: `codex/final-qa-password-policy`; rapor hazırlanırken Git HEAD `e6089fa47aa654b48c5735a13de5e2e0d512bfb6`. İncelenen çalışma ağacı bu temel üzerindeki onaylı güvenlik düzeltmesi ve test ekleridir. Issue [#25](https://github.com/barisgundogdu/WashFlow/issues/25), ilgili #2/#9/#10; modül kanıtları #6/#7/#11.

## Ortam ve koruma

- Orijinal `washflow_phase9e_db`, `127.0.0.1:5432`, PostgreSQL 17.11 (Debian 17.11-1.pgdg13+2); migration 11. API 5080 başlangıçta kapalıydı; kullanıcının tercihiyle yeniden açılmadı, orijinal oturum yenilenmedi.
- Yeni restore: `washflow_qa_20261201_852be3ad4d`, farklı PostgreSQL cluster/container `washflow-final-sprint-tests`, `127.0.0.1:55439`. Ayrı Development API `http://127.0.0.1:5199`, Memory e-posta sağlayıcısı ve yalnız QA için rastgele JWT anahtarı/issuer/audience. Orijinal güvenli yapılandırma değiştirilmedi. 5199, mevcut E2E harness’in zorunlu izole hedef kontrolüdür.
- Schema11 salt okunur snapshot yedeği: `/private/tmp/washflow-final-qa-20261201-_zc0rzdu/original-readonly-schema11.pgdump`. SHA256 `edca5ac6f28235e82440b4958f932d743f4d4d8cc591b0e4ae8ed46362532258`. Yeni dosyadır; kalıcı/eski yedekler silinmedi veya değiştirilmedi. Dump/kimlik bilgileri repository’ye alınmadı.
- Restore sonrası tüm 34 tablo ve normalize şema eşleşti. Final karşılaştırmada orijinalin tüm tablo hash’leri/şeması birebir aynı; auth tabloları dahil. Kopyadaki başlangıç 34 tabloya ait tüm eski PK satırları içerikleriyle korundu. Önceden bulunan izlenmeyen yerel dosyaların hash’leri değişmedi.
- TEST WASH: 1 işletme, 2 hizmet, 2 tarihî randevu; orijinal toplam 3 işletme, 5 kullanıcı, 6 randevu. Şifre/hash/rol/üyelik değişmedi.
- iPhone 18 Pro: `B46C9E93-8E89-47E1-AA7F-DA92D7C7987C`. Mevcut cihaz başlatıldı; erase/uninstall/Keychain temizleme yapılmadı. Normal auth Keychain anahtarı kullanılmadan MemorySession ile yeni `QA-20261201-*` aktörler kullanıldı. Bu nedenle normal secure-storage ile process restart/persistence testi yapıldı denmiyor.
- Port5000 AirPlay’e bırakıldı. Asıl PostgreSQL durdurulmadı; yeni migration orijinale veya restore edilmiş QA kopyasına uygulanmadı. Migration regresyonu ayrı `washflow_final_test` içindeki disposable şemalarda çalıştı.

## Gerçek yürütülen testler

| Kontrol | Sonuç |
|---|---|
| Başlangıç backend | 254 unit + 192 integration = 446 PASS, 0 skip |
| Başlangıç Flutter | 370 PASS, 0 skip; analyze temiz |
| Düzeltme sonrası backend | 263 unit + 203 integration = 466 PASS, 0 skip |
| Düzeltme sonrası Flutter | 381 PASS, 0 skip; analyze temiz |
| SQL regression | EF schema7→11 generated idempotent SQL, gerçek psql iki çalıştırma, catalog/legacy korunması PASS |
| Gerçek HTTP auth/araç/keşif | 9 gruplu kontrol PASS |
| Gerçek socket yarışı | İki bağımsız müşteri 201/409; tek randevu + 4 aktif rezervasyon; aynı anahtar aynı ID; başarısız ertelemede zaman/sürüm korunur PASS |
| Gerçek HTTP şifre sınırı | 3 yeni hesap yolu length11 için400; 0 kullanıcı eklenmesi PASS |
| DB ulaşılamama | Ayrı5198 API yanlış/açık olmayan QA bağlantı portu: Türkçe503 unavailable PASS; hata API’si kapatıldı |
| Düzeltme sonrası gerçek iOS | Customer/owner/employee login, keşif/rezervasyon, owner takvim, çalışan listesi, 2 aşama, countdown, native background/foreground, gecikme, açık completion, payment/expense/report/history PASS |

İlk native koşu geçti. Genişletilen koşu, test otomasyonunun İngilizce Back tooltip varsayımı nedeniyle durdu; gerçek Türkçe Geri düğmesi ile düzeltildi ve genişletilmiş koşu geçti. Son koşu güncel şifre politikası API’siyle tekrar geçti. Başarısız/ara koşu logları saklandı; hepsi başarılı gösterilmedi. Önceki tam Flutter tekrarında iki başarılı kayıt fixture’ının tek karakterlik şifresi yeni politika nedeniyle reddedildi; fixture’lar güncellendi, tüm381 test tekrar geçti. Assertion kaldırılmadı.

## Gerçek iş yolculuğu ve finans

Gerçek Flutter ekranları ve HTTP/PostgreSQL kullanıldı; API yanıtı mocklanmadı. Setup API üzerinden yeni sentetik sahip/müşteri/çalışan, davet, iki alan ve iki sıralı 1 dakikalık aşama oluşturdu. Giriş, müşteri seçimi/onayı, owner takvimi, çalışan listesi ve aşama komutları, ödeme ve gider ekranları cihazda çalıştı. İş emri hazırlama ve plan konfigürasyonu gerçek API ile yapıldı; her setup formu iOS’ta elle dolduruldu denmiyor.

En az62 saniye gerçek bekleme ile gecikme görüldü. Host simctl Safari’yi açıp aynı çalışan WashFlow sürecini öne getirdi; devam eden sayaç screenshot/assertion ile doğrulandı. Otomatik tamamlanma/kaydırma olmadı; sonraki rezervasyon başlangıcı API ile karşılaştırıldı. Tamamlanan hizmet450.00, ödeme150.00, gider100.00, nakit50.00, alacak300.00 hem UI hem API assertion ile doğrulandı. Eski mali tablolar başlangıçta boştu ve eski veri kohortları korunuyor.

## Yeni politika ve kalan kapsam

NFR-15 kullanıcı onayıyla eklendi. Yeni müşteri/owner/davet hesabı şifresi12–1024 karakter; boş/whitespace-only ret, Türkçe yönlendirme, trim/normalizasyon yok. Login minimuma bağlanmadı; mevcut1/11 karakterli sentetik eski hesaplarla HTTP login ve değişmeyen hash/security stamp PG’de doğrulandı. Şifre değiştirme/sıfırlama endpoint’leri yoktur; ortak politika gelecekte bu akışlara uygulanmalıdır. Mevcut kullanıcılar zorunlu reset/invalidasyon yaşamadı. Migration yok.

Walk-in kuyruğu/geç gelen müşteri politikası (#4), tam employee yaşam döngüsü/izin/tekrarlayan vardiya (#8), profil/parola kurtarma (#10/#2), tek randevuda çoklu farklı hizmet sepeti, fiziksel cihaz/Android, gerçek ağ kesintisi ve process-kill recovery tamamlandı olarak sayılmadı. SRS Later analytics/loyalty/automated notifications eklenmedi. Eski TEST WASH için bu oturumda yeni çalışma/uygunluk verisi hazırlanmadı; orijinalde yeni canlı rezervasyon gösterimi ayrıca onay gerektirir.

## Veritabanı kanıtı

Final katalog: 34 public tablo, 342 sütun, 272 constraint (71 FK), 139 index, 10 user trigger ve 5 function; 0 unvalidated constraint, 0 invalid index, 0 disabled user trigger; migration geçmişi 11. Tam satır eşitliği başlangıç restore kohortu için kontrol edildi; test ekleri sadece QA’da.

| Tablo | Eski kayıt (orijinalde hâlâ aynı) | İzole QA son sayım |
|---|---:|---:|
| AppointmentEvents | 9 | 25 |
| AppointmentResourceReservations | 14 | 70 |
| AppointmentStages | 0 | 28 |
| Appointments | 6 | 20 |
| BusinessMembershipRoles | 5 | 15 |
| BusinessMemberships | 5 | 15 |
| BusinessServices | 3 | 8 |
| Businesses | 3 | 8 |
| CustomerProfiles | 2 | 20 |
| DeviceSessions | 15 | 53 |
| EmailVerificationTokens | 6 | 29 |
| EmployeeAvailabilities | 7 | 12 |
| EmployeeInvitations | 3 | 8 |
| Expenses | 0 | 4 |
| LocalCustomers | 3 | 3 |
| LocalVehicles | 3 | 3 |
| ManualIncomes | 0 | 0 |
| OwnedVehicles | 1 | 14 |
| PasswordResetTokens | 0 | 0 |
| PaymentMethods | 0 | 12 |
| Payments | 0 | 4 |
| RefreshTokens | 86 | 125 |
| SchedulingCreateReceipts | 6 | 20 |
| ServiceOfferings | 4 | 9 |
| ServiceSchedulingRequirements | 3 | 8 |
| ServiceStageTemplates | 0 | 10 |
| Users | 5 | 28 |
| WeeklyOpeningDays | 14 | 49 |
| WorkAreas | 4 | 14 |
| WorkOrderEvents | 0 | 21 |
| WorkOrderStages | 0 | 10 |
| WorkOrders | 0 | 5 |
| WorkStageAssignments | 0 | 10 |
| __EFMigrationsHistory | 11 | 11 |

Test verileri/audit kayıtları korunuyor. Yarışın başarılı son koşusundaki yalnız iki yeni QA randevusu API ile iptal edildi ve rezervasyonları bırakıldı; iki oturum kapatıldı. Başarısız fixture/native denemeleri de yalnız izole kopyada kaldı. Şema veya veri silerek cleanup yapılmadı; orijinal için cleanup gerekmedi.

## GitHub, CI ve teslim

Güvenlik commit’i `ed8981e`, native QA commit’i `e6089fa`. Testler bittikten sonra aynı uygulama bileşimi özel bir yerel QA entrypoint ile tekrar açıldı: `/private/tmp/washflow-final-qa-20261201-_zc0rzdu/qa_entry_20261201.dart`. Bu entrypoint yalnız API5199 kabul eder ve ayrı `washflow.qa.20261201.session.v1` secure-storage anahtarı kullanır. Normal demo auth anahtarını okumaz/silmez. Gerçek welcome ekranı screenshot ile doğrulandı, API health sağlıklı; kullanıcı manuel izole giriş için hazır. Bu son açılışta hesap girişi/oturum kalıcılığı test edilmedi; matristeki sınır geçerlidir.

Issue25 açık kalmalı, doğrulanmış fix PR inceleme/merge beklerken DOING. #6/#7/#11 için yalnız doğrulanan modül sonuçları paylaşılır; #4/#8/#10/#2 tamamlandı olarak kapatılmaz. Projects V2 aracı mevcut değil; milestone endpoint bağlayıcı allowlist’inde reddedildi, yerel gh CLI kurulu değil. Proje kimliği/yazma yetkisi/OAuth scope doğrulanamadı; Kanban’a yazıldı iddiası yok. Ayrıntılı manuel kontrol listesi runbook’ta.

Yerel testler yukarıdaki loglarla doğrulandı. PR CI durumu ayrı GitHub check kanıtıdır; PR/check bağlantıları final teslim notunda güncellenir. Otomatik merge/push-force, deployment ve orijinale migration yapılmadı. Tüm sınırlar için [matris](FINAL_E2E_TEST_MATRIX.md), [bug register](FINAL_BUG_REGISTER.md), [sunum kararı](FINAL_PRESENTATION_READINESS.md), [runbook](FINAL_DEMO_RUNBOOK.md).

## PR ve CI kanıtı

[PR #26](https://github.com/barisgundogdu/WashFlow/pull/26) hedefi feature/phase10-ui-ux; merge edilmedi. İlk yayımlanan `868080d` için [CI run46621813508](https://github.com/barisgundogdu/WashFlow/actions/runs/46621813508) backend ve Flutter success:263+203 backend,381 Flutter,0 skip; analiz temiz. Son ek native assertion commit’i `6318f4f890ce274919f412d46d6331f7aa354416` ile300TL alacak da gerçek ekranda kaydırılarak doğrulandı; finance-unpaid-balance.png kanıtı eklendi ve tüm native yolculuk tekrar geçti. Bu ek source değişikliği yalnız E2E testidir; uygulama güvenlik kodu aynı. Son PR head check’leri teslim sırasında ayrıca doğrulanır.
