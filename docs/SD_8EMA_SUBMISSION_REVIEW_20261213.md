# Supply/Demand + 8 EMA submission — 2026-12-13

Submission recorded as `SD_8EMA_SCALP_SUPPLIED_V1_20261213`, family `SUPPLY_DEMAND_8EMA_SCALP`. Database intake COMPLETE; executable strategy update BLOCKED for rule resolution. Edge status UNVERIFIED; performance NOT_MEASURED.

No exact matching MT5 candidate was found in the current repository/catalog inventory. The existing ST_MTF_CONTROL_SHIFT_V1 shares supply/demand concepts but uses D1/H4/H1/M15 structure, BOS/FVG/OB and midpoint-limit entries. It is not this M5 EMA-cross method. NY4H and P1491 retain their separate identities and evidence.

## Submitted code behavior

| Component | Observed behavior |
|---|---|
| Signal timeframe | M5 default, configurable |
| EMA | 8-period EMA on close; compare completed shifts 1 and 2 |
| Zone search | Up to 60 completed bars; newest qualifying impulse first, base length 1 to 4, shortest qualifying base first |
| Impulse | Body at least 1.8 times average base body, bullish close above base high for demand or bearish close below base low for supply |
| Base bounds | Minimum low and maximum high of selected base; no separate tightness predicate or preceding-leg classification |
| Zone age | Impulse search starts at shift 2; current signal bar is excluded from zone creation |
| Zone selection | One most recent zone across both directions; not independent latest supply and demand |
| Zone touch | Inclusive overlap on either shift 1 or shift 2; no numerical near-zone tolerance |
| Long cross | Prior close <= prior EMA and signal close > signal EMA |
| Short cross | Prior close >= prior EMA and signal close < signal EMA |
| Wick | Enabled by default; lower wick for long / upper wick for short >= 35% of signal range |
| Stop | Zone low minus 5 symbol points for long; zone high plus 5 for short |
| Risk / target | 0.25% equity intended; default 2R target; 15% spread-to-stop cap |
| Freshness | No persistent invalidation, first-retest or consumed-zone tracking |
| Execution | Dry-run defaults true; false permits chart CTrade orders; not tester-locked |

The other narrated variations (standalone momentum candles, 3+ rejection wicks) are not implemented by this code. Video attribution is owner-supplied and has not been independently verified; no claim of exact video reproduction is made.

## Conflicts and recommended resolution

1. Prose says tight consolidation, but code checks only the impulse/base body ratio. Recommendation: retain the supplied numeric base detector for an initial baseline and describe it as an impulse-origin base, without claiming a measured tightness filter. A new width/ATR filter would be a separately approved rule change.
2. Prose permits previous close at/below EMA **or inside zone**; code requires an actual closed-bar EMA crossover. Recommendation: require the strict two-bar EMA cross for both directions.
3. Prose permits “near” the zone without defining distance; code requires inclusive overlap. Recommendation: exact overlap, no unspecified proximity allowance.
4. The two-bar touch test can count the departure/impulse candle at shift 2 as the touch when it overlaps the base; this does not prove a subsequent retracement. Recommendation: require a touch on a bar strictly later than the impulse, then an EMA confirmation on that touch bar or the following completed bar. This changes the supplied code and requires owner confirmation.

For the initial baseline, recommend retaining the stated 60/4/1.8 parameters, EMA8, wick enabled at 0.35, 5-point buffer, 0.25% risk, 15% spread gate and 2R. Retain latest-zone selection and do not silently add first-retest, multi-wick, momentum or zone-age filters. Their absence is an explicit limitation, not verified effectiveness.

Engineering changes required for any executable research child: tester-only lock; dry-run-only diagnostic with no order submission code; OrderCalcProfit sizing and separate OrderCalcMargin checks; reject below-minimum volume; floor using actual volume step; coherent SymbolInfoTick quote; valid numeric/input/history/sequence checks; broker tick-grid and stop-distance checks; run-bound audit records. None authorize live/demo chart trading or a tester launch. Supplied order-capable code is preserved as `.mq5.txt`, not installed or compiled.

AGENTS.md requires: “If code and documentation disagree, stop and report the conflict rather than reinterpreting authority.” This is why dependent implementation/compilation stops at the rule comparison, rather than selecting a discretionary retrace/base definition.

## Evidence and status

- Preserved submission: `config/research/sd_8ema/submissions/20261213/owner_submission.txt`; SHA-256 `0a53107074fe4a3c08527a18d274ed47f91246c5b1212b1020ea4a40572be95c`.
- Extracted source: `config/research/sd_8ema/submissions/20261213/SD_8EMA_Scalp.mq5.txt`; SHA-256 `aad7a9f7ff3a4bc3ed12abbee3268644b3def95e9c37f4bae2c21526ee6f99d0`.
- Binary NOT_BUILT; native tests NOT_RUN; performance NOT_MEASURED.
- Exact catalog/backup/manifest paths and hashes: `config/research/sd8ema_intake_20261213_result.json`. SQLite integrity and foreign-key checks passed. Catalog now has 8 strategy versions and still 2 runs.
- No existing frozen source/binary was modified; no tester launch, broker action or holdout data access occurred during this intake. Prior governance blocks remain in force.

Implementation receipt: STATUS=BLOCKED (strategy implementation), PASS (intake); BASE/PARENT_SHA=b224b857cad7b078772768f17437ecd6edccda2a; FINAL_SHA=NOT_COMMITTED; TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; TEST_COUNT=0 new strategy tests (no implementation); TESTS=NOT_RUN; validation=SQLite integrity/FK and source hash preservation; CHANGED_FILES=submission text, extracted source text, submission manifest, intake receipt, this report; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO.

## Subsequent owner diagnostic submission

The owner supplied `SD_8EMA_Diag_TesterOnly.mq5` as the implementation of the four confirmed rules and asked to apply it. This resolves the earlier pending rule choices. The new submission specifically requires overlap on the signal candle itself, a stricter rule than the earlier proposed touch-or-next-bar alternative. It also starts impulse detection at shift 3 rather than shift 2. Those explicit submitted choices are preserved in the derived v1.01 child.

Current engineering status and exact artifact identities: [SD_8EMA_DIAGNOSTIC_V101_20261213.md](SD_8EMA_DIAGNOSTIC_V101_20261213.md). The original draft and this earlier review remain historical evidence; they are not the current implementation disposition.

Next concrete task: owner selects broker/symbol and exposed DEVELOPMENT dates and grants a diagnostic launch allowance; engineering then freezes the run configuration. No launch is authorized or consumed by the source update.
