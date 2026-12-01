# Korumalı çalışan devre dışı bırakma — 1 Aralık 2026

Issue #8; ilişkili #27. Baz `983c56f06ab8ba62f5cc1874ab9913a4a7a5b177`, dal `codex/guarded-employee-deactivation`. Kullanıcı bu yeni owner-only akışı açıkça onayladı: mevcut/gelecek onaylı atama veya tamamlanmamış iş varsa409; önce açık çözüm, sonra mevcut RevokedAt. Yeni migration/yetki rolü yok. Session/launcher PR'sinden bağımsızdır; merge yapılmadı.

## Uygulama

- `GET /api/v1/businesses/{businessId}/employees/management?page=1`: yalnız güncel owner üyeliğiyle20'lik sayfalama; aktif ve devre dışı Employee üyelikleri; ad, membership/business ID, xmin version, RevokedAt ve korumalı Owner işareti. E-posta/parola/customer bilgisi yok.
- `POST /api/v1/businesses/{businessId}/employees/{membershipId}/deactivate`, `{ "version": <güncel xmin> }`: business-first FOR UPDATE, sonra güncel owner/grant/session kontrolleri ve hedef membership/role kilitleri. Booking/work-order/resource mutations ile aynı işletme kilidi yarış durumunu serileştirir.
- Gelecek veya halen süren confirmed employee reservation (EndsAt>serverNow, ReleasedAt null) veya assigned nonterminal work order varsa409 `employeeHasAssignments`. İş emrinin planlanan süresi geçmiş olsa da engel sürer. Türkçe açık çözüm mesajı; scoped ID'ler yalnız yetkili owner'a.
- Owner grant'lı üyelik korunur; stale xmin409, başka tenant/employee403. Başarılı işlemin belirsiz yanıt sonrası tekrarı ikinci yazma yapmaz.
- Başarı yalnız ilgili `BusinessMembership.RevokedAt` ve `UpdatedAt` yazar. User, hash/security stamp, DeviceSession, CustomerProfile, diğer işletme üyelikleri, geçmiş availability/appointment/work/expense/payment satırları değiştirilmez. Mevcut backend üyelik kontrolleri bu işletmeye erişimi ve yeni scheduling seçimini reddeder. Oturum global olarak kapatılmaz; müşteri ve diğer işletme erişimi korunur.
- Flutter owner menüsü → Çalışan yönetimi, açık onay/vazgeç, aktif/devre dışı/Owner-korumalı durumlar, Türkçe409 ve sürüm yenileme mesajı. Tenant/hesap değişiminde geç gelen yanıtları uygulamaz. Sunucu ham hata metinleri gösterilmez; güvenli allowlist kodları kullanılır. İstemci hiçbir randevuyu kendi kendine çözmez.

## Gerçek sonuçlar

| Kontrol | Sonuç |
|---|---|
| Tam backend | **263 unit +208 PostgreSQL integration =471 PASS**,0 fail/skip |
| Yeni backend regresyonları |5 PASS: local-only revoke/idempotent retry/history; confirmed assignment409/preservation; overdue nonterminal409 and explicit cancellation; owner/employee/cross-tenant/version/Owner-grant; concurrent booking/deactivation |
| Tam Flutter | **390 PASS**,0 fail/skip;9 yeni widget/adapter/navigation testi |
| Flutter analysis | No issues found |
| Gerçek iPhone18Pro |1 native test PASS,14s test execution; QA API5201, aynı izole clone55439 |
| DB/model | Migration veya snapshot değişikliği yok; orijinal34 tablo/schema hash'i aynı |

Native: yeni belirgin QA-D owner ve customer/employee hesapları normal kayıt/doğrulama/davet akışıyla yaratıldı. Gerçek booking sonrası owner menüsü409 gösterdi; API'de appointment ID/time/status aynı kaldı. Yalnız tanımlanan QA-D randevusu owner tarafından açıkça iptal edildi. Ardından UI deactivation başarılı; employee work-orders403, customer vehicles200; cancelled history ve başlangıç zamanı korundu. İki gerçek ekran görüntüsü ve test logu `employee-deactivation-2026-12-01/` altında. Keychain'deki orijinal demo oturumu okunmadı; bu hedefli test memory session kullandı. Gerçek secure-storage/expiry testleri ayrı reliability PR'sinde.

İlk test fixture derlemesinde immutable User.CreatedAt, verification timestamp ve route hataları düzeltildi; reservation dizisinin sırasız olması nedeniyle preservation karşılaştırması ID'ye göre normalize edildi. İlk tam backend denemesinde host psql yoktu; mevcut `WASHFLOW_TEST_PSQL_CONTAINER=washflow-final-sprint-tests` ayarıyla bütün suite tekrar PASS. Constraints/trigger'lar gevşetilmedi. API5201 ilk başlatmada URL-safe key biçimi reddedildi; standard Base64 QA key ile sonraki oturum sağlıklı açıldı. İlk loglar özel kanıt klasöründe korundu; başarısız denemeler başarı sayılmadı.

## Sınır ve birleştirme

Employee profil güncelleme/reaktivasyon veya Owner devri eklenmedi. #8'in create/view/update/deactivate birleşik kriteri profil update nedeniyle tamamlandı sayılmaz; issue DOING kalmalı. Onaylı sürüm yalnız bu akışı ekler. Deactivation retry kendi başına güvenlidir; UI belirsiz ağ yanıtında başarı iddia etmez, owner listeyi yenileyebilir. Aktif/gelecek işlerin çözümü owner'ın mevcut yetkili akışlarıyla açıkça yapılır.

PR CI ve inceleme tamamlandıktan sonra kullanıcı merge onayı gerekir. Diğer reliability PR'si ile ortak main/app/router dosyaları var; bağımlılık yok, iki merge sonrası birleşik Flutter/analyzer ve dar QA smoke çalıştırılmalı. Çakışma olursa otomatik/force çözüm yapılmamalı. Orijinal demo deployment ve DB yazması kapsam dışı.
