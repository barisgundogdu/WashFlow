# Scheduling contradiction matrix

15 Aralık 2026. Kaynak tabanı: `41e9714afe8649a348c098515ba5dc1cf75e9346`; hedef `feature/phase10-ui-ux`. Bu paket yeni odaklı PR içindir; eski yerel kanıtlar değiştirilmedi.

15 Aralık ön-PR adayında16/16 gerçek PostgreSQL senaryosuPASS. Aşağıdaki metotlar tam209integration suite'inde çalıştı. Yeni PR head'i için hosted CI ayrıca doğrulanmalıdır.

| ID | Koşul | Beklenen | Gerçek / test |
|---|---|---|---|
| A | Açık işletme + uygun çalışan + uygun alan | Diğer kurallar da sağlansa kabul | PASS; `CreatePersistsSnapshotsReservationsEventsAndOriginalRetryAfterLifecycleAndCatalogChanges` |
| B | İşletme açık, çalışan meşgul; ek kapasite yok | resourceConflict; kayıt yok | PASS; `EmployeeConflictIsRejectedWithSpareAreaCapacityIncludingConcurrentRequests` |
| C | İşletme kapalı, çalışan uygun | outsideHours; kayıt yok | PASS; `ClosedDayRejectsAvailableStaffAndShortShiftRejectsOpenBusiness` |
| D | İşletme açık, çalışan vardiya dışında | resourceConflict; kayıt yok | PASS; `ClosedDayRejectsAvailableStaffAndShortShiftRejectsOpenBusiness` |
| E | Çalışan uygun, alan kapasitesi dolu | resourceConflict; kayıt yok | PASS; `CapacityTwoAllowsTwoButRejectsThirdAndSameEmployeeCollision` |
| F | İki uygun çalışan ve kapasitesi bir alan | Alan kapasitesi aşılmaz; çalışan kapasitesi yetersizliğiyle karışmaz | PASS; `TwoCustomersWithDifferentVehiclesAndTwoEmployeesCannotOverbookLastAreaSlot` |
| G | İki farklı customer, farklı owned araçlar, iki çalışan ve tek alan slotu | Tam bir Created ve bir resourceConflict; tek appointment ve tek receipt | PASS; `TwoCustomersWithDifferentVehiclesAndTwoEmployeesCannotOverbookLastAreaSlot` |
| H | Confirmed booking sonrası uyumsuz hours edit | Edit reddi; randevu/settings/event/reservation aynı | PASS; `IncompatibleBusinessSettingsLeaveConfirmedBookingAndSettingsIntact` |
| I | Confirmed booking sonrası uyumsuz shift edit | availabilityInUse; rezervasyon korunur | PASS; `ConfigurationGuardsKeepExistingReservationsCovered`, `ConcurrentShiftChangeAndBookingKeepConfirmedWorkCovered` |
| J | Business timezone ile UTC günü farklı | Business günü/saat dilimi doğru uygulanır | PASS; `BusinessTimezoneDateBoundaryDeterminesClosedDayEvenWhenUtcDayIsOpen`, `DstGapAndFoldAreValidatedUsingBusinessZoneAndRetryDistinguishesOccurrences` |
| K | Randevu closing sınırında | Kapanışta biten kabul; kapanıştan sonra biten ret | PASS; `ServerEnforcesOpeningAndExactClosingIndependentlyOfEmployeeCoverage` |
| L | Sıralı aşamalar, farklı çalışan/alan | Her aşama yalnız kendi aralığında reserve | PASS; `StagedBookingReservesEachAreaAndRequiredEmployeesOnlyForItsOwnInterval` |
| M | Aktif iş tahmini süreyi aşıyor | Aktif kalır; sonraki iş sessiz taşınmaz/tamamlanmaz | PASS; `EmployeeExecutesOrderedStagesWithPauseOverdueAuditAndSafeRetries`, `OverdueWorkBlocksSameEmployeeButDoesNotDoubleCountAreaAndExplicitCancelReleasesExecution` |
| N | Aktif/gelecek işi olan çalışan deactivate | Açık çözüm olmadan ret, kayıtlar korunur | PASS; `FutureAssignmentBlocksDeactivationWithoutChangingAppointmentReservationsOrFinance`, `OverdueWorkBlocksAfterPlannedReservationsEndAndExplicitCancellationAllowsDeactivation` |
| O | Booking ile deactivation aynı anda | Geçersiz assignment üreten iki başarı olamaz | PASS; `ConcurrentBookingAndDeactivationCannotBothInvalidateConfirmedWork` |
| P | Customer ve owner rezervasyon yolları | Ortak kaynak kuralları; aynı son kaynağa iki başarı yok | PASS; `ConcurrentOwnerAndCustomerCannotDoubleBookEmployeeEvenWithSpareAreaCapacity` |

[Makine kaydı](evidence/scheduling-matrix-results.json). F/G testi bağımsız PostgreSQL bağlantılarını barrier ile doğrular; tam1Created/1Conflict,1appointment,2aktifreservation,1receipt bekler. Beklenen assertion zayıflatılmadı.
