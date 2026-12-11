# M5 v1.486 weekday and session comparison

Implementation compiled; paired market backtests NOT_RUN. Edge status UNVERIFIED.
No active terminal file, chart, order, position or setting was changed by this work.
New files are staged in a separate Common/Files handoff, not installed in the
active terminal. Unrelated research work is preserved.

## What the recovered history shows

The captured v1.485 A baseline (volatility/spread module OFF) has 13 closed
positions on BTCUSD M5, broker dates August 1 to October 1, 2026:

| Entry group | Closed trades | Recorded tester P&L | Win rate | Profit factor |
| --- | ---: | ---: | ---: | ---: |
| All days | 13 | -144.98 USD | 38.46% | 0.6249 |
| Weekday entries | 12 | -95.37 USD | 41.67% | 0.7170 |
| Weekend entries | 1 | -49.61 USD | 0% | 0 |

The weekend trade entered Sunday August 23, 2026 at 13:41:13 UTC under the
inherited declared clock model (broker timestamp 16:41:13). It exited the
same Sunday. Commission and swap are recorded as zero in this captured native
deal ledger; this is not authority for future broker costs or Bybit costs.

This table is a descriptive partition, **not a weekday-only backtest**. Removing
a trade can change later equity sizing, position availability and orders.
One weekend trade cannot establish the benefit of excluding weekends.
No spread-at-submission or intratrade equity series is available, so weekend
spread statistics and drawdown contribution are not estimated.

`analyze_weekends.py` reconciles round-trip monetary totals to the deal ledger
using decimal arithmetic and assigns groups by entry fill time. It does not
infer the broker's clock from the execution host timezone. The inherited
UTC+2 standard/EU-DST model is declared, not independently verified historical
broker-clock authority. The analysis is saved in `weekend_attribution.json`.

## Experiment definition

New child identity: P1486_M5_UTC_ON_WEEKDAY_SUBMISSIONS_V1.
Parent: hash-pinned v1.485, master volatility/spread filter OFF, which has
observed baseline parity with the v1.432 UTC-ON strategy on this window.
Neither parent nor live presets are changed.

At the owner's request both schedules are included as a fixed 2x2 comparison.
The earlier two-arm preparation was extended before any new market run.

| Arm | Weekdays only | UTC session gate | New-submission schedule |
| --- | --- | --- | --- |
| ALL_DAYS | false | ON | All days, 13:00–17:00 UTC |
| WEEKDAYS | true | ON | Monday–Friday, 13:00–17:00 UTC |
| ALL_DAYS_24H | false | OFF | All days, 24 hours |
| WEEKDAYS_24H | true | OFF | Monday–Friday, 24 hours |

All four retain the VolSpread master OFF, inherited 12% spread cap, 0.50% risk
and magic 20261266. Other strategy/broker gates still apply: 24-hour eligibility
does not guarantee continuous quotes or entries.

The new gate checks **actual submission time** in modeled UTC, not the prior
closed candle's weekday. Saturday 00:00 inclusive to Monday 00:00 exclusive
blocks fresh order submissions. It is checked both before automatic signal
processing and at execution. Closed-bar signal/session behavior is unchanged.

Pending-order management and open-position management run before automatic
entry every tick, including weekends. Existing pending orders are retained
and may fill on weekends. Existing stops, exits, trailing and cancellation
rules continue unchanged. This is a **weekday submission** experiment, not a
zero-weekend-exposure or forced-Friday-liquidation strategy.

`WEEKDAY_V1` logs blocked observed M5 bars, not rejected unique signals or
counterfactual trades. The tester-only protections remain: M5, auto entry,
magic 20261266, no optimization/forward execution. Init additionally requires
the VolSpread master OFF. The UTC session gate is the declared second factor;
the weekday gate uses modeled UTC even when the session gate is OFF.
Four native UTC weekday-boundary cases run at init; require
`WEEKDAY_SELFTEST PASS cases=4` in addition to the inherited ATR self-test.

## Build and execution status

Both Regular and AVX2 + FMA3 builds compiled with zero errors and zero warnings.
The AVX2 build is the nominated research artifact. Compile success is not a
terminal-load or tester-runtime proof. `compile_avx2.log`, build metadata and
the handoff manifest identify the exact build; a terminal load check remains
necessary. MetaEditor documents its architecture selection and compatibility
rules in the [official compilation help](https://www.metatrader5.com/en/metaeditor/help/development/compile).

No backtest was launched. `results.json` intentionally contains no simulated
weekday-only metrics. The single weekend loss motivates a bounded diagnostic
comparison only, not parameter selection or a larger-window search.

## Native run procedure

1. Verify the handoff manifest, protected-parent hashes and current terminal
   tester idleness. Retain current-terminal safety restrictions: no restart,
   login/Algo Trading changes, live chart edits, live orders, or overwrites.
2. Before evaluating market data, commit the exact source, presets and contract
   and record the commit in an additive run receipt. Record current-terminal
   owner authorization for these four runs; do not rewrite historical prohibitions.
3. Install only this child into a new v1_486 research folder. Install the presets
   with the `p1486_` prefix used in the four templates. Resolve templates to unique
   UTF-16LE BOM/CRLF configs. Never enable ShutdownTerminal. Use local agents only.
4. Run ALL_DAYS first on the fixed contract window. Export its native report and
   order/deal tables immediately, before launching another job. Verify inputs,
   Model=4, boundaries, no fallback, completion and self-tests. Compare trade rows
   with the recovered A capture; stop if baseline identity drifts.
5. Run WEEKDAYS, ALL_DAYS_24H and WEEKDAYS_24H on the same frozen history/settings.
   Export immediately after each run. Compare weekday exclusion within each
   schedule, then compare schedules within each weekday policy.
   Audit new order submission weekdays, including unfilled limits. Weekend fills
   of preexisting orders are permitted under the stated policy.
6. Reconcile native profits/costs, trade counts, initial cash risk and equity
   drawdown. Do not infer the new outcome by subtracting Sunday's loss.
   Report sample limitations, actual weekend submissions/fills and gate counters.
   Costs or R metrics without evidence remain NOT_ESTIMABLE.

No threshold tuning, Friday forced closure, historical data alteration, OOS or
sealed holdout access is included. Only the two declared factors may vary.
