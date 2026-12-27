# Final QA evidence — 2026-12-01

Sanitized actual evidence; no database dump, passwords, signing keys or access tokens are included. The fresh schema11 dump stays private outside the repository. `data-preservation.json` contains record counts, not customer values. `baseline-table-fingerprints.json` contains table hashes and schema metadata.

- backend-cases.json:466 actual post-fix outcomes; flutter-cases.json:381 actual post-fix outcomes.
- ios-live.log / ios-result.json / screenshots: final real iPhone18Pro run against isolated TCP API5199; native-background.json records host OS app switch.
- http-auth-ownership.json / http-concurrency.json / http-password-policy.json: direct socket tests and DB assertions.
- database-unavailable.json: separate5198 API failure injection; original database was never stopped.
- password-regression-before-fix.log and ios-expanded-harness-failure.log deliberately preserve failed attempts; these are not counted as passed runs.

Other earlier attempts/raw test transport logs remain in the private QA evidence directory identified in FINAL_QA_REPORT. Refer to FINAL_E2E_TEST_MATRIX for precise scope and NOT RUN/BLOCKED cases.

Repository log copies normalize trailing whitespace only; original byte-for-byte logs remain in the private evidence directory. Assertions and outcomes are unchanged.
