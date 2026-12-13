# Three-strategy MT5 preparation — 2026-12-14

> Current status supersedes the original readiness snapshot below: the adopted review restricts SD8EMA/Pivot to DIAG; the single authorized NY4H DIAG failed OnInit because the pre-seeded clock was cleared and no tester_file transfer was declared. Its allowance is exhausted. The terminal also self-updated, changing its pin. See [native result and source-only transport repair](NY4H_DIAG_RESULT_AND_CLOCK_TRANSPORT_FIX_20261214.md). The repair is NOT_COMPILED; no retry or demo activation occurred.

All three requested new candidates are technically staged for single-pass MT5 testing. Source/binary identities are unchanged. The preparation tool's preflight passes with no technical blockers. This is preparation readiness, not launch permission or native runtime validation. No tester process was started and no order was placed.

Work branch: `research/mt5-three-candidate-readiness`, based on `main` at `85f50a6`. Candidate files and supporting reviews/tests were brought from `feat/or4h-validation-contract` (`64574c6`); no broad merge or unrelated OR4H campaign was performed. The existing P1491 comparison, quarantined P1490, original NY4H dry-run v1.02 and OR4H baseline are not new launch targets.

## Staged candidates

| Candidate | Baseline rules / exits | Source SHA-256 | Binary SHA-256 |
|---|---|---|---|
| NY4H Exec v1.00 | 48 M5 bars for NY 00:00–04:00 range; outside close then strict inside re-entry; 2.5 ATR / 12-bar initial-stop tightening; 0.25% risk, 15% spread cap, 2R; 3 qualified plans/day, 22:00 cutoff | `626ef2259665c0cd3a5d8667cbb5880ff118085cf56397face3d7b84e50b59e7` | `8b49de27b9e2ab78e82723252f0fc09148a53fd814ccbb169cc638ab69087c5c` |
| SD8EMA v1.01 | 1–4-bar impulse-origin base; signal candle overlaps zone after impulse; EMA8 cross and 35% rejection wick; 0.25% risk, 15% spread cap, 2R | `8dcf9411637fcd2074ae220de6e8a59a0e0e5077c659c8f3e8d8cbad63e91c93` | `6022fffc5c8d8cd3b39406a5b6f376838a2325eb7ccbf3f46db84c7d01c291f7` |
| Pivot Policy A v1.01 | P-side bias, EMA8/21 and close beyond EMA8; RSI14 cross through 50 or 35/65; 12-bar stop; 0.25% risk, 15% spread cap, 2R default, optional qualifying R1/S1 | `cfd8552cf92ada2e8525b79e4b17113fc48d80066aec99a16f7092603dd22b56` | `88297ff180999f9086a0f2eeb3d7b7a472b99ddaeadef1342b3905f67bd8b7b0` |

Existing build receipts show 0 errors / 0 warnings for each. All referenced original build members were verified after restoring the branch files; no recompile was necessary. No partial/BE/trailing manager was added to these three baselines. SD8EMA retains repeated-zone and occupancy limitations from its documented version; Pivot's guard covers same-symbol/magic positions only. NY4H's daily cap counts qualified plans before order acceptance.

## Terminal and settings

Dedicated installation: `C:/Users/aungp/AppData/Local/EdgeLab/MT5Research/terminal64.exe`, using its existing portable data tree. Nothing was installed on a chart or started. The ordinary connected demo account was read only; no account settings, balance, trading controls or open orders were changed.

The existing `SCALPING_RESEARCH_EMPTY` profile was inspected and contains no expert sections. A later approved start must use portable mode and that profile, after refreshing its snapshot and verifying the dedicated terminal's demo connection. Its chart hash is recorded in `config/research/mt5_three_candidate_batch_20261214/terminal_profile_snapshot.json`; no charts were edited.

Prepared baseline settings: VTMarkets-Demo research target, BTCUSD, M5, already-exposed `[2026.08.01, 2026.10.01)`, requested real ticks (Model=4), USD 10,000 simulated deposit, requested 1:100 leverage. Optimization, forward, remote/cloud agents and visualization are disabled; profit-in-pips is requested off. Native applied settings and actual account/server identity must still be checked at an approved run. The connected demo's current USD 95.22 balance is not the tester deposit.

Batch ID: `MT5_DEV_PREP_20261214_R1`. Each candidate has DIAG and PERF settings, for 6 distinct prepared runs, with 20 hash-bound staged artifacts:

- EAs: `MQL5/Experts/EdgeLab_Prepared/MT5_DEV_PREP_20261214_R1/{NY4H,SD8EMA,PIVOTA}/`.
- Presets: `MQL5/Profiles/Tester/MT5_DEV_PREP_20261214_R1_<label>_<DIAG|PERF>.set`.
- Startup INIs: `config/EdgeLab_Prepared/MT5_DEV_PREP_20261214_R1/MT5_DEV_PREP_20261214_R1_<label>_<DIAG|PERF>.ini`.
- DIAG uses InpDryRun=true; NY4H also has InpExecAuthorized=false. PERF uses false and, for NY4H, true respectively. Presence of a PERF file does not authorize its launch.
- Native report destination: `reports/EdgeLab_Prepared/<run_id>/native_report`.
- Capture root: `C:/Users/aungp/AppData/Local/EdgeLab/Backtests/MT5_DEV_PREP_20261214_R1/captures/<run_id>/`, with native/deals/audit/logs/equity directories. Empty directories are reservations, not evidence of produced outputs.

Exact deployed paths, hashes, report stems, capture destinations and current log-prefix snapshots are in `C:/Users/aungp/AppData/Local/EdgeLab/Backtests/MT5_DEV_PREP_20261214_R1/staging_manifest.json`, SHA-256 `acddccadefe62e1976b73d893d7d3a40a78f83b9f6439fa1a373fd6aae46a41f`. Repository pointer and database/backup hashes: `config/research/mt5_three_candidate_batch_20261214/preparation_receipt.json`.

NY4H's existing provisional clock CSV is preloaded both into the terminal's `MQL5/Files` and the currently discoverable local agent's `Tester/Agent-127.0.0.1-3000/MQL5/Files`. Missing clock deployment in a newly appearing local sandbox causes preflight to fail. Historical August–September broker clock evidence remains **not available**; +7 hours is an explicit non-promotable assumption, not fabricated authority. The original v1.02 package remains unchanged.

BTCUSD August and September tick-cache files exist (28,632,688 and 31,262,455 bytes). Only file metadata was inspected: history completeness, actual modeling quality and economic precision remain unverified. Current connector symbol/account snapshot is in `config/research/mt5_three_candidate_batch_20261214/current_demo_snapshot.json`; it is neither historical authority nor proof that the portable terminal is currently connected to that account.

## Tools, capture and database

`scripts/prepare_mt5_batch.py --stage <spec>` performs hash-checked, no-overwrite deployment; exact repeated preparation is idempotent. It has no terminal-start or order capability. `--check <staging_manifest>` is read-only and checks phase inputs, hashes, local-agent clock availability and single-pass/local-only settings. Missing/tampered settings fail closed. It always reports launch authority separately and never grants it.

Preflight command:

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/prepare_mt5_batch.py --check 'C:\Users\aungp\AppData\Local\EdgeLab\Backtests\MT5_DEV_PREP_20261214_R1\staging_manifest.json'
```

The backed-up normalized database retains 12 versions and 2 existing runs. An append-only journal preparation record binds this package to the three candidate identities. No planned run was misrepresented as a performed backtest, and no performance row was added. After an authorized run, preserve native report/deals, audit CSV where emitted, current settings, logs and hashes; ingest actual metrics and leave missing economics NULL. Sampled equity remains sampled. Preserve native end-of-window liquidation separately from strategy exits. Log-prefix hashes must be refreshed immediately before any Start.

## Validation and next owner decision

Focused warning-strict selection: 23 pytest checks passed, including 8 staging/source checks, 4 SD/Pivot checks and 11 database checks. Source-derived synthetic cases exercise actual translated MQL bodies: 26 NY4H Exec, 12 SD8EMA, 16 Pivot. They cover NY range/re-entry/stops/risk/daily cutoff and mocked order responses, finer-step sizing, stop geometry and core signals. These use mocked APIs and are not native execution proof. Staging tests cover idempotence, no-overwrite, changed pins, missing INI, tampered binary, new local-agent clock omissions, path escape and inability to grant a launch budget. Existing strict UTF-8/file-close fixes were brought from the research branch without dropping assertions.

Final full-suite and package recheck results are recorded in `config/research/mt5_three_candidate_batch_20261214/validation_receipt.json` when complete.

Final validation completed: full suite exited 0 under `-W error`, with 1,601 tests collected across 94 files and existing skips retained. This count reflects the selected preparation files restored onto the `main` base, not the larger research branch's separate OR4H suite. Staging preflight was rechecked and still reports 6 prepared runs, zero technical blockers, zero authorized launches and NOT_MEASURED performance. `git diff --check` passed.

The owner prioritized results over exhaustive reconstruction. A concrete proposal in `config/research/mt5_three_candidate_batch_20261214/owner_launch_proposal.json` requests **one performance launch for each candidate, 3 total / 0 retries**, on this exposed window, with explicit provisional-clock/cost limitations. It requests owner acceptance of skipping separate diagnostic passes and deferring independent review for preliminary exploration only. Alternatively, initial DIAG passes can be authorized separately; no automatic extra launch is bundled.

Current authorized launches: **0**, consumed: **0**. Reviews are pending for the exact staged packages or require explicit exploratory-only owner deferral. The governing [NY4H owner preregistration](../config/governance/ny4h_exec_v100_owner_preregistration_20261213.json) explicitly grants zero launches; the SD/Pivot supplied reviews recommend initial diagnostic work. Thus all preparation is concrete and complete before the owner decision. Source-derived tests or presence of a binary do not waive these conditions.

Next concrete task: owner approves the exact performance-only batch proposal (including skipped diagnostics/review deferral), or grants a diagnostic-only budget. Engineering can then perform the approved exclusive single launches, refresh prefixes, record consumption before Start and capture native results. Missing historical minutiae need not delay an approved preliminary run. OOS, chart/demo/live orders and promotion remain blocked; all results are UNVERIFIED / NON_PROMOTABLE.

Implementation receipt: STATUS=PASS (technical preparation), NOT_AUTHORIZED (launch); BASE/PARENT_SHA=85f50a6 (full SHA in preparation receipt); FINAL_SHA=NOT_COMMITTED; TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; TEST_COUNT=23 focused, full-suite receipt follows; TESTS=PASS (focused); CHANGED_FILES=selected candidate/review/test dependencies restored from research branch, staging tool/tests, NY4H executable source harness, batch specification/snapshot/proposal/receipts and this report; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO (preparation tool only; existing owner-supplied tester EAs retained); NEW_COMPILATIONS=0; TESTER_LAUNCHES=0.
