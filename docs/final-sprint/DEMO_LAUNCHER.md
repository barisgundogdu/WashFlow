# Güvenli yerel QA demo launcher

Issue #27. `scripts/demo_launcher.py`, macOS/Python3.9+, Docker CLI, .NET10, Flutter ve Xcode/simctl kullanır. Mevcut iPhone18Pro ve port5080. İlk sürüm yalnız önceden doğrulanmış izole QA kopyasını çalıştırır; `washflow_phase9e_db` açıkça reddedilir. Yeni DB yaratma/restore, migration, seed veya reset komutu içermez.

## Mevcut özel yapılandırmayla kullanım

Repo kökünde:

```sh
python3 scripts/demo_launcher.py check --config "$HOME/Library/Application Support/WashFlow/Runtime/reliability-qa-20261201-7_67vjq5/qa-runtime.json"
python3 scripts/demo_launcher.py start --config "$HOME/Library/Application Support/WashFlow/Runtime/reliability-qa-20261201-7_67vjq5/qa-runtime.json"
python3 scripts/demo_launcher.py status --config "$HOME/Library/Application Support/WashFlow/Runtime/reliability-qa-20261201-7_67vjq5/qa-runtime.json"
```

Yalnız API için `start` sonuna `--api-only` eklenir. Flutter `API_BASE_URL=http://127.0.0.1:5080` ve ayrı QA Keychain scope ile başlar. iOS simülatöründe localhost aynı makineye gider. `stop --config ...` yalnız launcher'ın kaydettiği PID/başlangıç zamanı/komutu eşleşen QA API, Flutter ve Runner süreçlerini durdurur; PostgreSQL'i durdurmaz, dosya/DB silmez.

Yapılandırma repo dışında özel klasörde0700, dosya0600. Mevcut güvenli Docker QA kimlik bilgileri okunup environment üzerinden aktarılır; persistent rastgele48-byte Base64 JWT anahtarı yalnız bu özel dosyada kalır. Anahtar her restart'ta değişmez. Parola/token/key komut satırına, rapora veya Git'e yazılmaz. Loglar özel runtime klasöründe0600; paylaşmadan önce redakte edilmelidir. API'nin Memory e-posta provider'ı yalnız loopback Development QA içindir; gerçek e-posta veya üretim değildir.

## Başka bir doğrulanmış QA kopyası için ilk kurulum

`init-qa --manifest <özel-doğrulanmış-QA-manifest.json> --runtime <yeni-repo-dışı-özel-klasör>`; klasör daha önce var olmamalı. Manifest `clone`, `clonePort`, `cloneContainer`, `migrations` içerir. Bu örnek port55439 ve `washflow-final-sprint-tests` container'ı ile sınırlandırılmıştır. Kimlik, cluster ID, Docker loopback mapping, canlı11 migration ID'si ve kaynak migration dosyaları aynı değilse durur. Varsayılan/orijinal DB'ye fallback yok; Docker/DB kapalıysa açık hata verir, otomatik oluşturmaz.

## Süreç güvenliği ve doğrulama

- Port5080 başka süreçteyse ne öldürür ne yeniden kullanır. Kendi sağlıklı API'sini aynı kaynak/config fingerprint ve process-birth eşleşmesinde yeniden kullanır.
- Kaynak/config değişmişse eski süreci sessizce kullanmaz: açık stop, sonra start gerekir. Mevcut başka uygulama/simülatör Runner'ı varsa kapatmaz; `--api-only` veya o QA uygulamasını elle kapatma önerir.
- Dosya kilidi eşzamanlı start'ları serileştirir. Yeniden start API/Flutter kopyası oluşturmaz.
- Her check/start/status DB kimliğini salt okunur SQL ile doğrular. Secret/config/state dosyası izinleri ve symlink kontrolü var.
- Gerçek çalıştırma: init, check, API-only start, ikinci API reuse, native testler sonrasında tam Flutter start ve ikinci start/status kaydı yeni kanıt klasöründedir. Unit güvenlik testleri8 PASS; `python3 -m unittest discover -s scripts/tests -v`.

Bu launcher bağımsız employee PR'sini birleştirmez. İki PR ayrı ayrı onaylandıktan sonra kaynak sürümü değişeceğinden aynı QA runtime için launcher'a ait süreçleri kontrollü stop/start ile yenileyin. Sunumdan önce QA hesabıyla elle giriş ve dar smoke kontrolü yapın; şifreyi sohbete/loga yazmayın.
