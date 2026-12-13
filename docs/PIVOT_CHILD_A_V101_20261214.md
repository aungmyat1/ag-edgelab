# Pivot dual-EMA RSI Policy A child v1.01 — 2026-12-14

The owner-supplied Policy A child and suitable execution-review findings have been applied to a separately versioned candidate, `PIVOT_DUAL_EMA_RSI_CHILD_A_V1_01`. Implementation, clean compilation and database registration COMPLETE. Launch readiness INCOMPLETE; edge UNVERIFIED; performance NOT_MEASURED. No tester launch, broker action or holdout access occurred.

## Confirmed strategy and management

- M5; prior completed broker D1 produces traditional P, S1, R1.
- Buy: latest closed M5 close > P, EMA8 > EMA21, close > EMA8, and RSI14 crosses upward through 50 **or** 35. Previous RSI equality qualifies; current RSI must be strictly beyond the threshold.
- Sell: inverse P/EMA conditions, with RSI14 crossing downward through 50 **or** 65. Both RSI routes are always active; there is no extreme-route disable input.
- No H1 filter, pivot-touch/reclaim route, wick filter or added session rule.
- Initial SL: last 12 completed M5 bars' extreme, including signal, plus 10 symbol points. Stops rounded outward to broker tick grid before sizing and spread evaluation.
- Intended equity risk 0.25%; OrderCalcProfit loss-based step-floored sizing; no minimum-volume inflation. Separate OrderCalcMargin check. Maximum spread / finalized stop distance 15%.
- Fixed full-position 2R TP by default. Optional pivot mode uses R1 for buy / S1 for sell only if directional and >=1.5R; otherwise it explicitly logs FIXED_RR fallback. Target tick quantization can slightly change the nominal ratio.
- One open position per symbol/magic; disabling the baseline guard is rejected on initialization. No partial closes, breakeven or trailing management.

Dry-run defaults true. Explicit false allows simulated tester market orders only. Both lifecycle entry points reject non-tester, optimization and forward contexts. M5 chart/timeframe is required. No live/demo chart execution was added or performed. Dry-run plans do not create positions, reserve margin, change equity or simulate exits.

## Engineering repairs and review disposition

The preserved source was used as the parent, not overwritten. The v1.01 child adds finite input/bar/indicator/volume/margin checks, coherent SymbolInfoTick quotes, symbol filling mode, final lot-risk recheck, directional tick-grid stops/targets and broker stop-distance checks against bid for longs / ask for shorts. Upward lot-floor epsilon was removed. Order counters require DONE or DONE_PARTIAL in addition to CTrade success, rather than treating the boolean as a confirmed fill.

The owner-supplied review is preserved byte-exact in `config/research/pivot_ema_rsi/submissions/20261214_policy_a/owner_supplied_review.txt`. Its reported APPROVE WITH CONDITIONS applies to a prospective initial dry-run diagnostic; it is not a launch grant or proof that the repaired binary has been independently reviewed. Reviewer identity, signature and hash-bound acceptance of this frozen child are NOT_ESTABLISHED. [Review disposition](../config/governance/pivot_child_a_review_disposition_20261214.json) maps every finding:

| Finding | Applied disposition |
|---|---|
| C1: no native artifacts/runtime | Added clean compile log/binary and frozen draft preset; native runtime, final INI and economic evidence remain unavailable |
| C2: request/fill price and margin basis | Added quote timestamp, requested bid/ask, estimated stop loss and margin, broker-reported result price/deal/order/retcode. No claim of verified fill-price parity or a demonstrated broker mismatch |
| M1: closed-bar discipline | Preserved D1 shift 1 and M5/indicator shifts >=1; shift 0 timestamps detect new bars only |
| M2: RSI extreme routes | Documented both routes always active |
| M3: occupancy scope | Documented positions-only symbol/magic guard; no pending-order lock or protection against other magics on a netting account |
| M4: TP fallback | Added explicit FIXED_RR / PIVOT_R1 / PIVOT_S1 plan telemetry |
| M5: confluence/overfitting | No tuning, ablation, multi-symbol, OOS or promotion claim performed |

The code's quote-time OrderCalcProfit/OrderCalcMargin observations are estimates, not fill-time risk or historical contract/financing authority. Actual spread, commission, swap, slippage and requested-versus-fill reconciliation require separately authorized native evidence. Conditional future tester steps in the review were not executed.

## Artifact identity

| Artifact | Path | SHA-256 |
|---|---|---|
| Source | `config/research/pivot_ema_rsi/policy_a_v101/Pivot_Dual_Ema_Rsi_Child_A_v101.mq5` | `cfd8552cf92ada2e8525b79e4b17113fc48d80066aec99a16f7092603dd22b56` |
| Binary | `config/research/pivot_ema_rsi/policy_a_v101/Pivot_Dual_Ema_Rsi_Child_A_v101.ex5` | `88297ff180999f9086a0f2eeb3d7b7a472b99ddaeadef1342b3905f67bd8b7b0` |
| Draft preset | `config/research/pivot_ema_rsi/policy_a_v101/Pivot_Dual_Ema_Rsi_Child_A_v101.set.draft` | `37af0f2672792ea6321bb1ffe40ea989feaa1984f57cf18e3229619140afbf27` |

Build log: `C:/Users/aungp/AppData/Local/EdgeLab/Backtests/Pivot_Child_A_v101_build_20261214/compile.log`. Installed MetaEditor: **0 errors, 0 warnings, 1039 ms, X64 Regular**. Compiler, compiled source, binary, includes/dependency snapshots, source tests and both submissions are pinned in `config/research/pivot_ema_rsi/policy_a_v101/build_manifest.json`.

Application/database/backup paths and hashes are in `config/research/pivot_child_a_v101_application_20261214.json`. Catalog has 11 strategy versions and still 2 runs. SQLite integrity passed with no foreign-key violations. The child has no performance/run row. The original v1.491 tested artifacts/results, P1490 quarantine, NY4H and SD8EMA candidates remain unchanged.

## Validation and next gate

Two focused warning-strict pytest checks passed. One runs 16 synthetic cases from translated actual MQL function bodies: Policy A boundaries, both RSI routes, EMA confirmation, fine/non-power-of-ten volume steps, minimum/maximum volume, invalid loss/specs, occupancy, bid/ask-side stop geometry and margin failures. The other checks tester/closed-bar/telemetry source contracts. Mocked APIs and syntax translation do not establish native MQL parity. Broader validation is recorded in `config/research/pivot_child_a_v101_validation_20261214.json` when complete.

Final broader check completed: full repository suite exited 0 with warnings treated as errors and existing skips retained. All 27 manifest members matched their pinned size/hash; SQLite integrity and foreign keys and `git diff --check` passed. This closes engineering validation, not native runtime or independent verification.

Remaining limitations include positions-only occupancy, mutable account effects outside this magic on netting accounts, no missing-bar continuity guard, and selected counters that do not classify every data/geometry rejection. These preclude treating the current logger as a complete economic or funnel-verification ledger.

Next concrete task: owner approves broker/symbol, exposed DEVELOPMENT dates, modeling/deposit/leverage bindings and a diagnostic-only launch budget. Engineering then freezes a run-bound INI/capture package and checks the initial dry-run preflight. No guessed INI or run identity was generated. Current launch allowance is 0; performance/OOS launches remain unauthorized. The frozen repaired package also needs reviewer acceptance before relying on the supplied conditional review as audit clearance.

Implementation receipt: STATUS=PASS (implementation/build/registration), NOT_READY (launch); BASE/PARENT_SHA=323fca5b66e529c352b40e9866189b55eb06c48a; BASE_TREE_SHA=34ddefc1ed72a5bd1c4194fc1f01c72fba83b615; FINAL_SHA=NOT_COMMITTED; TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; TEST_COUNT=2 focused / 16 internal cases; TESTS=PASS (focused); CHANGED_FILES=preserved source/review submissions, child source/binary/preset/build manifest, source-derived tests, review disposition, application/validation receipts, this report and intake-review addendum; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=TESTER_ONLY_SIMULATED_ORDERS (owner supplied; default dry-run true); LIVE_DEMO_EXECUTION_ADDED=NO.
