# WashFlow

WashFlow is a Computer Engineering graduation project at Istanbul Arel University for academic year 2026–2027. Developer: Barış Gündoğdu. Supervisor: Dr. Tuğberk Kocatekin.

WashFlow coordinates bookings, staff, wash areas and financial records for independent car wash businesses. One Turkish-language Flutter app serves owners, employees and customers. ASP.NET Core Minimal APIs enforce permissions and scheduling rules against PostgreSQL through EF Core.

## Where to start

- [SRS v0.2 and dated decisions](docs/requirements/WashFlow_SRS_v0.2.md)
- [Current schema 11, full vector ERD and catalog](docs/final-presentation/review/WashFlow_Full_ERD.pdf) and [foreign key cardinalities](docs/final-presentation/review/cardinality.csv)
- [Customer, staff and booking regression matrix](docs/final-audit-2026-12-15/SCHEDULING_CONTRADICTION_MATRIX.md). This is historical evidence from 15 December.
- [Historical midterm ERD](docs/thesis/figures/live-erd.pdf) documents the earlier schema. Academic submissions are distributed separately.
- [Workflow](.github/workflows/ci.yml), [verified baseline run](https://github.com/barisgundogdu/WashFlow/actions/runs/50255342453) and [open preparation issue #32](https://github.com/barisgundogdu/WashFlow/issues/32).

## Architecture and implemented scope

Flutter uses feature modules, screens, controllers and API adapters. Some controllers use `ChangeNotifier`. The API, Application, Domain and Infrastructure projects separate endpoint composition, use cases and persistence. PostgreSQL transactions and resource checks on the server protect confirmed bookings and prevent concurrent double booking. The API checks tenant membership, roles, record ownership and staff assignment independently of mobile navigation.

| Role | Implemented workflows |
| --- | --- |
| Business owner | Business hours, employees, tenant-local customers and vehicles, service and vehicle-category pricing, scheduling, work orders, payments, expenses and receivables. |
| Employee | Assigned work, stage execution and progress, server-based countdown and overdue status. |
| Customer | Verified account, owned vehicles, published business and service discovery, available slots, booking and own appointment history. |

## Verification and academic freeze

The final development snapshot `b8f3a4a` passed **934 cases locally** and **934 in a separate [GitHub Actions push run](https://github.com/barisgundogdu/WashFlow/actions/runs/52104349920)**. The hosted breakdown is 263 backend unit, 210 PostgreSQL integration, 415 Flutter and 46 launcher safety cases. Flutter analysis passed. The independent [Phase 10 merge-head run](https://github.com/barisgundogdu/WashFlow/actions/runs/52145723500) passed at `904ec80`. Earlier hosted runs recorded [897](https://github.com/barisgundogdu/WashFlow/actions/runs/50255342453) and [931](https://github.com/barisgundogdu/WashFlow/actions/runs/51992400900) cases.

The [workflow](.github/workflows/ci.yml) builds and tests on pushes and pull requests. The physical iPhone QA Release was separately observed starting without USB and restoring an employee session with the Mac API and restricted hotspot bridge running. The academic scope is frozen. Hosted CI has no production deployment or signed iOS build step.

## MacBook demonstration from a closed environment

Use the checkout containing the executable `washflow` at the root. This is a launcher for an existing, independently verified private QA environment. A fresh clone alone does not contain a database, identity manifest, JWT key, device registration or credentials.

1. Open Docker Desktop and wait for its engine. Open Xcode once to finish setup and check that the previously selected iPhone 18 Pro simulator still exists. The launcher boots that simulator. Never erase or replace it to resolve a mismatch.
2. Use a Terminal in the project root. The tested setup uses Python 3, Flutter 3.47.7 with Dart, Xcode 27.1, CocoaPods, Docker, .NET SDK 10.0.405 and both .NET and ASP.NET runtimes 10.0.16. The existing launcher checks an explicit simulator identity. Another Mac needs its own reviewed runtime and device configuration.
3. Select the private configuration once per terminal, or use an existing private shell profile. The following zsh prompts accept paths only. If the pinned dotnet is already on PATH, omit the SDK prompt and its export. Keep the JSON outside Git, owned by you, mode 0600 inside a private 0700 directory. Never paste its contents into a command, slide or issue.

```zsh
read -r "WASHFLOW_QA_CONFIG?Absolute path to existing qa-runtime.json: "
export WASHFLOW_QA_CONFIG
read -r "WASHFLOW_DOTNET_ROOT?Absolute path to the pinned SDK directory: "
export WASHFLOW_DOTNET_ROOT
./washflow start --start-qa
```

The last line is the one-command cold start. It starts only the previously registered PostgreSQL container after checking its identity, mount and loopback binding. Before API startup it verifies the running cluster, database and eleven migrations. It restores dependencies, starts the API at `127.0.0.1:5080` and opens the simulator. An identical repeated start reuses verified processes. Package restore may require internet access. Rehearse before class.

| Root command | Effect |
|---|---|
| `./washflow check` | Checks prerequisites. With a selected config it also verifies running QA identity. A stopped container needs the guarded cold start above. |
| `./washflow build` | Audited restore, Release backend build, locked Flutter dependencies and Debug simulator build. No installation. |
| `./washflow start` | Reuses running QA and starts or reuses API and simulator. Append `--api-only` for the server alone. |
| `./washflow status` | Inspect `apiOwned`, `apiReady` and `flutterOwned`. These flags refer to launcher processes, not physical-phone tests. |
| `./washflow test` | With dependencies restored and QA running, execute Python guards, .NET tests with isolated test schemas, Flutter analysis and tests. Stops at first failed command. |
| `./washflow devices` | List detected Flutter devices. Keep identifiers private. |
| `./washflow stop` | End matching owned simulator app, Flutter and API processes only. Leaves PostgreSQL, volumes, app installation and Keychain intact. |

If the process, source fingerprint, port, volume or identity is inconsistent, stop and inspect the private log. Never kill an unknown listener. Do not run a reset, migration, simulator erase, uninstall or volume removal. After source changes stop only the managed instance, then start again. Use synthetic data and do not repeat completed ledger operations.

## Physical iPhone

1. Use the same Mac, Apple Development identity and separate physical Debug bundle identifier. Pair over USB, unlock the phone, trust the Mac and enable Developer Mode. Check Xcode's Devices and Simulators view. Wireless development requires prior pairing and a supported reachable network. USB is the tested connection method.
2. Start `./washflow start --api-only --start-qa` and check `./washflow status`. Select the physical ID from `./washflow devices`. Obtain the Mac LAN address from Network settings and the phone address from Wi-Fi details. On the phone’s Personal Hotspot, confirm the Mac’s active interface and phone gateway after reconnecting. Never use a public address.
3. Set the five shell variables below locally from those values. Use `./washflow phone --help` to review the options. Do not use the simulator bundle ID. Keep the terminal in the foreground.

```zsh
./washflow phone --device "$PHONE_ID" --bind "$MAC_LAN_IP" --client "$PHONE_LAN_IP" \
  --bundle-id "$PHONE_BUNDLE" --team "$APPLE_TEAM"
```

4. Approve the local codesign prompt only for your own identity. If iOS denies the initial launch, verify the developer under Settings → General → VPN & Device Management. Allow Local Network access for this development build. Relaunch from Flutter with the phone unlocked. A Debug app can depend on an attached debugger. Seeing an installed icon does not verify sign-in.
5. The foreground HTTP bridge on the selected private address, port 5081, accepts one selected source address. It forwards approved API paths to loopback and never publishes PostgreSQL. Use a trusted private network and test accounts only. HTTP is unencrypted. Do not open firewall ports to the internet. End with Control-C in the phone terminal before `./washflow stop`. Recheck the network after an address change.

A separately signed local iOS QA release can use the hotspot bridge without the Flutter debugger.
The [transport policy](mobile/lib/core/network/README.md) describes the explicit build opt-in.
The Mac must keep the verified API and single-client bridge running. If its hotspot IP changes,
rebuild the signed QA copy for the newly verified origin. Use HTTPS for standard release builds.

See [Flutter iOS setup](https://docs.flutter.dev/platform-integration/ios/setup), [Apple Developer Mode](https://developer.apple.com/documentation/xcode/enabling-developer-mode-on-a-device/) and [local network privacy](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy).

## Scope limits

Walk-in queues, lateness policy, multiple independent services on one work order, full profile management and verified record linking remain unimplemented or partial. Payments are ledger entries. WashFlow does not process bank transactions. No field performance, Android usability or code coverage percentage is asserted.
