# SD + 8 EMA tester diagnostic v1.01 — 2026-12-13

The owner-supplied diagnostic has been applied as a separately versioned engineering child, `SD_8EMA_DIAG_TESTER_ONLY_V1_01`. Implementation/build/database registration COMPLETE. Launch readiness INCOMPLETE; edge UNVERIFIED; performance NOT_MEASURED. No native tester run occurred.

## Rules implemented

M5 only; EMA8 close crossover on completed bars; most recent qualifying impulse-origin zone with a 1–4-bar base, 60-bar lookback and 1.8 impulse/base-body ratio. There is no claimed tightness filter. The impulse search starts at shift 3, exactly as in the new submission. The signal candle itself must overlap the selected zone, strictly later than the impulse; a prior-only touch does not qualify. Long lower wick / short upper wick must be at least 35% of signal range. Stops use the zone boundary plus 5 symbol points, intended equity risk is 0.25%, spread-to-stop ceiling is 15%, and target is 2R before broker tick-grid quantization.

The new attachment is explicit confirmation of the four previously pending rules. It overrides the earlier suggested touch-or-following-bar alternative with signal-bar overlap. Original submissions are preserved separately in `config/research/sd_8ema/submissions/20261213_diagnostic/`.

## Engineering changes from the supplied code

- Preserve broker volume-step precision instead of rounding floored lots to two decimals; reject below-minimum, invalid specifications, positive/invalid loss estimates or excess risk. Check margin separately with OrderCalcMargin.
- Read coherent bid/ask via SymbolInfoTick; validate quote/tick size; round stops directionally and target to tick grid; reject broker stop-distance violations.
- Pin baseline parameters and require an M5 chart. Require the full requested historical population before evaluating a zone.
- Increment dry-run plan count only when a plan is actually logged. Count tester order results only on DONE/DONE_PARTIAL return codes rather than the CTrade boolean alone.

Dry-run defaults true. As explicitly supplied by the owner, setting it false permits **simulated tester orders**. OnInit and OnTick both block non-tester, optimization and forward contexts. This child has order-submission code and is not equivalent to NY4H's order-free diagnostic. No live/demo chart execution or actual tester launch was performed. Future performance evidence requires its own run authorization and suitable capture design.

## Artifacts and validation

| Artifact | Path | SHA-256 |
|---|---|---|
| Source | `config/research/sd_8ema/diagnostic_v101/SD_8EMA_Diag_TesterOnly_v101.mq5` | `8dcf9411637fcd2074ae220de6e8a59a0e0e5077c659c8f3e8d8cbad63e91c93` |
| Binary | `config/research/sd_8ema/diagnostic_v101/SD_8EMA_Diag_TesterOnly_v101.ex5` | `6022fffc5c8d8cd3b39406a5b6f376838a2325eb7ccbf3f46db84c7d01c291f7` |
| Draft preset | `config/research/sd_8ema/diagnostic_v101/SD_8EMA_Diag_TesterOnly_v101.set.draft` | `4ce77b2e829c066b8973f9c1604d3476a6353ad6532ff0c726cccca6dec20f6a` |

Build log: `C:/Users/aungp/AppData/Local/EdgeLab/Backtests/SD8EMA_v101_build_20261213/compile.log`. Installed MetaEditor produced **0 errors, 0 warnings, 4630 ms, X64 Regular**. Compiler, source, binary, include dependencies and dependency snapshots are hash-bound in `config/research/sd_8ema/diagnostic_v101/build_manifest.json`. This is a compile receipt, not runtime or broker verification.

Two focused pytest checks passed: one executes 12 synthetic cases from translated actual MQL function bodies, and one checks tester guards and source signal contracts. Synthetic cases cover zone direction/recency, departure exclusion, boundary overlap, fine volume steps, minimum/maximum volume, profit/margin failure and invalid step. Platform APIs are mocks; MQL/MT5 native parity is NOT_ESTABLISHED. Final broader validation is recorded separately in `config/research/sd8ema_v101_validation_20261213.json`.

The full repository suite completed with exit 0 under `python -X utf8 -m pytest -q -W error`; existing skips were retained. All 25 build-manifest members were rechecked against their recorded hashes. `git diff --check` passed. These checks do not establish native strategy behavior or independent review.

Database/application/backup paths and hashes: `config/research/sd8ema_v101_application_20261213.json`. The backed-up active catalog has 9 versions and still 2 runs. SQLite integrity and foreign-key checks passed. Existing NY4H, P1490 and P1491 artifacts, budgets and dispositions were not changed. The submitted-source parent remains an immutable draft row; an appended owner decision selects this child.

## Remaining limits and next action

This is a diagnostic baseline, not a complete economic replay instrument. It has no zone freshness/invalidation or first-retest tracking, can reuse a zone, has no explicit startup/gap continuity check beyond available history, and prints only selected funnel counters. Some data/geometry failures and CTrade-false request failures lack individual terminal records. Dry-run plans are not fills, positions, reserved margin or P/L. No per-trade monetary evidence exists for this candidate.

No symbol, broker, dates, modeling/data binding or launch budget was supplied for this new candidate. No INI with guessed run settings was created. Next concrete task: owner chooses those bindings and approves a diagnostic launch allowance; engineering then prepares the run-bound INI, capture paths and preflight. Current launch allowance is 0. No OOS or performance launches are authorized.

Implementation receipt: STATUS=PASS (implementation/build/registration), NOT_READY (launch); BASE/PARENT_SHA=323fca5b66e529c352b40e9866189b55eb06c48a; BASE_TREE_SHA=34ddefc1ed72a5bd1c4194fc1f01c72fba83b615; FINAL_SHA=NOT_COMMITTED; TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; TEST_COUNT=2 focused pytest checks / 12 internal synthetic cases; TESTS=PASS (focused); CHANGED_FILES=preserved diagnostic submission, v1.01 source/binary/preset/build manifest, source-derived harness/tests, application/validation receipts, this report and prior intake-review addendum; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=TESTER_ONLY_SIMULATED_ORDER_BRANCH (owner-supplied; default dry-run true); LIVE_DEMO_EXECUTION_ADDED=NO.
