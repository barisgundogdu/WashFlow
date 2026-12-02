# Güvenli yerel QA demo launcher

Issue #27. macOS, Python 3.9+, Docker CLI, .NET 10, Flutter ve Xcode/simctl gerekir. Launcher yalnız açıkça seçilen, önceden restore edilip doğrulanmış izole QA ortamını çalıştırır. Database yaratma, restore, migration, seed veya reset yapmaz.

## Özel v2 yapılandırma

Container adı veya port tek başına kimlik kanıtı değildir. Repo dışındaki kullanıcıya özel JSON (0600, üst klasör 0700) şu pinleri içerir: QA database adı, loopback host/port, tam container ID, PostgreSQL system identifier, kalıcı Docker volume adı, PGDATA ve sıralı migration ID listesi. PostgreSQL bağlantı bilgileri, mevcut JWT signing key ve ayrı QA Keychain scope aynı özel dosyada kalır. Bunları Git'e veya komut satırına yazmayın.

Yeni kayıt yalnız gözden geçirilmiş restore manifest'i ve aynı QA hedefine ait mevcut özel secrets kaynağıyla yapılır:

```sh
python3 scripts/demo_launcher.py init-qa \
  --manifest /absolute/private/verified-restore-manifest.json \
  --secrets /absolute/private/existing-qa-runtime.json \
  --runtime /absolute/private/new-runtime-directory
```

Manifest alanları: `database`, `host`, `port`, `container`, `containerId`, `cluster`, `volume`, `migrations`. JWT key ve scope mevcut secrets kaynağından korunur. Canlı ortam doğrulanmadan dosya oluşturulmaz; mevcut runtime üzerine yazılmaz. Eski v1 config sessizce yükseltilmez. Herhangi bir kimlik değişikliği yeniden araştırma ve doğrulanmış manifest gerektirir; canlı sunucuyu otomatik güvenilir kabul etmez.

`washflow_phase9e_db`, port 5432 ve eski 55439 açıkça reddedilir. API sabit loopback 5080 kullanır. Yanlış hedefe fallback yoktur. Kalıcı local named volume, container ID, port mapping ve gerçek salt okunur TCP PostgreSQL sorgusu ile cluster/DB/PGDATA/11 migration eşleştirilir. Tmpfs, bind mount ve PGDATA altındaki gölge mount kabul edilmez.

## Çalıştırma

Repo kökünde:

```sh
# Yer tutucuyu mevcut doğrulanmış repo dışı QA config dosyanızın mutlak yoluyla değiştirin.
export WASHFLOW_QA_CONFIG="/absolute/private/qa-runtime.json"
python3 scripts/demo_launcher.py check --config "${WASHFLOW_QA_CONFIG:?Özel QA config yolunu seçin}"
python3 scripts/demo_launcher.py start --config "${WASHFLOW_QA_CONFIG:?Özel QA config yolunu seçin}"
python3 scripts/demo_launcher.py status --config "${WASHFLOW_QA_CONFIG:?Özel QA config yolunu seçin}"
python3 scripts/demo_launcher.py stop --config "${WASHFLOW_QA_CONFIG:?Özel QA config yolunu seçin}"
```

Yalnız API için `start --api-only` kullanın. Flutter mevcut iPhone 18 Pro'da normal `lib/main.dart` ile `API_BASE_URL=http://127.0.0.1:5080` ve ayrı QA secure-storage scope kullanır. Orijinal Keychain anahtarı temizlenmez. JWT anahtarı her başlatmada değişmez; refresh ve fixture yazmaları yalnız QA database'e gider.

## Süreç güvenliği

Port 5080 başka süreçteyse launcher onu öldürmez veya sahiplenmez. Kendi sağlıklı API/Flutter süreçlerini PID, process birth, komut, kaynak/config fingerprint ve Runner eşleşmesiyle yeniden kullanır. Başka Runner açıksa durur. Kaynak/config değiştiyse açık `stop`, ardından `start` gerekir. Başlatma kilidi kopya süreçleri engeller; state atomik ve özel izinlerle yazılır.

`stop` yalnız sahipliği doğrulanmış süreçlere SIGTERM gönderir ve kapanışı bekler. PostgreSQL'i durdurmaz, Keychain temizlemez veya dosya silmez; Docker kapalıyken de kendi süreçlerini kapatabilir. Zaman aşımında force kill yapmaz. API başlangıcı başarısızsa yalnız yeni oluşturduğu sahipli süreç durdurulur. Türkçe hata mesajları provider detayları veya secrets göstermez. API/Flutter logları özel runtime klasöründedir; doğrudan paylaşmayın.

## Doğrulama

`python3 -m unittest discover -s scripts/tests -v`: 25 güvenlik testi. Gerçek ortam testleri ayrıca ilk/tekrarlı API açılışı, olumsuz config'ler, güvenli kapanış ve yalnız QA Docker container'ının restart sonrası aynı cluster/volume/veriyle geri gelmesini doğrular. Güncel native ve sunum sonuçları launcher recovery raporunda kaydedilir. Testler otomatik deployment veya PR merge yetkisi vermez.

## Dokümantasyon gizliliği

Gerçek QA database/container/cluster/volume kimlikleri ve makineye özel runtime yolu yayımlanmaz; `<...FROM_PRIVATE_CONFIG>` alanlarını yalnız mevcut özel config içinden yerelde okuyun. Config dosyasını değiştirmeyin veya terminale dökmeyin. Bu belge ileriye dönük arındırılmıştır; önceki commit’lerdeki operasyonel kimlikler Git geçmişinde erişilebilir kalabilir. History rewrite yapılmamıştır.
