# Database integrity and preservation

15 Aralık 2026. Kaynak tabanı: `41e9714afe8649a348c098515ba5dc1cf75e9346`; hedef `feature/phase10-ui-ux`. Bu paket yeni odaklı PR içindir; eski yerel kanıtlar değiştirilmedi.

Mevcut private manifest exact container ID, cluster, persistent local volume, data directory, loopback55440mapping ve11 migration geçmişiyle doğrulandı. İsim/port tek başına kimlik kanıtı sayılmadı. Operasyonel kimlikler bu PR'da yayımlanmaz.

15 Aralık katalog:33application table+EFmetadata=34table,71FK,139index,10usertrigger;0invalidindex/unvalidatedconstraint/disabledtrigger. Backend testlerinden sonra legacy public satırlar birebir aynı; native fixture yazmaları sonrasında da bütün eski satırlar korunmuştu. Son fixture2 appointment/1 work order/1 payment/1 expense içerir. Yeni sentetik satırlar, eski kayıtların silinmesi/resetlenmesi değildir.

Kalıcılaştırma çalışmasında mevcut PostgreSQL'e migration uygulanmaz. Hosted CI'nın disposable PostgreSQL servisi, mevcut test suite'inin kendi test şemalarını kullanır; bu orijinal/QA public schema migration değildir. Protected host5432 veya eski55439 application test hedefi değildir. Container/volume/backups reset/delete/restart yoktur. Readiness yeniden doğrulanırken aynı private manifest kullanılır; fallback veya otomatik restore yoktur.

Private config ve önceki account dosyası hash kontrolünde aynıydı. Native uninstall istisnası filesystem/Keychain açısından ayrıca [iOS raporunda](IOS_FINAL_SMOKE_REPORT.md) açıklanır; DB korumasıyla karıştırılmamalıdır.
