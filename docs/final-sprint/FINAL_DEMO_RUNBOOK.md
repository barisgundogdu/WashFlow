# FINAL DEMO RUNBOOK — 2026-12-02

## Sürüm ve güvenli hedef

Entegre uygulama: `feature/phase10-ui-ux`, `84d9a7d44c640bebc325b91035fd5bad91a0c285`; [entegrasyon CI](https://github.com/barisgundogdu/WashFlow/actions/runs/46839718536). Doğrulanan launcher kaynak commit’i: `9af764a62f602765d6a3557c8cebab3a2f38d81f`; [PR #30](https://github.com/barisgundogdu/WashFlow/pull/30), `codex/final-demo-launcher`. Sonraki kanıt/dokümantasyon commit’leri PR head’inde izlenir; otomatik merge yoktur. [Launcher push CI](https://github.com/barisgundogdu/WashFlow/actions/runs/46846606220), [PR CI](https://github.com/barisgundogdu/WashFlow/actions/runs/46846680793); bu bağlantıların güncel sonucunu PR Checks üzerinden doğrulayın. Bu runbook, launcher v2 kaynakları bulunan checkout içindir.

QA: `washflow_qa_p1_20261202_ce7e0a23`, `127.0.0.1:55440`, schema 11. Container `washflow-p1-qa-20261202-ce7e0a23`; cluster `7714608068893929515`; kalıcı volume `washflow-p1-qa-data-20261202-ce7e0a23`. Tam container ID özel config içinde ayrıca sabitlenmiştir.

Orijinal `washflow_phase9e_db:5432` kullanılmaz; eski 55439 reddedilir. Migration/reset/restore komutu çalıştırmayın. Simülatör veya Keychain silmeyin.

## Başlatma ve kapatma

Launcher v2 checkout kökünde, Docker Desktop açıkken:

```sh
python3 scripts/demo_launcher.py check --config "$HOME/Library/Application Support/WashFlow/Runtime/launcher-v2-20261202-ce7e0a23/qa-runtime.json"
python3 scripts/demo_launcher.py start --config "$HOME/Library/Application Support/WashFlow/Runtime/launcher-v2-20261202-ce7e0a23/qa-runtime.json"
curl --fail http://127.0.0.1:5080/health/ready
python3 scripts/demo_launcher.py status --config "$HOME/Library/Application Support/WashFlow/Runtime/launcher-v2-20261202-ce7e0a23/qa-runtime.json"
```

Mevcut iPhone 18 Pro kullanılır. Flutter URL'si loopback 5080; QA oturumu ayrı secure-storage scope'tadır. Tekrarlı start sağlıklı sahipli süreçleri yeniden kullanır. API portu doluysa başka süreci kapatmadan açık hata verir.

Sunum sonunda:

```sh
python3 scripts/demo_launcher.py stop --config "$HOME/Library/Application Support/WashFlow/Runtime/launcher-v2-20261202-ce7e0a23/qa-runtime.json"
```

Bu işlem yalnız launcher'a ait API/Flutter/Runner'ı kapatır; PostgreSQL, volume, kayıtlar ve Keychain korunur. Kaynak değişince önce stop, sonra start gerekir.

## Sunum sırası

Yeni ve açıkça işaretlenmiş `QA SUNUM` fixture'larını kullanın. Giriş bilgileri yalnız kullanıcıya özel `~/Library/Application Support/WashFlow/Runtime/launcher-v2-20261202-ce7e0a23/presentation-accounts.json` dosyasındadır; sohbete, ekrana veya rapora kopyalamayın. Mevcut TEST WASH kayıtlarına yazmayın.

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
