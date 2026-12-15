# Genuine iOS evidence and cleanup incident

15 Aralık 2026. Kaynak tabanı: `41e9714afe8649a348c098515ba5dc1cf75e9346`; hedef `feature/phase10-ui-ux`. Bu paket yeni odaklı PR içindir; eski yerel kanıtlar değiştirilmedi.

15 Aralık son iki temiz test gerçek iPhone18Pro simülatöründe, gerçek HTTP/API/PostgreSQL ile geçti:booking→owner calendar→ordered employee stages→server countdown/background/resume/overdue/completion→payment/expense/report/history ve ayrı süreçte production.main/reopen/refresh. Sonuç450 gelir/150 tahsilat/100 gider/50 nakit denge/300 alacak TRY. Android cihaz testi yapılmadı; video kaydedilmiş değildir.

Employee detail testin bir bölümünde gerçek WorkOrderDetailScreen'e doğrudan bağlanır; her geçişin production router'da tıklandığı iddia edilmez. Son ekran ve reopen production entrypoint kullanır. Production Flutter source değişmedi.

İlk test varsayılan Flutter cleanup nedeniyle uygulamayı kaldırdı; eski launcher Keychain değeri daha sonra null okundu. İlk çalışma öncesi varlık kaydı olmadığı için eski token'ın aynen korunduğu kanıtlanamaz. Mevcut private QA hesabıyla normal giriş yapılarak yeni QA oturumu kuruldu; parola/hash/JWT/account/Keychain reset yapılmadı. Original 5432 hesabına giriş yapılmadı. Son iki test --no-uninstall ile geçti. İlk cleanup'lı PASS ve koruma kontrolü başarısızlığı temiz iki test sayısına dahil değildir.

Yeni kalıcı runner komuta her iki phase için --no-uninstall ekler; iki phase ayrıca6 guard testiyle korunur. Implicit recovery phase yoktur. Reopen mevcut fixture'ı kullanır, booking/ödeme/gider tekrarlamaz; full flow açık --create-new-fixtures ve yeni private state gerektirir. Kalıcı checkout'tan yeni reopen sonucu PR açıklamasında ayrıca raporlanır; önceki iki native test yeniden çalışmış gibi sayılmaz.

[Incident](evidence/native-cleanup-incident.json), [müşteri onayı](evidence/customer-confirmed.png), [overdue uyarısı](evidence/owner-overdue-warning.png), [finans](evidence/finance-and-receivables.png).

## Kalıcı kaynak doğrulaması

Kalıcı worktree/toolchain üzerinde audited restore/build,31safetytest ve son Flutter analyze geçti. Mevcut fixture ile yeni gerçek iPhone reopen geçti; uygulama kurulu kaldı. [Review](PERSISTENCE_REVIEW.md), [kanıt](evidence/persistent-reopen.json). Bu yeni kontrol rezervasyon/ödeme/gideri tekrarlamaz; önceki iki demo fazı ayrı kalır.
