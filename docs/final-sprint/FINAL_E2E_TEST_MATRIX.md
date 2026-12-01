# FINAL E2E TEST MATRIX — 2026-12-01

PASS yalnızca belirtilen katmanda gerçekten çalıştırılan kapsamdır; tüm FR’nin veya tüm cihazların tamamlandığı anlamına gelmez. PG=gerçek izole PostgreSQL; HTTP test-host sonuçları gerçek TCP iOS/socket sonuçlarından ayrıdır. Geçmiş 446/370 sonuçları yeni koşunun yerine kullanılmadı.

Kanıt dosyaları [final-qa-2026-12-01](final-qa-2026-12-01/README.md) içindedir. Tam yürütülen 466 backend ve 381 Flutter vaka adı JSON eklerindedir.

| ID | Gereksinim | Durum | Katman | Senaryo | Kanıt / sınır |
|---|---|---|---|---|---|
| A01 | NFR-08 | PASS | Git | Beklenen temel commit ve korunan yerel dosyalar | 9d300145 temel; data-preservation.json; uygulama değişiklikleri ayrı QA dalı |
| A02 | NFR-04 | PASS | SQL | Orijinal sunucu 5432, migration 11; izole sunucu 55439 | manifest.json; data-preservation.json |
| A03 | NFR-02 | NOT RUN | Orijinal API | 5080 API ve orijinal oturumla giriş | Kullanıcı tüm oturum yazmalarını izole ortama sınırladı; orijinal API başlatılmadı |
| B01 | FR-16 | PASS | Salt okunur SQL | Orijinal 34 tablo ve şema değişmedi; TEST WASH tarihçesi korundu | data-preservation.json: 1 TEST WASH, 2 hizmet, 2 randevu; toplam 6 eski randevu |
| C01 | NFR-09 | PASS | pg_dump/pg_restore | Yeni kopya 34 tablo/veri/şema eşitliği; farklı cluster | manifest.json; schema11 yedeği private tmp içinde, repository dışında |
| AUTH01 | FR-01,20 | PASS | HTTP/PG/iOS | Sahip/müşteri kaydı, doğrulama ve üç rolün gerçek giriş formu | CoreAuthenticationPostgresTests; http-auth-ownership.json; ios-live.log |
| AUTH02 | FR-20 | PASS | HTTP/PG | Yanlış, doğrulanmamış, yinelenen hesap; bozuk e-posta | http-auth-ownership.json; CoreAuthenticationPostgresTests |
| AUTH03 | FR-20 | PASS | PostgreSQL | Doğrulama resend/cooldown, expiry/replay, eşzamanlı tüketim | EmailVerificationPostgresTests; backend-cases.json |
| AUTH04 | NFR-15 | PASS | HTTP/PG/widget | Yeni şifre 11/12/1024/1025 sınırları; üç kayıt yolu; kısmi veri yok | NewPasswordValidationTests; NewRegistrationPasswordBoundariesDoNotLeavePartialRecords; http-password-policy.json |
| AUTH05 | NFR-15 | PASS | HTTP/PG/widget | Eski 1/11 karakterlik hesap girişi; hash/security stamp değişmedi | LegacyShortPasswordsStillAuthenticateWithoutHashOrSecurityStampChanges; new_password_policy_test.dart |
| AUTH06 | NFR-15 | BLOCKED | Uygulanmamış akış | Şifre değiştirme ve sıfırlama akışında uçtan uca politika | Endpoint/ekran yok; ortak yeni şifre politikası hazır, #2/#10 kapsamı açık |
| AUTH07 | NFR-02 | PASS | HTTP/PG | Refresh rotation/replay, logout, geçersiz/expired JWT | http-auth-ownership.json; CoreAuthenticationPostgresTests; BearerAuthenticationTests |
| AUTH08 | FR-27 | PASS | iOS/widget/PG | Müşteri+çalışan hesabında yetkili bağlam seçimi; tenant/rol sınırları | employee-authenticated.png; ContextAuthorizationPostgresTests; session_navigation_test.dart |
| AUTH09 | NFR-02 | NOT RUN | iOS Keychain | Uygulamayı sonlandırıp yeniden açınca kalıcı normal oturum | Orijinal auth Keychain kaydı korunuyor; E2E MemorySession kullanıyor, native process restart testi yok |
| OWN01 | FR-01 | PASS | HTTP/PG | İşletme alanları/saat dilimi, kaydet-yükle, malformed saatler | BusinessSettingsPostgresTests |
| OWN02 | FR-08 | PASS | PostgreSQL | Saat kısaltma/timezone değişimi mevcut onaylı randevuyu korur | IncompatibleBusinessSettingsLeaveConfirmedBookingAndSettingsIntact; ConcurrentHoursChangeAndBookingCannotBothInvalidateEachOther |
| OWN03 | FR-08 | PASS | PostgreSQL | Açılıştan önce/kapanıştan sonra ret; tam kapanışta bitiş; yerel gün/DST | ServerEnforcesOpeningAndExactClosingIndependentlyOfEmployeeCoverage; BusinessTimezoneDateBoundaryDeterminesClosedDayEvenWhenUtcDayIsOpen; DstGapAndFoldAreValidatedUsingBusinessZoneAndRetryDistinguishesOccurrences |
| OWN04 | FR-08 | PASS | PostgreSQL | Alan kapasitesi, arşiv, kapasite azaltma ve rezervasyon koruması | SchedulingPostgresTests.ConfigurationGuardsKeepExistingReservationsCovered; CapacityTwoAllowsTwoButRejectsThirdAndSameEmployeeCollision |
| OWN05 | FR-06 | PASS | HTTP/PG | Katalog CRUD, kategori fiyatı, yayın durumu, süre ve eski fiyat snapshot | CatalogPostgresTests; CatalogHardeningPostgresTests; ConcurrentPaymentsCannotOverpayAndPriceChangesDoNotRewriteAmounts |
| OWN06 | FR-04,05,28 | PASS | HTTP/PG/widget | Yerel müşteri/araç CRUD, plaka araması ve yetkisiz bağlama engeli | CustomerVehiclePostgresTests; customer_vehicle_widget_test.dart; mevcut eşleşen plaka hesap bağlamıyor |
| EMP01 | FR-11 | PASS | HTTP/PG | Davet oluştur/resend/expire/revoke/kabul; tek üyelik ve rol sınırları | InvitationLifecycleHttpPostgresTests; InvitationPostgresTests |
| EMP02 | FR-08 | PASS | PostgreSQL | Açık+uygun kabul; kapalı+uygun/eksik vardiya ret; iki çalışan ihtiyacı | ClosedDayRejectsAvailableStaffAndShortShiftRejectsOpenBusiness; MultipleRequiredEmployeesAllNeedFullCoverageAndDifferentAreasStillCheckEmployeeConflicts |
| EMP03 | FR-08 | PASS | PostgreSQL | Çakışan çalışan; farklı alan bile olsa ret; uygunluk değişiminde rezervasyon korunur | EmployeeConflictIsRejectedWithSpareAreaCapacityIncludingConcurrentRequests; ConcurrentShiftChangeAndBookingKeepConfirmedWorkCovered |
| EMP04 | FR-11 | NOT RUN | Uygulanmamış yönetim | Tekrarlayan haftalık vardiya, izin/mola, tam çalışan devre dışı bırakma arayüzü | Tarihli uygunluk aralıkları var; daha geniş çalışan yaşam döngüsü #8 açık |
| CUS01 | FR-21 | PASS | HTTP/PG/widget | Kendi araç CRUD, plaka normalizasyonu/duplicate, stale sürüm ve sahiplik | CustomerVehiclePostgresTests; http-auth-ownership.json |
| CUS02 | FR-22 | PASS | HTTP/PG/iOS | İşletme seçimi, yayımlanan hizmet/fiyat; büyük-küçük harfli arama | http-auth-ownership.json; DiscoverBookAndOwnerAgendaKeepOwnershipSeparateAndSafeReplayReturnsCurrentState; customer-confirmed.png |
| CUS03 | FR-23 | PASS | iOS/socket/PG | Araç+hizmet+saat seçimi, onay, tek ortak owner randevusu | ios-live.log; customer-confirmed.png; owner-calendar.png |
| CUS04 | FR-24 | PASS | HTTP/PG | Telefon ve müşteri rezervasyonları ortak çalışan/alan kapasitesinde | CustomerBookingHttpPostgresTests; SchedulingPostgresTests; enumda OwnerPhone ve Customer kaynakları |
| CUS05 | FR-25 | PASS | Deterministik HTTP/PG/widget | 120 dakika tam sınırı, işletme özel cutoff; ret durumunda mevcut rezervasyon | Cutoff testleri CustomerBookingHttpPostgresTests; BusinessSpecificCutoffAndUnconfiguredHoursFailClosed; customer_booking_test.dart |
| CUS06 | FR-25 | PASS | Gerçek socket/PG | Başarısız erteleme zamanı/sürümü korur; açık iptal kaynakları bırakır | http-concurrency.json; SchedulingPostgresTests.ReschedulingAndCancellationCheckVersionsAndReleaseResourcesAtomically |
| CUS07 | NFR-06 | PASS | Gerçek eşzamanlı socket/PG | İki müşteri son çalışan slotu: 201/409, yalnızca 1 randevu ve 4 rezervasyon | http-concurrency.json; aynı anahtar tekrarında aynı ID; değişen payload ret |
| CUS08 | FR-26,28 | PASS | HTTP/PG | Çoklu işletmede kendi araçla rezervasyon; karşı işletme/hesap geçmişi gizli | SameCustomerBooksOwnedVehicleAcrossBusinessesWithoutLeakingEitherHistory; ForeignOwnershipHiddenServiceAndRevokedSessionAreRejected |
| CUS09 | FR-23 | PASS | HTTP/PG | Gizli/inaktif/uyumsuz hizmet, geçmiş saat, dolu kaynak ve yabancı araç ret | CustomerBookingHttpPostgresTests; SchedulingPostgresTests; backend-cases.json |
| CAL01 | FR-07 | PASS | iOS/widget/PG | Müşteri rezervasyonu owner günlük takviminde; haftalık gezinme/pagination widget | owner-calendar.png; scheduling_widget_test.dart; SchedulingHttpPostgresTests |
| WO01 | FR-10,11 | PASS | iOS/socket/PG | Çalışan atanmış listesi; iki sıralı alan/aşama başlat ve bitir | employee-assigned-list.png; employee-completed.png; ios-live.log |
| WO02 | FR-11 | PASS | HTTP/PG | Başlamadan bitirme, yanlış sıra/çalışan, tekrar ve concurrent komutlar | WorkOrderHttpPostgresTests; WorkOrder unit tests |
| WO03 | FR-10 | PASS | HTTP/PG/widget | Duraklat/devam, açık iptal, audit ve sürüm/idempotency | EmployeeExecutesOrderedStagesWithPauseOverdueAuditAndSafeRetries; ConcurrentStageStartsAndCompletionsMutateOnlyOnceAndOwnerCanResolveInterruptedWork |
| WO04 | FR-10 | NOT RUN | Uygulanmamış genişlik | Tek randevuda birden fazla farklı hizmet sepeti; Waiting/Ready özel durumları | Mevcut model tek hizmet ve sıralı aşamalar; desteklenmeyen durumlar zorlanmadı |
| TIME01 | FR-12 | PASS | Gerçek iOS zamanı | Sunucu zamanlı geri sayım; ekranı yeniden oluşturunca ve gerçek background/foreground sonrası sürer | employee-countdown.png; employee-resumed-countdown.png; native-background.json; en az 62 saniye gerçek bekleme |
| TIME02 | FR-12 | PASS | iOS/socket/PG | Gecikti görünümü; owner çakışma uyarısı; otomatik tamamlama/kaydırma yok | employee-overdue.png; owner-warning.png; sonraki randevu start eşitliği API assertion |
| TIME03 | FR-12 | PASS | Kaynak/widget/PG | Saniyelik DB yazımı yerine UI hesaplama; sunucu durumunu yeniden alma | work_order_test.dart; WorkOrderHttpPostgresTests; timer backend timestamp alanlarından hesaplanır |
| FIN01 | FR-14,15 | PASS | iOS/socket/PG | 450 gelir, 150 tahsilat, 100 gider, 50 nakit, 300 alacak | finance-report.png + finance-unpaid-balance.png; ios-live.log; Payment/Expense satırları QA veritabanında |
| FIN02 | FR-14 | PASS | HTTP/PG | Kısmi/tam tahsilat, yöntem, duplicate, reversal, fazla ödeme ve yarış | FinanceHttpPostgresTests; ConcurrentPaymentsCannotOverpayAndPriceChangesDoNotRewriteAmounts |
| FIN03 | FR-15 | PASS | HTTP/PG/widget | Gider kategori/tarih/düzeltme; immutable tarihçe ve rollback | CorrectionsPreserveImmutableHistoryAndAtomicExpenseReplacementIsRetrySafe; FailedExpenseReplacementRollsBackItsAlreadyInsertedReversal |
| FIN04 | FR-15 | PASS | HTTP/PG/widget | Gün/hafta/ay/özel tarih aralığı, decimal ve timezone; kazanılan gelir/nakit ayrımı | LocalDateRangesAreHalfOpenAndMalformedAmountsAndArchivedMethodsFailClosed; finance_test.dart |
| FIN05 | FR-03 | PASS | HTTP/PG/widget | Çalışan/müşteri/başka owner finans erişimi yasak | OnlyCurrentOwnerCanReadOrWriteAndForeignRelationshipsAreRejected; finance navigation owner-only widget tests |
| INT01 | NFR-09 | PASS | PostgreSQL | 71 FK; 0 geçersiz index/constraint; 10 etkin user trigger; geçmiş 11 migration | data-preservation.json; migration SQL regression tüm kataloğu karşılaştırır |
| INT02 | NFR-04 | PASS | Gerçek psql/EF/PG | Schema7→11 generated idempotent SQL iki kez; legacy/catalog drift yok | GeneratedSchema7UpgradeExecutesThroughPsqlAndCanBeRepeatedWithoutDataOrCatalogDrift; sadece disposable şema |
| INT03 | NFR-06,09 | PASS | PostgreSQL | Booking/stage/finance yarışları, transaction rollback, FK/immutability korumaları | SchedulingPostgresTests; WorkOrderHttpPostgresTests; FinanceHttpPostgresTests |
| FAIL01 | NFR-07 | PASS | Ayrı socket API | Ulaşılamayan DB: Türkçe 503 unavailable, yalancı hazır yok; asıl PG durdurulmadı | database-unavailable.json; sadece 5198 hata API süreci sonlandırıldı |
| FAIL02 | NFR-07 | PASS | Widget/adapter | API timeout/bozuk yanıt, offline logout, belirsiz create anahtarıyla güvenli tekrar | api_client_test.dart; customer_booking_test.dart; session_navigation_test.dart; gerçek network kesintisi olarak sunulmaz |
| FAIL03 | NFR-07 | NOT RUN | Native iOS kesinti | Gerçek uygulamada uçuş modu/slow proxy, interrupted-response/reconnect ve process-kill recovery | Socket yarışları ve widget hata testleri geçti; gerçek iOS ağ kesintisi enjekte edilmedi |
| UI01 | NFR-05 | PASS | iPhone 18 Pro | Türkçe login/discovery/onay/takvim/çalışan/timer/finans/geçmiş; framework overflow yok | screenshots/ ve ios-live.log; bu kontrol yürütülen ekranlarla sınırlı |
| UI02 | NFR-05 | PASS | Widget | Küçük ekran, büyük yazı/klavye ve form doğrulaması | auth_ui_test.dart; washflow_theme_test.dart; new_password_policy_test.dart |
| UI03 | NFR-05 | NOT RUN | Diğer cihazlar | Fiziksel iPhone/Android ve ikinci küçük iOS simülatöründe tüm yolculuk | Yalnız iPhone 18 Pro simülatörü kullanıldı |
| LIMIT01 | FR-09,13 | BLOCKED | Planlı kapsam | Walk-in kuyruğu ve müşterinin geç gelme/no-show politikası | Issue #4 açık; iş süresi aşımı uyarısı bu özelliklerin yerine sayılmadı |
| LIMIT02 | FR-20 | BLOCKED | Planlı kapsam | Tam kişisel profil düzenleme ve parola kurtarma | Issue #10/#2 açık; müşteri kayıt/giriş ayrı doğrulandı |
| LIMIT03 | FR-17,18,19 | NOT RUN | MVP dışı | Çalışan analytics, sadakat/abonelik ve otomatik bildirim | Onaylı MVP dışı; yeni özellik eklenmedi |
| LIMIT04 | NFR-10 | NOT RUN | Performans | Tanımlı pilot yükte resmi latency/throughput eşikleri | SRS eşikleri henüz tanımlı değil; bu koşu load benchmark değildir |
| TRACK01 | NFR-08 | BLOCKED | GitHub Projects | Kanban ve milestone doğrudan senkronizasyonu | Projects aracı yok; milestone endpoint bağlayıcı tarafından reddedildi; gh CLI kurulu değil; gerçek OAuth scope doğrulanamadı |

Matris durum sayıları: PASS: 48, NOT RUN: 8, BLOCKED: 4. Bir matris satırı birden fazla otomatik testi gruplayabilir.
