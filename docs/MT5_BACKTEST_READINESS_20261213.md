# MT5 backtest readiness inspection — 2026-12-13

Read-only inspection; no compile, deployment, replay, OOS access or broker action. Operational status BLOCKED for batch launch; edge status UNVERIFIED. This is an inventory report, not preregistration or independent verification.

## Governance test diagnosis

Comparing git-show bytes decoded explicitly as UTF-8 against the UTF-8 working ledger yields zero differing historical records. Default environment decoding is cp1252. Running `.venv/Scripts/python.exe -X utf8 -m pytest tests/test_governance_consolidation_r2.py -q` passes all 12 tests. The prior failure is an encoding-dependent comparison, not evidence of altered historical ledger records. No ledger or test was edited. The entire suite has not been rerun in UTF-8 mode, so no clean full-suite claim is made.

## Artifact requirements

Terminal data directory inspected: `C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/9BB124B7D418C7FB69DF2865535BA9BF`.

| Candidate | Observed | Remaining requirement |
|---|---|---|
| P1489 control | Terminal source, binary and named preset exist; no same-name source/binary in inspected repository generated directory | Bind terminal source/binary/preset and include dependencies and compiler provenance in frozen manifest; reconcile selected rules and previous run disposition |
| P1490 r2 | Terminal source matches repository; terminal binary differs from repository binary | Resolve binary provenance and select one source/build binding before launch; do not overwrite either artifact silently |
| P1491 r2 | Terminal source and binary match repository | Complete preset/dependency binding, environment qualification and preregistration |
| OR4H v1.00 | Completed baseline; recorded remaining launches zero | New purpose-specific run allowance and prelaunch protocol, preserving existing margin/economic limitations |
| NY4H supplied repair | Source preserved as review text; binary NOT_BUILT | Resolve documented source/specification conflicts, implement agreed corrections under a distinct identity, verify clock mapping, validate and compile |
| P1485–P1488 | Earlier sources partially located; settings not fully reconciled | Finish per-version source/binary/preset/contract inventory; do not infer complete candidates from folder names |

Terminal binary pins from this inspection:

- P1489: `aba464ee9baa4c261cbc9a79e56a0543bac3bfc2d6ff56c1e973638898371c05`
- P1490: `b84c8caae84412128ce9da3751c6d96c17d38056c146e9d392830da62e31a489`
- P1491: `3d1d4a40687aaa2d72404ccdf23812f7e4d8778c6b871dcd91932606653f9f77`

Matching source bytes alone do not establish that a binary was produced by that source with the same includes/compiler. Full build provenance remains distinct from file equality.

## Shared launch requirements

1. Freeze candidate identity, exact rules, source/binary/include/preset/configuration hashes and provenance. Establish compiler success where a build is needed.
2. Bind data identity, previous exposure and DEVELOPMENT role to exact dates. The Pivot INIs request BTCUSD M5, real-tick mode 4, [2026-08-01, 2026-10-01), USD 10,000 and leverage 1:500. These are inspected requested values, not verified applied settings or permission to run. Select and disposition leverage before freezing; do not silently substitute 1:100.
3. Qualify data availability, broker/account/symbol specs and any session-clock assumptions. NY4H offset 7 across January–November has no established historical authority. Its submitted dry-run preset cannot produce trade performance.
4. Define run purpose, acceptance policy (or explicitly diagnostic-only limitations), end-of-test liquidation, native report/deal/log/equity capture and precision. Preserve current evidence rather than overwriting reports.
5. Record explicit owner-approved per-candidate launch/retry budget and pre-Start consumption; OOS and live/demo orders remain outside this batch.
6. For the catalog, add a versioned native-result importer with exact run/source bindings and reconciliation before claiming automatic trade/equity performance ingestion. Current SQLite stores inventory and reported OR4H aggregates only; NY4H values remain NULL/NOT_MEASURED.

Next concrete task: resolve the P1490 build mismatch using preserved compiler/include receipts and select a frozen batch artifact set; independently obtain owner disposition of NY4H rule conflicts before a dependent patch or compile. Owner provides rule/budget decisions; agent prepares manifests and validation; broker/source evidence must support historical clock/environment claims.
