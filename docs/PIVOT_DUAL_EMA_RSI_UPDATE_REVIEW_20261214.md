# Pivot dual-EMA RSI update — 2026-12-14

Owner update recorded as `PIVOT_DUAL_EMA_RSI_SUPPLIED_V1_20261214`, related to the existing Pivot EMA RSI family. Intake and database registration COMPLETE; implementation BLOCKED for a submitted specification/code conflict. Edge UNVERIFIED; performance NOT_MEASURED. This proposal does not inherit the v1.491 backtest result or launch allowance.

## Concrete changes

| Rule | Tested v1.491 r2 | New supplied starter code |
|---|---|---|
| Execution timeframe | M5 | M5 default |
| Higher-timeframe trend | Closed H1 close vs EMA50 required | No H1 filter implemented; prose mentions optional alignment |
| Execution EMAs | 21 > 55 > 100 for long, inverse short | 8 > 21 plus close > EMA8 for long; inverse short |
| RSI14 trigger | Up through 40 / down through 60 | Up through 50 OR 35; down through 50 OR 65 |
| Pivot levels | Prior broker D1 PP, S1, S2, R1, R2 | Prior broker D1 P, S1, R1 |
| Pivot entry | Signal candle intersects a level and closes strictly beyond it | Close > P for long, < P for short; no touch/reclaim required |
| Initial stop | Signal candle extreme plus 30 points | Extreme of last 12 closed candles, including signal, plus 10 points |
| Intended equity risk | 0.5%; tick-value sizing; legal half-volume split | 0.25%; OrderCalcProfit sizing; no split requirement |
| Spread cap | 12% of initial SL distance | 15% |
| Initial target | Nearest qualifying pivot >=1.5R; 3R fallback | Fixed 2R default; optional directional R1/S1 >=1.5R, else 2R fallback |
| Partial close | 50% at +1R | Absent |
| Breakeven | At +1R, entry spread +10 points buffer | Absent |
| Trailing | 2 ATR14 runner after partial/BE success | Absent |
| Position count | Same-symbol/magic occupancy guard | No occupancy guard; multiple entries may accumulate |
| Safety | Tester-only, single-pass, hedging account required | Dry-run default true; chart order calls possible when false; no tester lock |

The new source describes a different baseline, not a small management patch. No partial-close, breakeven or trailing manager is present. Preserving those would be an additional hybrid rule choice, not the literal supplied method. No such hybrid was implemented.

## Owner rule decision needed

The supplied long prose permits “above P, or reclaiming above P / S1”; the short prose permits “below P, or rejecting/reclaiming below P / R1.” The actual code unconditionally requires long close > P or short close < P and never tests a reclaim. A long S1 reclaim whose close remains below P cannot qualify in that code.

Choose one exact pivot policy:

- **A — supplied-code baseline (recommended for faithful implementation):** require long close > P / short close < P. No touch/reclaim test. Describe it as pivot bias, not a reclaim strategy.
- **B — alternative reclaim setup:** retain A as one route and additionally allow signal-candle S1 reclaim for long (`low <= S1 <= high`, close > S1), or R1 rejection for short (`low <= R1 <= high`, close < R1), even if the close remains on the other side of P. This adds an explicit extra signal route and requires owner selection.

Recommendation for the rest of this proposal: preserve the submitted EMA8/21, RSI50-or-35/65 triggers, 12-bar stop, 10-point buffer, 0.25% risk, 15% spread cap and fixed full-position exits. H1 remains disabled/absent in that baseline; do not claim it is implemented. Any retained v1.491 manager or added H1 toggle should be separately specified.

AGENTS.md requires: “If code and documentation disagree, stop and report the conflict rather than reinterpreting authority.” No dependent compilation or rule implementation was performed after identifying this conflict.

## Engineering fixes needed after rule resolution

The source repeats the final two-decimal volume-rounding bug: step-flooring followed by rounding to two decimals can increase volume/risk on fine-step symbols. A child should preserve broker-step precision, reject positive/invalid OrderCalcProfit estimates, validate risk and volume specs, add separate margin checks, read coherent quotes, validate broker stop/tick geometry and log actual request return codes. New MQL research code must reject non-tester execution and optimization/forward contexts. No live/demo chart execution is authorized. Occupancy behavior must be explicit; recommend one position per symbol/magic rather than accidentally accumulating entries.

These engineering gaps and the optional H1 omission are recorded explicitly; they are not represented as repaired or validated. The order-capable source is preserved as `.mq5.txt` and has not been installed or compiled.

## Evidence and validation

- Attachment: `C:/Users/aungp/.codex/attachments/69515c48-b1ec-4587-9c80-4c29d06a8f62/Pasted text.txt`; SHA-256 `4161989f8cbb5a1e0c8aff50dc493812afbfcbf364491086f0f28c9e7baf9d30`.
- Extracted source: `config/research/pivot_ema_rsi/submissions/20261214_dual_ema_v1/Pivot_Ema_Rsi_Scalper.mq5.txt`; SHA-256 `f251ff858043c9409e1b165b34e92f28114e6903e435e5ffefd561af6a47f1a3`.
- Binary NOT_BUILT. No native runtime tests or performance evidence. Video attribution is supplied by the owner, not independently verified here.
- Exact manifest/database/backup paths and hashes: `config/research/pivot_dual_ema_rsi_intake_20261214_result.json`. SQLite integrity_check passed; foreign_key_check returned no violations. Catalog has 10 versions and still 2 runs.
- Existing v1.491 source rehashed unchanged: `1f784e5164e58e7f4b2f4ddecde30e58aed82469096ebeb66befdda5ff22ea28`. Existing binary was not touched. No tester, broker or holdout operation occurred.

Implementation receipt: STATUS=PASS (intake), BLOCKED (implementation); BASE/PARENT_SHA=323fca5b66e529c352b40e9866189b55eb06c48a; FINAL_SHA=NOT_COMMITTED; TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; TEST_COUNT=0 new implementation tests; TESTS=NOT_RUN (intake only); validation=source hashes and SQLite integrity/foreign keys; CHANGED_FILES=preserved submission, extracted source text, submission manifest, database intake receipt and this review; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO.

Next concrete task: owner selects pivot policy A or B, and confirms whether the proposed single-position guard should apply. Engineering can then build and test a separately versioned tester-only child. No launch budget is granted by resolving source rules.

## Subsequent owner resolution

The owner supplied `Pivot_Dual_Ema_Rsi_Child_A.mq5`, explicitly selecting Policy A and the single-position guard, followed by an execution review with an instruction to apply suitable findings. This resolves the rule-selection blocker above. The resulting engineering child is `PIVOT_DUAL_EMA_RSI_CHILD_A_V1_01`; the preceding intake remains a historical snapshot. Current implementation/build/review dispositions are in [PIVOT_CHILD_A_V101_20261214.md](PIVOT_CHILD_A_V101_20261214.md). No tester launch authority was added by either submission.
