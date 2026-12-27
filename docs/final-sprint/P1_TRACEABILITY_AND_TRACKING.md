# P1 gereksinim, uygulama, test ve tez izlenebilirliği

1 Aralık2026. Baseline SRSv0.2 ve `983c56f`; bu sprint iki bağımsız inceleme dalı: `codex/session-network-reliability` (#27) ve `codex/guarded-employee-deactivation` (#8). Aşağıdaki “var” merge edilmiş bazda; “PR” henüz entegre edilmemiş ilavedir. Önceki FINAL_QA_REPORT, FINAL_E2E_TEST_MATRIX, TEST_MATRIX ve beş QA belgesi korunur. Kapsam/SRS otomatik tamamlanmış ilan edilmez.

## Gereksinim → uygulama → test

Tabloda backend kısaltması `backend/`, Flutter `mobile/`; testler `backend/tests/WashFlow.IntegrationTests/` ve `mobile/test/` altındadır. Önceki suite tam466 backend/381Flutter; yeni bağımsız dal sonuçları reliability385Flutter+8Python+6native faz, employee471backend/390Flutter+1native. Sayılar iki dalın toplamı gibi toplanmamalı.

| SRS | Uygulama ve durum | Test / kanıt | Issue |
|---|---|---|---|
| FR-01 | Auth API, EfAuthStore, Flutter ortak owner kayıt/giriş: var | AuthHttp/CoreAuthenticationPostgres, new_password_policy; önceki gerçek3rol | #2/#9 |
| FR-02/03 | Membership/owner/employee/customer authorization: var; yerel üyelik deactivation PR | ContextAuthorizationPostgres, EmployeeLifecycleHttpPostgres; native403 + customer200 | #2/#8 |
| FR-04 | EfCustomerVehicleStore ve owner customer directory: var | CustomerVehiclePostgres; customer_vehicle_widget | #3 |
| FR-05/21 | Tenant-local araç ile user-owned ayrı; CRUD/archive: var | CustomerVehiclePostgres, customer_vehicle_service/widget | #3/#10 |
| FR-06 | EfCatalogStore, category offerings, area/stage settings: var | CatalogPostgres/Hardening, catalog_*, stage_template | #5 |
| FR-07 | EfSchedulingService owner create/reschedule/cancel: var | SchedulingPostgres/Http; scheduling_* | #4 |
| FR-08 | Ortak business-first lock + reservations/constraints: var; employee revoke race PR | SchedulingPostgres, CustomerBookingHttpPostgres, OrderedStagePostgres, EmployeeLifecycleHttpPostgres | #4/#8/#11 |
| FR-09 | Walk-in queue ve queue→work order akışı YOK; owner telefon booking bunun yerine sayılmaz | Kabul testi eksik | #4; ayrı dar backlog |
| FR-10 | Sıralı çok aşama var; tek work order içinde birden fazla hizmet seçimi eksik | OrderedStagePostgres, WorkOrderHttpPostgres, work_order/stage_template, önceki gerçek native | #6; SRS kapsam farkı |
| FR-11 | Atanmış aşama komutları ve employee list: var | WorkOrderHttpPostgres, work_order_test; native stage/screenshots | #6/#8 |
| FR-12 | Server-time countdown/overdue var; kuyruk için genel bekleme tahmini yok | work_order_test + önceki native gerçek süre/overdue | #6; kısmi |
| FR-13 | Tenant'a göre geç kalma önceliği/30dk pilot politikası YOK | Kabul testi eksik | #4 |
| FR-14 | Owner payment methods, collection, overpayment/idempotency: var | FinanceHttpPostgres, finance_test; önceki payment150 ve reporting | #7 |
| FR-15 | Expense/reversal/correction ve tarih aralığı summaries: var | FinanceHttpPostgres, finance_test; yeni native lost-response1,25TRY retry | #7/#27 |
| FR-16 | Tenant'ın yetkili calendar/work history ve own customer history var; ayrı geniş rapor UI'si olarak sunulmaz | CustomerBookingHttpPostgres/WorkOrderHttpPostgres, native history | #3/#6 |
| FR-17/18/19 | Analytics/loyalty/automated customer notifications ertelendi; doğrulama e-postası otomatik bildirim özelliği sayılmaz | MVP dışında | TODO, yeni özellik eklenmedi |
| FR-20 | Register/login var; personal profile update ve password recovery/change YOK | AuthHttp/new_password_policy, auth_ui; eksik endpoint testleri yok | #2/#10 |
| FR-22/23 | Published discovery, owned-vehicle slots/booking: var | CustomerBookingHttpPostgres/customer_booking; native booking | #11 DONE |
| FR-24 | Owner ve customer ortak engine: var; walk-in queue olmadığı için tam kriter kısmi | Cross-source scheduling tests; native duplicate-response test | #4/#11 |
| FR-25 | Own cancel/reschedule,120dk varsayılan ve cutoff: var | CustomerBookingHttpPostgres exact boundary, customer_booking | #11 |
| FR-26 | Platform customer multi-business, unrelated history gizli: var | CustomerBookingHttpPostgres cross-business/cross-customer | #10/#11 |
| FR-27 | Fresh server contexts ile role switching var; background tercih kaybı reliability PR ile giderildi | session_controller/navigation; restart/expiry/network-auth gerçek Keychain | #2/#8/#27 |
| FR-28 | Local records ve güvenli non-linking var; verified local→platform linking workflow YOK | CustomerVehiclePostgres; matching-name/plate ownership yetkisi vermiyor | #3; kısmi |
| NFR-01/15 | Adaptive hash, yeni seçilen parolalar12–1024; legacy login korunuyor | NewPasswordPolicy unit/HTTP, new_password_policy_test; PR26 DONE | #25 DONE; future recovery yok |
| NFR-02/03/11/14 | Server authorization/tenant/object ownership, context boundaries | ContextAuthorization/CustomerVehicle/CustomerBooking/WorkOrder/EmployeeLifecycle; stale tenant widget | #2/#8/#10 |
| NFR-04/06/09 | Input/DB constraints, business serialization, atomic finance and resource integrity | Scheduling/OrderedStage/Finance/Postgres migration script; deactivation race | #4/#7/#8/#23 |
| NFR-05 | Türkçe UI, compact/large-text widget coverage ve gerçek iOS var; gerçek Android usability bu sprintte çalıştırılmadı | owner_home_widget, auth_ui, native ekranlar | #9 DONE; platform sınırı |
| NFR-07 | Safe problem codes, secret-free reports; yeni lifecycle allowlist | ApiFoundation/ApiClient, employee adapter error test | #2/#8 |
| NFR-08 | Pinned .NET/Flutter + PostgreSQL push/PR CI var; launcher guard job PR | .github/workflows/ci.yml; tam CI exact head sonuçları PR'da | #12 DONE/#27 |
| NFR-10 | Pilot performans eşikleri henüz tanımlı değil; kontrollü concurrency testi benchmark sayılmaz | Yük/gecikme ölçümü eksik | TODO; tez değerlendirme sınırı |
| NFR-12/13 | Published discovery-safe projection ve doğrulanmamış linkin engellenmesi var; linking workflow yok | CustomerBookingHttpPostgres, CustomerVehiclePostgres | #3/#11 |

## GitHub Issue durum matrisi ve mevcut Kanban önerisi

GitHub state ile Project Status ayrı alanlardır. Bu öneri gerçek board mutation anlamına gelmez. Çevrimiçi issue açıklamaları ve eski kabul kriterleri gözden geçirildi; açık issue'lar yanlış tamamlanma iddiasıyla kapatılmadı.

| Issue | GitHub state | Önerilen board | Gerekçe / kalan |
|---|---|---|---|
| #1 Requirements | closed | DONE | SRS belgeli; SRS'nin tamamı uygulanmış anlamına gelmez |
| #2 Auth | open | DOING | Kriterlerin çoğu merged; yeni native reliability/fix incelemesi ve açık teknik checkbox reconciliation |
| #3 Customers/vehicles | open | DOING | Güvenli CRUD/ownership var; verified linking kabul kapsamı ve profil/history sınırı ayrı karar |
| #4 Scheduling | open | DOING | Booking/capacity/stages var; walk-in/late arrival eksik |
| #5 Catalog | open | DOING → DONE adayı | Catalog/stages/history tests var; eski HTML issue bütün kriterlere göre son review/checklist normalizasyonu gerekir |
| #6 Workflow | closed | DONE | Mevcut story sequential stages tamamlandı; SRS çok-hizmet farkı ayrıca açıkça kaydedildi |
| #7 Finance | closed | DONE | Collection/expense/report kriterleri merged; yeni network evidence ekleniyor |
| #8 Employee/RBAC | open | DOING | Guarded deactivation ayrı PR; birleşik create/view/update/deactivate kriterindeki profile update eksik |
| #9 Flutter setup | closed | DONE | UI/setup kabulü tamamlandı |
| #10 Profile | open | DOING | Vehicles/booking/privacy var; profile editing/recovery eksik |
| #11 Customer booking | closed | DONE | Mevcut story merged; regression/real retry evidence var |
| #12 CI | closed | DONE | Exact-commit CI ve PG/Flutter tests mevcut |
| #14 Schema/ERD | open | DOING | Önceki yedi-migration ve onbir-migration evidence ayrımı korunur; güncel schema11 rendered thesis asset review/reconciliation gerekir |
| #23 Migration SQL | closed | DONE | PR24 merged; gerçek generated SQL/psql regression var |
| #25 Password | closed | DONE | PR26 merged, legacy uyum korunuyor |
| #27 Reliability/launcher | open | DOING | Gerçek testler ve launcher doğrulandı; PR review/CI/merge ve tracking handoff bekler |

Mevcut GitHub Project #1 için tool keşfinde Projects read/write API'si yok; yerel `gh` yok. Önceki tarayıcı bağlantısı signed-out/expired, bu sprintte tekrar başarısız uzun sign-in döngüsü yapılmadı. Repo issue/PR erişimi Projects field yetkisi değildir. Eksik yetkinin tam OAuth scope'u doğrulanamadı. **Hiçbir Project kartı taşındı denmiyor.** Yetkili Project oturumu veya Projects read + write capability sağlandığında mevcut item ve Status option ID'lerini okuyup yukarıdaki map'i uygulayın; duplicate Project/card oluşturmayın. `project` yazma yetkisini varsaymayın. Şimdilik board sahibi mevcut kartları tabloya göre elle taşıyabilir.

## Son sunum için öncelik sırası

1. İki bağımsız PR exact-head CI/review; ayrı açık merge onayı. Birlikte entegre olduktan sonra Flutter regression/analyzer ve dar izole smoke; otomatik merge yok.
2. Launcher'ın izole QA ekranında mevcut test hesabıyla manuel giriş ve sunum rotası; şifre kullanıcıda. Sunumdan önce aynı private key/config ve API5080 kimliği kontrolü. Orijinal DB/çalışan demo değişmeyecek.
3. Eksik SRS kriterlerini danışmanla MVP kapsamı/tez sınırlamaları olarak açıkça kabul ettirme: walk-in/late-arrival, multi-service-per-order, personal profile/recovery, verified linking. Yeni mimari/politika onayı olmadan özellik üretme.
4. GitHub board yetkisiyle mevcut kartları senkronize etme; schema11 ERD/thesis asset yaşını düzeltme; kalan issue checkbox'larını mevcut evidence ile normalize etme.
5. Ölçülebilir pilot performans kriteri ve Android cihaz değerlendirmesi; sunum güvenilirliğini engellemeyen ayrı değerlendirme backlog'u. Analytics/loyalty/offline yeni özellikleri ekleme.

## Tez kanıt kontrol listesi

- [x] SRSv0.2 gereksinim ID'leri, uygulama/test dosyaları ve Issue map'i; mevcut ve PR durumu ayrıldı.
- [x] Yeni native restart/background/expiry/logout ve kayıp-response ekranları; test result JSON ve SHA256 manifest.
- [x] Gerçek transaction/concurrency, tenant/role negatifleri ve migration schema7→11 regression sonucu.
- [x] Orijinal34 tablo/schema checksum ve kopyada bütün legacy row preservation; backup dosyaları değişmedi.
- [x] Secret-free launcher örnekleri; DB kimliği/migration guard/process-reuse kanıtı.
- [ ] Exact PR heads/CI URLs, onaylı merge SHA ve son entegre source sürümünü tez ekine sabitleme (PR merge henüz yetkili değil).
- [ ] Güncel schema11 ERD + rendered thesis figure ile eski seven-migration figürünü tarih/kapsam etiketiyle ayırma; eski dosyaları silmeden yeni asset üretme.
- [ ] Supervisor scope acceptance, gerçek Android/performans değerlendirme sınırlamaları ve kullanıcı değerlendirme verisi.
- [ ] Tez PDF final render, referanslar, ekran altı açıklamaları, tablo/figür numaraları ve gizli veri kontrolü; bu sprintte tez PDF yeniden üretilmedi.

Sunuma hazır olan çekirdek owner/customer/employee/finance yolunu tam SRS bitmiş gibi anlatmayın. Yeni güvenilirlik ve lifecycle akışları testli PR durumunda; final integrated doğrulaması merge sonrasıdır. Orijinal DB migration/deployment bu çalışmada yapılmadı.
