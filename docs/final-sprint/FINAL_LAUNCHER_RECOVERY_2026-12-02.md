# Final launcher recovery — 2026-12-02

Issue #27. Application baseline: `84d9a7d44c640bebc325b91035fd5bad91a0c285`, target `feature/phase10-ui-ux`. Focused fix branch: `codex/final-demo-launcher`; no merge or deployment performed. Backend domain code, Flutter `lib/`, migration files and existing integration history are unchanged.

## Cause and fix

The original launcher pinned a temporary QA container/55439. Its tmpfs PGDATA had already been lost; the successful recovery created a different persistent QA cluster. Merely changing the port would accept the wrong identity or omit persistent-storage verification.

Launcher v2 registers an explicitly selected, private, previously verified restore manifest plus the existing private QA secrets source. It preserves JWT key and isolated Keychain scope; secrets remain outside Git. Live checks require exact container ID, database, loopback host port, PostgreSQL system identifier, PGDATA, named local volume/source and all11 migration IDs. Volume/cluster replacement fails closed; original5432 and obsolete55439 are rejected. No automatic discovery/enrollment, reset, migration or fallback.

Private config600/parent700, process ownership, healthy reuse, atomic state and graceful shutdown safeguards remain. New errors are Turkish. API uses loopback5080 and explicit Development settings. Existing simulator and default Keychain are retained.

## Verified target

| Property | Value |
| --- | --- |
| Database | `<QA_DATABASE_FROM_PRIVATE_CONFIG>` |
| Host/port | 127.0.0.1:55440 |
| Container | `<QA_CONTAINER_FROM_PRIVATE_CONFIG>` |
| Container ID | `<QA_CONTAINER_ID_FROM_PRIVATE_CONFIG>` |
| Cluster system identifier | `<QA_CLUSTER_ID_FROM_PRIVATE_CONFIG>` |
| Persistent volume | `<QA_VOLUME_FROM_PRIVATE_CONFIG>` |
| PGDATA | /var/lib/postgresql/data |
| Migration count | 11 |
| API | http://127.0.0.1:5080 |

Private runtime: `<PRIVATE_QA_CONFIG>`. Previous runtime/config files were preserved. Current documentation uses placeholders for private operational identities. Exact values remain in the existing private QA config; do not print that file. Previous commits may still expose identifiers through Git history; no complete erasure or history rewrite is claimed.

## Actual execution

| Check | Result and execution mode |
| --- | --- |
| Backend | 471 PASS:263unit +208 PostgreSQL integration,0failed/0skipped; disposable test schemas on verified QA cluster |
| Flutter | 394 PASS; full analysis clean, plus new native harness scoped analysis clean |
| Launcher safety | 25 PASS, including startup failure/ownership/no force-kill, process conflicts and unsafe targets using mocks |
| First/repeated API launch | Real5080 process healthy; repeated start identical PID/birth |
| Wrong identity/missing container/missing database/wrong volume | Real CLI exit2 with Turkish error; healthy API preserved |
| Original/obsolete targets | Real CLI rejects original database and55439 before connection |
| Port conflict | Real pre-existing QA API rejected without killing/reusing it; later explicitly stopped only after exact oldQA PID/birth/command ownership verification |
| API startup failure | Automated process-exit/failure guard test; no intentional real API corruption claimed |
| Full Flutter launch/reuse | Real iPhone18Pro normal lib/main.dart opened; second start identical API/Flutter/Runner PID+birth |
| Safe full shutdown/restart | Real stop closed API5080 and owned Flutter/Runner; full restart/repeat passed; Keychain retained |
| Docker recovery | Only verified QA container restarted; cluster identity and all34 table data digests identical; same API recovered; original container StartedAt unchanged |
| Native flow | PASS:real login,owner calendar/finance,customer bookings,employee work list,actual Safari background and return |
| Native process reopen | PASS:actual termination/new Flutter process,Keychain restoration,refresh rotation,employee/customer role change,owner login; default original Keychain value unchanged |

Two new native tests passed on the existing iPhone18Pro, using production entrypoint/API wiring and isolated secure storage. They supplement the previous10 combined native phases; the full expensive suite was not repeated. Screenshots and sanitized summaries are in [evidence](launcher-recovery-2026-12-02). Final normal launcher screenshot shows the authenticated `QA SUNUM` owner home; application remains open for local presentation.

The initial native harness attempt failed after successfully opening owner calendar: WidgetTester.pageBack looked for an English tooltip in the Turkish UI. Corrected to the actual `Geri` control; the existing QA fixture/session were reused, with no duplicate account/booking. Failed-attempt summary is retained. This was a test navigation failure; no app source fix was required.

## Data preservation

Original `washflow_phase9e_db` on5432 was inspected using READ ONLY repeatable-read transactions only. All34 table row counts/checksums and complete schema fingerprint match before/after, including auth/refresh/password hashes and financial rows. No original authentication call, database write, migration, password reset or deployment occurred.

Restored QA legacy rows remain exact subsets of current rows across all34 tables. All schema sections verified,71FK/139indexes/10usertriggers; no disabled trigger, invalid index or unvalidated constraint. The known13 CHECK deparser normalizations remain proven equivalent via PostgreSQL predicate plans. QA writes were limited to explicitly labeled new `QA SUNUM` normal-registration actors, a business/service/area/availability/owned vehicle/booking/work order and their own authentication sessions. No financial entry was created in this narrow smoke test.

117 pre-existing untracked report/evidence files in both checkouts were hash-verified unchanged. No backup, branch, worktree, account or volume deleted. Previous reports remain local and were not swept into this focused commit.

## Handoff and limits

Use [FINAL_DEMO_RUNBOOK.md](FINAL_DEMO_RUNBOOK.md) for startup/shutdown/demo/recovery and [DEMO_LAUNCHER.md](DEMO_LAUNCHER.md) for v2 enrollment. Source changes are limited to launcher, safety tests, opt-in native harness and documentation/evidence. No migration impact.

New fixture finance dashboard is intentionally zero until a QA service is completed/payment entered. Appointment is today's QA fixture; later presentations may need selecting that calendar date or explicitly creating a new QA booking. No native device reset/uninstall was used. Memory email is local Development only.

Verified source commit: `9af764a62f602765d6a3557c8cebab3a2f38d81f`; [PR30](https://github.com/barisgundogdu/WashFlow/pull/30), exact base84d9a7d. [Push CI46846606220](https://github.com/barisgundogdu/WashFlow/actions/runs/46846606220) and [PR CI46846680793](https://github.com/barisgundogdu/WashFlow/actions/runs/46846680793) were triggered; their live conclusions and any subsequent documentation-only head runs must be verified before integration. Native screenshots correspond to this exact executable source; subsequent documentation changes do not alter it. Issue27 remains open for PR review/integration; additional PR merge is not authorized. Connected GitHub tools expose no Projects operation; no Kanban mutation claimed. A legitimate Projects write permission could not be established, so DOING/review is the accurate recommendation.
