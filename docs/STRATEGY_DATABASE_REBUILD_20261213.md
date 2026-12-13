# Strategy database rebuild — 2026-12-13

The existing active catalog was rebuilt using an adapted owner-supplied normalized schema and an evidence-bound importer. All legacy rows remain intact. Database objective COMPLETE; strategy edge remains UNVERIFIED.

Active database: `C:/Users/aungp/AppData/Local/EdgeLab/Backtests/backtest_catalog.sqlite3`.

Rebuild receipt: `config/research/strategy_database_rebuild_20261213_result.json`. This records the publication hash and exact backup path/hash. Subsequent owner-requested NY4H proposal intake is separately recorded in `config/research/ny4h_upgrade_intake_20261213_result.json`; use its post-intake database hash for that later snapshot.

## Populations and evidence limits

At rebuild: 6 strategy versions, 2 runs, 16 signals, 16 entry attempts, 8 trade headers, 19 native deals and 33 management events. Management contains 22 stop modifications and 11 exits, including 3 partial closes. All are the sealed P1491 exploratory run's observations. OR4H retains its legacy aggregate record without fabricated event populations. Later NY4H intake adds one DRAFT version, giving 7 versions and still 2 runs.

P1491 reported net profit is -164.36 USD, reported rounded PF 0.34. Per-trade P/L, fees, swap and realized R remain NULL. Zero opportunity-window records means not imported from available evidence, not zero opportunities. Legacy rows preserved: candidates 6, artifacts 19, runs 2, performance 2, dispositions 3, run_metrics 8.

The supplied importer was adapted to avoid invented LONG directions, zero monetary defaults, guessed position links and first-trade fallback links. Actual structured log events and native order/deal evidence establish links. Unknowns remain NULL. Aggregation views count populations separately to avoid signal/trade join multiplication. Original input attachments and backup pins are in `config/research/strategy_database_rebuild_20261213_inputs.json`.

## Reuse and validation

Schema: `config/research/strategy_journal_schema.sql`. Importer: `scripts/ingest_p1491_exploratory.py`. Atomic backup/staging publisher: `scripts/rebuild_strategy_database.py`.

The importer requires a trusted manifest SHA-256, checks every member size/hash and safe path, cross-checks native environment/balance evidence, and refuses altered identities or conflicting reimports. No INSERT OR REPLACE or silent history deletion. Producer and normalized-row fingerprints detect changed adapters or database records. Exact second import passed with no duplicates. SQLite integrity_check passed and foreign_key_check returned no violations. A tested staging failure leaves the original catalog unchanged.

Useful views: `v_run_funnel`, `v_rejection_breakdown`, `v_partial_close_impact`. A run's reported net profit is separate from a sum of known per-trade P/L; the latter remains NULL when unavailable.

Eleven targeted warning-strict tests passed. Full project suite also exited 0 with `python -X utf8 -m pytest -q -W error`; skips retained. No MT5 run, broker action or sealed holdout access occurred. Supplied audit notes are owner-supplied input, not independent reviewer sign-off. P1490 quarantine, NY4H dry-run-only controls and OOS blocks remain unchanged.

## Implementation receipt

STATUS=PASS (database rebuild); BASE/PARENT_SHA=b224b857cad7b078772768f17437ecd6edccda2a; FINAL_SHA=NOT_COMMITTED; TREE_SHA=NOT_COMMITTED; BASE_TREE_SHA=4a9e9893ecdd5c7a82aae2c7ea3b7a502cce2d03; WORKTREE_CLEAN=NO; TEST_COUNT=11 targeted plus full-suite execution; TESTS=PASS; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO.

Changed files are the normalized schema, importer, staging publisher, ingestion tests, input/result receipts, this report, and subsequent NY4H submission/intake/comparison records. Frozen EA source/binaries were not modified. Artifact hashes are in the receipts rather than inferred from version names.

Next concrete task: owner resolves NY4H proposal rule choices in `docs/NY4H_STARTER_UPGRADE_REVIEW_20261213.md`; engineering then prepares the approved candidate. Offline P1491 funnel diagnosis is possible now, with per-trade economic attribution still unavailable.
