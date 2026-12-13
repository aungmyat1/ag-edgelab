# OR4H fakeout — separate strategy-family variant

Status: background baseline completed; corrected Sprint 1 assessment complete with evidence gaps still open, readiness `INSUFFICIENT_EVIDENCE`; edge_status UNVERIFIED. Candidate `OR4H_M5_FIXED0700_FAKEOUT_R1`. See [background results](BACKGROUND_RESULTS.md), [rework record](SPRINT1_CLOSURE_REWORK.md) and the [Sprint 1 gate record](SPRINT1_GATE_RECORD.md). No broader batch or OOS evaluation has started.
This is a strategy-family comparison, not another PivotEmaRsiScalper entry toggle. Previous packages and budgets remain immutable; the owner's new request authorizes this additional comparison arm.

Research records: [event ledger](CHANGELOG_LEDGER.md), [candidate index](CANDIDATE_REGISTRY.md), [baseline specification](versions/v1_00_baseline/SPEC.md), [run summary](versions/v1_00_baseline/runs/R_20261211T054051Z/SUMMARY.md), [future-version templates](templates/SPEC.md), and [deferred ideas](IDEAS.md). These indexes reference existing source/presets and external raw evidence; governance ledgers retain authority.

Latest: [read-only blocker diagnostics](BLOCKER_DIAGNOSTICS.md) recovered bounded tick queries and documented the two opening-range gaps. Standard STP live cost authority and M1 history remain unresolved. The current native snapshot does not confirm the earlier disabled-trading assumption; see its explicit correction. Sprint 2/3 remain on hold.

Subsequent [gap-closure progress](GAP_CLOSURE_PROGRESS.md) confirms research algorithmic trading off, external Python trading blocked and DLL imports off after an owner-authorized research-only settings correction. Cost binding and data qualification remain incomplete. [Live-cost evidence checklist](STANDARD_STP_EVIDENCE_CHECKLIST.md).

The [offline cost checker](COST_CHECKER.md) implements explicit spread/rollover arithmetic and incremental cash sensitivity. Its example is hypothetical and does not fill missing live-cost authority or alter EA rules.

Latest live-account evidence: [Live 5 cost findings](LIVE5_COST_FINDINGS.md) confirms the native real connection, contract and zero commission/fee on captured BTCUSD histories; representative spread and execution-cost authority remain incomplete. Original demo-only and screenshot records remain historical.

[Optional telemetry and Live 5 adapter](telemetry/README.md): observation-only indicator compiled cleanly but not installed/attached; partial observed binding and explicit-input cost stress prepared. Missing embedded costs/slippage remain NOT_ESTIMABLE; Sprint 2/OOS remain paused.

Subsequent [Sprint 1 continuation](SPRINT1_CONTINUATION.md) reconstructs conditional baseline spreads for all 92 positions, captures 56 sampled Live 5 windows across seven days, and records broker order/fill reference differences. Full execution-cost and historical-data qualification remain incomplete; no strategy replay or OOS started.

Sprint 1 closure: [gate record](SPRINT1_GATE_RECORD.md) issues verdict `INSUFFICIENT_EVIDENCE` (candidate neither rejected nor promoted) over [execution_cost_model.json](execution_cost_model.json), [historical_cost_transfer_policy.md](historical_cost_transfer_policy.md) and [data_qualification_audit.json](data_qualification_audit.json). Five cost tiers are published; the spread-only row reproduces the committed `+318.30395` scenario exactly, and every authority-carrying tier stays positive while the absolute upper envelope does not. Remaining blockers are account-specific execution-cost authority, a dated financing schedule, contemporaneous spread transfer and `DQ-1`/`DQ-3`/`DQ-4`/`DQ-5`. Sprint 2/3 stay paused.

## Exact rules

- A session starts at **07:00 fixed broker-server time**, ends at next day's07:00. All seven broker days where the symbol trades. No UTC, local-computer or New York conversion, no DST adjustment. The supplier's assertion that7 always corresponds to New York midnight is not accepted as verified. This tests the supplied fixed-clock hypothesis only.
- Build the opening range from exactly48 contiguous completed M5 bars in `[07:00,11:00)`. Missing/invalid bars fail closed, with a logged reason. At11:00 the10:55 opening-range candle cannot itself trigger a breakout. First eligible signal candle begins at11:00 and closes at11:05.
- A subsequent M5 **close** above range high arms a short setup; a close below range low arms a long. A wick alone does not arm. This is a close-outside rule, not a requirement that the entire candle body be outside.
- Wait for a later completed candle to close strictly inside both boundaries. Enter opposite the breakout on its next available tick, one attempt. Equality at either boundary does not trigger. Track the breakout extreme including boundary/re-entry candle wicks. A new opposite-side outside close supersedes the old setup; setup state resets at each session boundary and while occupied.
- One outstanding position/order for this magic and symbol. Multiple sequential setups per session permitted. No retry after a rejected candidate; a new outside-close/reclaim cycle is required. Positions are not forcibly closed at the daily session boundary.
- Stop beyond breakout extreme plus10points. When stop distance exceeds2.5 closed-bar ATR14, inspect the last6 completed M5 bars; use that structure only if it actually tightens the stop and remains on the protective side. **2.5ATR is a trigger for reassessment, not a guaranteed maximum stop.** Stop rounded outward to symbol tick grid; target rounded to nearest tick.
- Fixed2R requested target, tick rounding may cause a small ratio difference. No partial exit, BE, ATR trailing, EMA, RSI, pivot, weekday or additional session gate.
- Comparison risk0.5% equity, volume floored to legal steps, skip below minimum; planned loss via OrderCalcProfit, explicit broker-stop and margin checks; spread/stop <=12%. Market fills can cause realized risk to differ from planned risk. Slippage tolerance20points is retained from supplied code (Pivot family uses10); zero tester delay remains an assumption, not a measurement.

## Supplier preserved; repairs disclosed

`supplier_original.mq5.txt` preserves the extracted original without executing/installing it. Attachment and extraction hashes in supplier_provenance.json. Research source is separately named, not asserted equivalent to supplied code. Repairs:

1. Tester-only, non-optimization/non-forward guard and pinned research identity, no chart/demo/live execution route.
2. Strict48-bar range coverage replaces nearest-bar fallback, avoiding shifted/incomplete ranges.
3. Exclude opening-range candles from post-range signals.
4. Include return-candle extremes so the stop reflects the entire fakeout excursion.
5. One active directional setup; opposite breakout supersedes stale setup.
6. Separate range readiness from session trade latch, so a one-trade latch cannot be undone by recomputing the range. The prepared contract pins multiple trades ON; one-trade mode is not a tested parameter arm.
7. Strict no-round-up sizing; invalid symbol/risk metrics skip instead of forcing minimum volume. Risk uses equity0.5% rather than supplied balance1%; spread gate12% rather than15% for the common comparison budget. Fixed lots disabled.
8. Tick-aligned protection, signed stop geometry, broker distance and fail-closed margin checks.
9. Structure adjustment cannot widen the stop. ATR unavailable means skip rather than silently bypassing the enabled rule.
10. Log each candidate terminal reason and pre-request plan, inspect method retcode, distinguish accepted requests from actual fills. Check outstanding orders as well as positions.

Nine native anchor/size/boundary fixture cases passed in the recorded background run. Targeted Python tests cover trace closure/contradictions, encoding, stale broker fields, source boundaries and Sprint 1 accounting. These do not prove all-market correctness or a verified edge.

## Rules comparison, not a result

| Item | P1489 | P1490 | P1491 | OR4H R1 |
| --- | --- | --- | --- | --- |
| Setup | Pivot/EMA/divergence | Same original detector | EMA/RSI40-60 recovery + strict pivot reclaim |4H opening-range close-out/re-entry |
| Entry | Pivot limit, retry | Market, one attempt | Market, one attempt | Market, one attempt |
| Risk/spread |0.5% /12% |0.5% /12% |0.5% /12% |0.5% /12% |
| Exit | Half1R, BE, ATR runner | Same | Same | Full SL or2R TP |
| Eligible time | All broker hours | Same | Same | Signals after4H range until next07:00 |
| Recorded DEVELOPMENT performance | Net-41.22,5positions | Net-132.83,12positions | Net-164.36,8positions | Net+319.66,92positions |

Comparative differences include the setup, time eligibility, stop and exit model. Do not attribute a difference to one indicator or the range filter alone. The original three-arm comparison stays unchanged. The new four-arm package is separately registered in run_contract.json; identical fully captured existing runs may be reused only with complete identity/window/cost/data matching.

Original prepared comparison scope: BTCUSD M5, Model4, `[2026.08.01,2026.10.01)` broker dates, USD10000,1:500. The owner later superseded current-terminal-only execution with the retained isolated terminal, documented in ISOLATED_EXECUTION_ADDENDUM.md and isolated_runtime_relocation.json. No broader search or tuning has been run. RUN_AGENT_PROMPT.md is the historical preparation handoff, not a new launch authorization. `audit_log.py` checks this family's short OR4H log protocol; P1489_OBS auditor does not apply to this source.

The original preparation session lacked a tester connector; that historical block was later resolved through native startup INI execution. See BACKGROUND_RESULTS.md for completed evidence, preparation_receipt.json for historical staging paths, and build_receipt.json for compiler/source/binary hashes. Original sealed receipts are preserved; no build-size comparison establishes source equivalence.
