# FINAL DEMO RUNBOOK — 2026-12-01

## Güvenli hedef

Orijinal: `washflow_phase9e_db` /127.0.0.1:5432 — bu QA için salt okunur. İzole: `washflow_qa_20261201_852be3ad4d` /127.0.0.1:55439, container `washflow-final-sprint-tests`. API5199 yalnız bu yeni kopyaya bağlıdır; healthy API’yi gereksiz yeniden başlatma. Port5000 AirPlay içindir. Hiçbir migration komutu orijinale çalıştırılmaz.

Mevcut API süreç kimliği private `/private/tmp/washflow-final-qa-20261201-_zc0rzdu/post-fix-api/qa-api.pid` içindedir. Sağlık:

```sh
curl --fail http://127.0.0.1:5199/health/ready
```

Başlatma gerektiğinde bu makinedeki özel `/private/tmp/washflow_qa_20261201_run.py` scripti manifest’in clone adı/55439/container kontrolünü yapar, secret değerlerini Docker’dan process belleğine alır ve yalnız127.0.0.1:5199’a bind eder. `api <yeni-kanit-klasoru>` alt komutu yeni log dizini ister; önce canlı süreç/port kontrol edilmelidir. API için Development/Memory email ve güvenli rastgele QA JWT kullanılır. Credential/JWT değerlerini terminale veya GitHub’a yazma. Bu host scripti paylaşılan çalıştırılabilir bir deployment aracı değildir.

## Gerçek iOS yeniden üretimi

Manuel kullanım için son durumda iPhone welcome ekranında ayrı QA secure-storage anahtarıyla açık bırakıldı. Yerel entrypoint `/private/tmp/washflow-final-qa-20261201-_zc0rzdu/qa_entry_20261201.dart`; mevcut uygulama bileşimini kullanır, yalnız API5199 kabul eder, normal demo auth anahtarına dokunmaz. Gerekirse mobile dizininden `flutter run --no-pub -d B46C9E93-8E89-47E1-AA7F-DA92D7C7987C -t /private/tmp/washflow-final-qa-20261201-_zc0rzdu/qa_entry_20261201.dart --dart-define=API_BASE_URL=http://127.0.0.1:5199` ile çalıştırılır. Var olan parola yalnız cihazda manuel girilir; tüm auth yazmaları izole kopyaya gider. Entry kaynak arşivi ve host capture runner kanıt klasöründedir; /private/tmp kalıcı bir deployment konumu değildir.

Önce doğru API/clone kimliği/health doğrulanır. iPhone18Pro mevcut cihazını silmeden boot et. Normal `lib/main.dart` uygulamasını QA URL’siyle açma: standart auth storage anahtarı mevcut demo session’ını içerir. Harness özel MemorySession kullanır ve URL5199 dışında durur.

```sh
cd /Users/barisgundogdu/Developer/WashFlow/mobile
flutter test integration_test/final_sprint_live_test.dart \
  -d B46C9E93-8E89-47E1-AA7F-DA92D7C7987C --no-pub \
  --dart-define=FINAL_SPRINT_API_URL=http://127.0.0.1:5199 \
  --dart-define=FINAL_QA_PREFIX=QA-20261201 --reporter expanded
```

Gerçek OS background kontrolü/screenshot host runner’ı `/private/tmp/washflow_qa_20261201_ios.py <yeni-klasor>` ile yapılır. `LIVE_BACKGROUND` işaretinde Safari about:blank açılır,2sn sonra aynı çalışan WashFlow öne getirilir; ekran/assertion doğrulanır. Runner olmadan yalnız Dart komutu bu ek OS eylemini yapmaz; native background PASS yeniden üretmek için host runner gerekir. LIVE_CAPTURE işaretleri parola ekranından sonra simctl screenshot alır. Süre testinin en az62sn gerçek beklemesi normaldir. Harness Europe/Istanbul gün sonunda son10dk içinde çalıştırılmamalıdır; saat seçimi bilinçli yakın gelecektir.

## Kontrol sırası

1. QA owner/customer/employee API kaydı ve Memory e-posta doğrulaması; gerçek giriş formundan üç rol.
2. Customer: işletme, kendi araç, yayımlanan450TL hizmet, uygun saat, açık onay.
3. Owner: aynı rezervasyon takvimde; yanlış kapalı saat değişimi ret ve mevcut randevu koruması; iş emri API hazırlığı.
4. Employee: yetkili çalışan bağlamı, Atanan işlerim, ilk aşama başlat, sayaç; background/foreground;62sn sonra gecikme.
5. Owner: çakışma uyarısı ve sonraki randevu aynı saatte; employee iki aşamayı açık komutla bitirir.
6. Owner:150TL ödeme,100TL gider, gelir450/nakit50/alacak300; customer tamamlanmış geçmişi.
7. Testler yalnız yeni QA aktörlerini logout eder; tarihçe ve fixture’lar izole DB’de kalır. Silme/DB reset cleanup yoktur. Supplemental yarışın son iki randevusu API ile iptal edilip kaynak bırakma doğrulanmıştır.

## Regresyonlar

Backend: `dotnet test backend/WashFlow.sln --no-restore -m:1 -nr:false`. Gerçek PG testleri için WASHFLOW_TEST_POSTGRES yalnız disposable `washflow_final_test` /55439 olmalıdır; secret değeri komut satırına/loga yazılmaz. WASHFLOW_TEST_PSQL_CONTAINER=washflow-final-sprint-tests gerçek psql SQL regresyonunu etkinleştirir. Private `washflow_qa_20261201_run.py backend <yeni-klasor>` güvenli env yüklemesini sağlar. Test fixture’ları yalnız benzersiz disposable şemalar oluşturur/siler; uygulamanın public şeması hedeflenmez.

Flutter: `flutter analyze --no-pub`, `flutter test --no-pub`; repo kökünde `git diff --check`. Yeni şifre sınırları12–1024; var olan kısa şifre girişlerinde minimum kontrolü yok. Şifre reset/change ekranı bulunmadığından bunları gösterim adımı diye ekleme.

## GitHub/Kanban manuel eşitleme

- [ ] Issue25: fix PR review/merge beklerken DOING; CI/acceptance kanıtı ekli, hedef dalda merge edilmeden DONE deme.
- [ ] #6/#7/#11: mevcut kapalı modüllere güncel QA kanıtını iliştir; doğrulanmış kapsamlarını DONE tut.
- [ ] #2/#10: parola kurtarma/profil kalanlarını açık tut.
- [ ] #4: telefon/self-service/conflict kısmı doğrulandı; walk-in/geç geliş eksik, tüm issue’yu DONE yapma.
- [ ] #8: davet/tarihli uygunluk var; tüm çalışan yaşam döngüsünü DONE yapma.
- [ ] ProjectsV2 read/write ve mevcut board kimliğini yetkili kullanıcıyla doğrula. Bağlayıcıda Projects aracı yok, milestone GET reddedildi, gh kurulu değil; gerçek OAuth kapsamı bilinmiyor. Eksik iznin kesin project scope olduğu ölçülmeden iddia etme.

Orijinal kayıtlar/hesaplar/yedekler veya deployment için yeni bir yazma talebi gelirse bu runbook otomatik izin vermez. Merge için de ayrı açık onay gerekir.
