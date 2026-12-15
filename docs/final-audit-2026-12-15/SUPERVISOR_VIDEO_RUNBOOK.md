# Supervisor video runbook — persistent P0 source

15 Aralık 2026. Baseline `41e9714afe8649a348c098515ba5dc1cf75e9346`. Use the reviewed `codex/persist-p0-supervisor` PR checkout; merge into the integration branch is not yet authorized. No production deployment is implied.

## Persistent source and toolchain

Keep this branch in a persistent worktree. From that worktree, verify `git branch --show-current` and `git rev-parse HEAD` against the PR. Do not use an old checkout's launcher to manage another checkout's processes.

Install the official, hash-verified SDK 10.0.405/.NET 10.0.16 in a persistent user toolchain directory. The existing local installation uses the portable convention below; no system SDK replacement is required:

```sh
export WASHFLOW_DOTNET_ROOT="$HOME/Library/Application Support/WashFlow/Toolchains/dotnet-10.0.405"
export DOTNET_ROOT="$WASHFLOW_DOTNET_ROOT"
export PATH="$WASHFLOW_DOTNET_ROOT:$PATH"
# Select the EXISTING private0600 QA config path; never print its contents.
export WASHFLOW_QA_CONFIG="/absolute/private/qa-runtime.json"
python3 scripts/demo_launcher.py check --config "$WASHFLOW_QA_CONFIG"
python3 scripts/demo_launcher.py status --config "$WASHFLOW_QA_CONFIG"
python3 scripts/demo_launcher.py start --config "$WASHFLOW_QA_CONFIG"
```

The config already pins container, cluster, local persistent volume, data directory and11 migration IDs. Only host 55440 is used. On an identity/source mismatch, stop and investigate; no fallback, migration, restore or reset. Existing JWT signing key, accounts and config remain unchanged. Unknown processes are not killed. Switching checkouts requires the old checkout's owned launcher stop, then the reviewed checkout's start; no Docker restart.

## Evidence and fixture boundaries

Pre-PR15December evidence:472 backend(263 unit+209 PostgreSQL),16/16scheduling matrix,394 Flutter,25 existing launcher guards and2 clean real iPhone tests. This PR adds6supervisor safety guards; the new CI total should be31. PR Checks provide the actual new head results; do not label the historical native tests as freshly executed by Linux CI.

The existing private runtime's `p0-rehearsal-20261215` subdirectory contains `presentation-accounts.json` and `ios-state.json`. Do not display these files or password entry in the recording. The account fields distinguish owner, customer and employee. They are synthetic QA accounts; do not substitute original demo accounts.

Existing completed fixture:business name starts `QA P0 SUNUM`;vehicle `34 P0 15`;service `Prova iç dış yıkama`;two ordered1minute stages. Two appointments, one completed work order, one150TRYpayment and one100TRYexpense exist. Expected totals450earned/150collected/100expenses/50cashbalance/300receivable. Do not repeat these transactions. A field historically named futureAppointment can be in the past by recording time; inspect the current calendar.

## Safe native recheck without replaying transactions

Use the committed runner, which always supplies **--no-uninstall**. It requires the matching owned API, exact live QA identity, patched persistent toolchain, existing private state, and a new private output directory. Reopen only restores the isolated rehearsal session, rotates tokens, logs in to inspect existing finance and reads the existing fixture. It creates no appointment, payment or expense.

Stop only owned QA processes and start API-only first:

```sh
python3 scripts/demo_launcher.py stop --config "$WASHFLOW_QA_CONFIG"
python3 scripts/demo_launcher.py start --api-only --config "$WASHFLOW_QA_CONFIG"
python3 scripts/qa/run_supervisor_rehearsal.py \
  --config "$WASHFLOW_QA_CONFIG" --dotnet-root "$WASHFLOW_DOTNET_ROOT" \
  --state "/absolute/private/existing/ios-state.json" \
  --output "/absolute/private/new-reopen-evidence" --phase reopen
python3 scripts/demo_launcher.py start --config "$WASHFLOW_QA_CONFIG"
```

State/output must be beneath the existing private runtime;output must be new. Replace the placeholders locally. No credentials or operational identity values belong in the command or Git. Do not call `flutter test` directly: its default integration cleanup previously removed the application. The incident and normal QA reauthentication are explicitly recorded in [iOS report](IOS_FINAL_SMOKE_REPORT.md). Old-token continuity across that first incident is not claimed. The final two tests used --no-uninstall and preserved observed sessions.

For a NEW full flow, `--phase flow --create-new-fixtures` and a fresh state are both required. This creates separate synthetic accounts and financial records; it is not the default recheck and is not needed before this PR. Do not reuse/reset the completed fixture. There is no automatic recovery/account reset phase.

## Nine-minute Turkish recording sequence

| Time | Screen / action | Turkish narration | Expected result / fallback |
|---|---|---|---|
|0:00–0:35|Owner home|“WashFlow, işletme sahibi, çalışan ve müşteriyi tek uygulamada buluşturuyor. Önceki görüşmeden sonra eklediğim müşteri randevusu, kaynak kontrolleri ve finans ekranlarını göstereceğim.”|Authenticated QA owner. Login outside the recording; no credential screen capture.|
|0:35–1:10|Hizmetler ve fiyatlar → İşletme ayarları|“Fiyat, süre, çalışan ihtiyacı, alanlar ve çalışma saatleri işletmeye göre tanımlanıyor.”|Published synthetic service/hours. Pilot values are examples.|
|1:10–2:35|Customer login → Araçlarım → Randevularım ve işletmeler → service/vehicle/date/slots|“Müşteri kendi aracını seçiyor. Uygunluk işletme, çalışan ve alan birlikte değerlendirilerek hesaplanıyor. Son karar kayıt anında sunucuda veriliyor.”|Use a new normal QA booking only if deliberately prepared; otherwise show existing detail/history without duplicate confirmation.|
|2:35–3:10|Owner → Planlama ve randevular|“Müşterinin oluşturduğu aynı kayıt işletmenin takviminde görünüyor; farklı işletmelerin geçmişi birbirine açılmıyor.”|Same appointment ID/date/vehicle. Never imply separate old/new fixtures are one transaction.|
|3:10–4:40|Show contradiction matrix and PostgreSQL evidence; optionally incompatible hours edit on a prepared confirmed QA booking|“İşletme kapalı, çalışan uygunsuz veya alan doluysa rezervasyon reddediliyor. Onaylı kaydı bozan saat değişikliği de reddediliyor. Eşzamanlı son yer yarışında yalnız bir işlem kazanıyor.”|16/16matrix; unchanged appointment on rejection. If live UI fails, stop recording and show clearly dated evidence, not fabricated success.|
|4:40–5:50|Employee → Atanan işlerim → stage detail/history|“Çalışan yalnız atandığı işi yönetiyor. Sayaç sunucu zamanına dayanıyor. Süre aşımı işi otomatik tamamlamıyor veya sonraki randevuyu kaydırmıyor.”|Completed stages can be shown now. For live countdown prepare a separate normal QA job before recording; do not reset completed stages. The saved overdue screenshot is dated test evidence, not a live screen.|
|5:50–7:05|Owner → Finans yönetimi → Ödemeler / Özet / date range|“Hizmet geliri, tahsilat, gider ve alacak ayrı tutuluyor. Bunlar muhasebe kayıtları; gerçek para transferi yapılmıyor.”|450/150/100/50/300fixture totals. Scroll to receivable and service/method summaries. Do not add payment/expense again.|
|7:05–7:50|PR → Checks → Issues / existing Project|“Testler kaynak sürümüyle izleniyor. Yeşil CI bütün gereksinimlerin tamamlandığı anlamına gelmiyor; açık kabul maddeleri issue'larda duruyor.”|Display actual PR head/checks; do not claim board changes or merge.|
|7:50–8:25|Existing architecture/domain diagram and final ERD|“Platform müşterisi ve kendi aracı, işletmenin yerel kayıtlarından ayrı. Yetkilendirme API'de uygulanıyor.”|Use preserved existing academic figures; distinguish schema 11 from historical midterm schema 7.|
|8:25–9:00|Limitations / feedback|“Çekirdek akışlar mevcut. Walk-in sıra, geç geliş, profil düzenleme ve doğrulanmış kayıt bağlama gibi açık kapsamları ve tez teslim şartlarını geri bildiriminizle kesinleştirmek istiyorum.”|No full-SRS, production or supervisor-approval claim.|

## Screens and final privacy review

Selected inspected synthetic screenshots:[customer](evidence/customer-confirmed.png),[overdue warning](evidence/owner-overdue-warning.png),[finance/receivables](evidence/finance-and-receivables.png). Employee detail evidence uses the actual screen directly in the test harness, not every production router transition. Do not present these dated images as a new live operation.

Show only simulator, runbook and selected GitHub/diagram windows. Keep private terminals/config/logs, JWTs, passwords, real customer data and infrastructure identities off screen. Watch the complete recording for privacy/content before sharing. No video has been fabricated or sent by this task.

[Source baseline](https://github.com/barisgundogdu/WashFlow/tree/41e9714afe8649a348c098515ba5dc1cf75e9346),[Actions](https://github.com/barisgundogdu/WashFlow/actions),[Issues](https://github.com/barisgundogdu/WashFlow/issues),[Project](https://github.com/users/barisgundogdu/projects/1). Use the new PR's canonical URL and actual head SHA from its checks.
