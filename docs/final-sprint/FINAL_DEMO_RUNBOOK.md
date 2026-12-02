# FINAL DEMO RUNBOOK — 2026-12-02

## Sürüm ve güvenli hedef

Entegre uygulama: `feature/phase10-ui-ux`, `84d9a7d44c640bebc325b91035fd5bad91a0c285`; [entegrasyon CI](https://github.com/barisgundogdu/WashFlow/actions/runs/46839718536). Doğrulanan launcher kaynak commit’i: `9af764a62f602765d6a3557c8cebab3a2f38d81f`; [PR #30](https://github.com/barisgundogdu/WashFlow/pull/30), `codex/final-demo-launcher`. Sonraki kanıt/dokümantasyon commit’leri PR head’inde izlenir; otomatik merge yoktur. [Launcher push CI](https://github.com/barisgundogdu/WashFlow/actions/runs/46846606220), [PR CI](https://github.com/barisgundogdu/WashFlow/actions/runs/46846680793); bu bağlantıların güncel sonucunu PR Checks üzerinden doğrulayın. Bu runbook, launcher v2 kaynakları bulunan checkout içindir.

QA: `<QA_DATABASE_FROM_PRIVATE_CONFIG>`, `127.0.0.1:55440`, schema 11. Container `<QA_CONTAINER_FROM_PRIVATE_CONFIG>`; cluster `<QA_CLUSTER_ID_FROM_PRIVATE_CONFIG>`; kalıcı volume `<QA_VOLUME_FROM_PRIVATE_CONFIG>`. Tam container ID özel config içinde ayrıca sabitlenmiştir.

Orijinal `washflow_phase9e_db:5432` kullanılmaz; eski 55439 reddedilir. Migration/reset/restore komutu çalıştırmayın. Simülatör veya Keychain silmeyin.

## Başlatma ve kapatma

Launcher v2 checkout kökünde, Docker Desktop açıkken:

```sh
# Yer tutucuyu mevcut doğrulanmış repo dışı QA config dosyanızın mutlak yoluyla değiştirin.
export WASHFLOW_QA_CONFIG="/absolute/private/qa-runtime.json"
python3 scripts/demo_launcher.py check --config "${WASHFLOW_QA_CONFIG:?Özel QA config yolunu seçin}"
python3 scripts/demo_launcher.py start --config "${WASHFLOW_QA_CONFIG:?Özel QA config yolunu seçin}"
curl --fail http://127.0.0.1:5080/health/ready
python3 scripts/demo_launcher.py status --config "${WASHFLOW_QA_CONFIG:?Özel QA config yolunu seçin}"
```

Mevcut iPhone 18 Pro kullanılır. Flutter URL'si loopback 5080; QA oturumu ayrı secure-storage scope'tadır. Tekrarlı start sağlıklı sahipli süreçleri yeniden kullanır. API portu doluysa başka süreci kapatmadan açık hata verir.

Sunum sonunda:

```sh
python3 scripts/demo_launcher.py stop --config "${WASHFLOW_QA_CONFIG:?Özel QA config yolunu seçin}"
```

Bu işlem yalnız launcher'a ait API/Flutter/Runner'ı kapatır; PostgreSQL, volume, kayıtlar ve Keychain korunur. Kaynak değişince önce stop, sonra start gerekir.

## Sunum sırası

Yeni ve açıkça işaretlenmiş `QA SUNUM` fixture'larını kullanın. Giriş bilgileri yalnız kullanıcıya özel `<PRIVATE_QA_RUNTIME_DIRECTORY>/presentation-accounts.json` dosyasındadır; sohbete, ekrana veya rapora kopyalamayın. Mevcut TEST WASH kayıtlarına yazmayın.

1. Owner: `İşletme sahibi`, `Planlama ve randevular`; QA rezervasyonu ve `34 SUNUM 27` görünür. `Finans yönetimi` rapor ekranını açar. Bu yeni fixture'da tahsilat/gider henüz yoktur.
2. Çıkış yapıp QA worker hesabına giriş: rol seçiminden `Müşteri`; `Randevularım ve işletmeler` içinde aynı rezervasyon görünür. Yeni rezervasyon gerekiyorsa yalnız QA işletmesini seçin.
3. `Hesap değiştir` ile QA işletmesinin `Çalışan` rolü; `Atanan işlerim` içinde sunum iş emri görünür. Aşamayı başlatmak/bitirmek QA verisini değiştirir; sunumda bilinçli yapın.
4. Uygulamayı tamamen kapatıp tekrar açın: QA oturumu korunur, yetkili rol seçimi gelir. Finans için tekrar owner hesabını kullanın.

Sayaç, gecikme, ödeme/gider ve çalışan devre dışı bırakma kapsamlı P1 testlerinde ayrıca doğrulanmıştır; bu launcher smoke testinin kapsamı gezinme, gerçek giriş, roller ve kalıcı oturumdur. Henüz yapılmamış bir sunum işlemini yapılmış diye raporlamayın.

## Acil kurtarma

- Docker kapalıysa Docker Desktop'ı açın, `check` tekrarlayın. Launcher hiçbir DB/container/volume oluşturmaz. Orijinal PostgreSQL container'ını restart etmeyin.
- Kimlik/volume/migration uyuşmazsa durun; config'i rastgele canlı değere güncellemeyin. Doğrulanmış restore manifest'iyle araştırma gerekir.
- Port 5080 başka süreçteyse `lsof -nP -iTCP:5080 -sTCP:LISTEN` ile sahibini belirleyin. Bilinmeyen süreci öldürmeyin, başka DB'ye geçmeyin.
- Launcher'a ait API başarısızsa özel logu yerelde inceleyin; `stop`, `check`, `start` kullanın. Parola/JWT'yi logdan paylaşmayın.
- Yönetilmeyen eski QA Runner açıksa yalnız ilgili WashFlow uygulamasını kapatın; simülatör erase/uninstall veya Keychain reset kullanmayın.

## Sınırlar ve takip

Yerel loopback Development/Memory email ortamıdır; üretim deployment değildir. Kalıcı volume yedek yerine geçmez; mevcut doğrulanmış yedekler korunur. Linux CI native iOS testi çalıştırmaz; gerçek iPhone simülatörü kanıtı yerel rapordadır. GitHub Projects yazma aracı mevcut değilse Kanban güncellendi denmez; Issue #27 doğrulanmış launcher PR review aşamasında DOING önerilir. SRS'deki parola kurtarma/profil ve diğer açık kapsamlar tamamlanmış sayılmaz.

## Dokümantasyon gizliliği

Gerçek QA database/container/cluster/volume kimlikleri ve makineye özel runtime yolu yayımlanmaz; `<...FROM_PRIVATE_CONFIG>` alanlarını yalnız mevcut özel config içinden yerelde okuyun. Config dosyasını değiştirmeyin veya terminale dökmeyin. Bu belge ileriye dönük arındırılmıştır; önceki commit’lerdeki operasyonel kimlikler Git geçmişinde erişilebilir kalabilir. History rewrite yapılmamıştır.
