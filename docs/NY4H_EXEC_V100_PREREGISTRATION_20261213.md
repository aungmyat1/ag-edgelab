# NY4H_REENTRY_EXEC_V1_00 — performance-capable candidate preregistration

Status: **PREREGISTERED / COMPILED / NOT LAUNCHED**. edge_status=UNVERIFIED;
promotion_status=NON_PROMOTABLE_PROVISIONAL_CLOCK. This document records the
owner's directive to accept the P1491 `REJECT / BLOCK` verdict, proceed with
Path B + Option (b), and preregister a separate performance-capable NY4H child.
It authorizes **zero** launches.

## Why a new identity

`NY4H_REENTRY_RESEARCH_V1_02` (`11725fc3…` / `a2215bf7…`) is dry-run-only with
no order path, so it cannot produce P/L. `P1491_EXP_DEV_20261213T160433Z` is
rejected for promotion (see the independent review). This candidate is a
distinct child with a real order path, a new magic, and its own budget.

## Identity and build

| Artifact | SHA-256 | Bytes |
|---|---|---|
| Source `config/research/ny4h_reentry/exec_v100/NY4H_Reentry_Exec_v100.mq5` | `626ef2259665c0cd3a5d8667cbb5880ff118085cf56397face3d7b84e50b59e7` | 14,369 |
| Binary `…\Backtests\NY4H_exec_v100_build_20261213\NY4H_Reentry_Exec_v100.ex5` | `8b49de27b9e2ab78e82723252f0fc09148a53fd814ccbb169cc638ab69087c5c` | 45,232 |
| Compile log | `4ec6b42ece36ce310ebbf72e372bfd4190ccceeaa2f37b6b17ad3d02fc2bff68` | 6,714 |
| Compiler `MetaEditor64.exe` | `197dc3a0bf13409832efc229530c9d834e8259c75ea31adbdf989901fb704b01` | 70,516,152 |
| Preset draft | `6cc33b4a9d77256af70a0d704ff42e330f98e3f4d56232c6e34bb969be885def` | 505 |
| INI draft | `2416975ef15e5f93ea7ef5389a38fa5eafdcf2e9b88bbfca1c82fb16e7fd72cf` | 365 |
| Provisional clock schedule | `d61504845c555b8302ee417c4579ed48fefa6929a5bc3516fa32d05660e61434` | 87 |

Compiler result: **0 errors, 0 warnings, 2446 ms, X64 Regular**. Dependencies:
`Trade/Trade.mqh` plus built-in MQL5 APIs. Magic `114498506` — collision-checked
against every magic in the repository (none match).

## Execution gating

The order path exists but is **double-gated**: `InpDryRun=true` and
`InpExecAuthorized=false` are both defaults, and `OnInit` returns
`INIT_PARAMETERS_INCORRECT` if `InpDryRun=false` while `InpExecAuthorized=false`.
`Context()` additionally requires `MQL_TESTER && !MQL_OPTIMIZATION && !MQL_FORWARD`.
There is no chart, demo, or live route.

## Rules (unchanged from the approved v1.02 contract)

48 completed M5 bars 00:00–04:00 NY; explicit dated clock schedule with
transition-day rejection; strict interior re-entry (`RangeLow < close < RangeHigh`);
breakout extreme reset on side switch with re-entry-bar inclusion; 10-point stop
buffer; 2.5×ATR(14) trigger for 12-bar structural tightening (strictly tighter
only, no arbitrary clamp); **0.25% equity risk via `OrderCalcProfit`** (not the
tick-value approximation P1491 used); step-floor with below-minimum rejection;
clamp-down to `SYMBOL_VOLUME_MAX` only with an explicit `SIZE_CLAMPED_TO_MAX_LOT`
audit event; 15% spread-to-SL gate; 2.0R target; 3 qualified plans per NY day;
22:00 NY cutoff; consume-on-failed-gate; occupancy guard; fixed SL/TP only.

## Provisional clock (Path B)

`InpClockAuthorityId = PROVISIONAL_DIAGNOSTIC_ONLY_UNVERIFIED_BROKER_CLOCK`,
schedule `server_minus_ny_seconds`:

| From (server epoch) | To exclusive | Shift | Label |
|---|---|---|---|
| 1785542400 (2026-08-01 00:00) | 1792900800 (2026-10-25 04:00) | 25200 (+7h) | A |
| 1792900800 | 1793520000 (2026-11-01 08:00) | 21600 (+6h) | B (assumption) |
| 1793520000 | 1798761600 (2027-01-01 00:00) | 25200 (+7h) | C |

This is an **owner-authorized assumption, not broker evidence**. Segment B is
explicitly labelled an assumption. Any day whose 48-bar window straddles a
segment boundary is rejected by the EA. Every run under this schedule is tagged
`NON_PROMOTABLE_PROVISIONAL_CLOCK` and cannot support live/demo promotion or
sealed-holdout evaluation.

## Telemetry contract

Run-bound CSV with `FileFlush` and overwrite refusal; columns cover run/event/
reason, server and signal-bar times, NY day, side, range bounds, entry/SL/TP,
lots, planned risk, margin, spread %, equity, retcode, order and deal. A post-run
UI screenshot alone is explicitly **not** sufficient evidence.

## Preregistered gates before OOS or demo

1. **Execution & accounting integrity** — 0 unlogged order rejections; exact
   volume conservation across entries/exits; non-null net P/L and cost fields in
   catalog ingestion.
2. **Minimum sample & cost realism** — Real ticks compared against 1m OHLC across
   EURUSD-VIP, GBPUSD-VIP, USDJPY-VIP, XAUUSD-VIP with realistic
   spread/commission/swap.
3. **Expectancy & risk floor** — positive net expectancy and PF > 1.0 across the
   preregistered in-sample window, controlled drawdown, no single-trade or
   single-day outlier dominance, then an untouched out-of-sample check.

These are owner-preregistered gates for this candidate. They do not retroactively
reject the 92-trade OR4H baseline and are not a substitute for the canonical
production verification policy.

## Budget and boundaries

Performance launches authorized **0**; consumed 0; retries 0; OOS launches 0.
Sealed holdout not accessed. P1490 quarantine unchanged. NY4H v1.02 dry-run
allowance unchanged (1 remaining, 0 retries). P1491 retained as
`PRELIMINARY_EXPLORATORY_NON_PROMOTABLE` and rejected for promotion.

## Next gate

The owner must authorize the single performance launch (`InpDryRun=false` +
`InpExecAuthorized=true`) and a reviewer distinct from the implementing agent
must audit the frozen package. Qualified historical clock records must replace
the provisional schedule before any promotion.
