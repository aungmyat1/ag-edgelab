# OR4H R1 baseline specification index

- Recorded: 2026-12-11, retrospectively from already executed R1 records. This document is **not a pre-run preregistration**.
- Identity: `OR4H_M5_FIXED0700_FAKEOUT_R1`; source native v1.00. The supplied v0.1 label is a documentation alias only.
- Lineage: repaired supplier draft, not asserted source/binary/behavior parity. Preparation commit `7b92bea`; completed background evidence commit `f33a0ae`; Sprint 1 commit `82fdcd1`.
- Source, binary and exact preset: [artifact_refs.json](artifact_refs.json). Files remain at their existing version-controlled paths; no duplicate editable EA is created.

## Exact baseline behavior

BTCUSD M5, fixed broker-server session [07:00,next 07:00), all seven broker days where data exists. Build [07:00,11:00) from exactly 48 contiguous completed M5 bars; invalid/unavailable coverage fails closed. No New York or DST adjustment to the 07:00 anchor.

A completed close above the range arms a short; below arms a long. A later completed close strictly inside triggers the opposite market entry on the next available tick. Boundary equality is not a trigger. The 11:00–11:05 candle is the first eligible breakout candle; an ordinary subsequent reclaim cannot produce an entry before 11:10. Include re-entry wicks in the excursion extreme. Opposite-side outside closes supersede prior setups. One attempt per setup, one outstanding position/order for the symbol/magic; multiple sequential setups per session enabled. Positions may persist across session boundaries.

Stop beyond excursion extreme plus 10 points, rounded outward to tick grid. Stop-distance >2.5 closed-bar ATR14 prompts a last-six-completed-M5 structural alternative only if valid and tighter; this is not a guaranteed 2.5ATR stop cap. Full exit at SL or requested 2R target; target tick rounding applies. No partials, BE, trailing, EMA, RSI or pivot gate.

Risk 0.5% equity, OrderCalcProfit planned loss, volume floor with below-minimum skip, broker geometry/margin checks, spread/stop <=12%, magic 20261292. Deviation 20 points is a tolerance, not measured slippage. Follow the exact source and preset pins for the complete implementation contract.

## Executed population and environment

Known DEVELOPMENT [2026.08.01,2026.10.01), warm-up range July 31. MT5 Model 4, USD 10,000, 1:500, zero execution delay, non-optimization/non-forward. Isolated retained research runtime, local agent 3301; live trading/DLLs disabled. Owner's isolated-terminal override superseded the original preparation contract's current-terminal-only setting. Original contracts remain historical, not silently edited.

Observed demo financing/commission is not Standard STP live fee authority. UTC interchange uses disclosed published summer +03:00 binding for this interval only; source behavior always uses fixed broker-server labels.

## Decision criteria and current bounds

Original pre-run authority: [run_contract.json](../../run_contract.json) and execution addenda. Later [verification plan](../../EDGE_VERIFICATION_PLAN.md) defines future work; it does not retroactively preregister the baseline. Do not invent pre-run thresholds from observed results.

Current decision: HOLD/PARK broader work pending cost/data authority; edge_status UNVERIFIED. Missing authority means incomplete qualification, not proof of negative economics. Known baseline outcomes cannot become fresh OOS. Future behavior changes need a child identity, locked falsification criteria and valid data-role authorization. Only production verification can issue EDGE_VERIFIED.
