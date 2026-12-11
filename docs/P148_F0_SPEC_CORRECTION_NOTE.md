# PivotEmaRsiScalper v148: F0 specification correction note

Adopted by the owner on 2026-12-10 (Asia/Rangoon). This is the canonical
correction note for the original v148 source with `P148v3_F0.set`, subordinate
to repository governance and the exact source/settings identities below.
It supersedes imprecise conversational summaries, not strategy code or verdicts.

## Scope and identities

| Package | Automated routing | Additional regime gate | Partial exits | Status at note adoption |
| --- | --- | --- | --- | --- |
| Original `PivotEmaRsiScalper_v148` + `P148v3_F0.set` | Sweep first, confluence fallback | Absent | 50% enabled | Specification baseline only; no deployment approval |
| `PivotEmaRsiScalper_v148_H1_ARM_C_H1OFF` + `P148v3_H1off_P0U.set` | Sweep first, confluence fallback | Disabled | Disabled | RETIRED_NOT_PROMOTED; DEVELOPMENT_ALREADY_INSPECTED |
| `LiquiditySweepReclaim_v010_RegimeON` | Sweep only | Enabled | Disabled | Separate uncompiled, unfrozen, unverified draft |

Follow-up on 2026-12-10: the separate sweep candidate is now
`0.10.0-draft.2`, compiled with zero errors and zero warnings. It adds the
owner-specified run-level halt after three consecutive completed net losses,
without an in-run reset. This is a declared behavior revision, not a result for
the former baseline. Runtime reconciliation and economic replay remain unrun;
the candidate is unfrozen and UNVERIFIED. See
`config/research/liquidity_sweep_reclaim_v010/build_validation.json` and its
updated `manifest.json`. Original v148/F0 rules and parent retirement are unchanged.

A subsequent draft.3 revision adds explicit fail-closed pivot validity at all
four pivot consumers while preserving classic formulas and rounding. See
`pivot_guard_validation.json` in the candidate folder. Compilation passed;
calculation fixtures and runtime fault injection have not executed. This does
not change the original v148/F0 specification or establish an economic edge.

Draft.4 subsequently consolidates the guards, locks all 65 inputs and refuses
initialization while specification/cost/history pins are incomplete. It also
blocks optimization and forward passes. Its clean build is recorded in
`startup_guard_validation.json`; it is intentionally not replay-eligible.
No sample broker numbers or fee defaults have been promoted to authority.

The original files were read under:
`C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF\MQL5`.

| File relative to MQL5 | SHA-256 |
| --- | --- |
| `Experts/PivotEmaRsiScalper_v148.mq5` | `7e39f235ca1194b292a1fe04df91b4994327d837e79f1774e23de766675a1d31` |
| `Profiles/Tester/P148v3_F0.set` | `80f2ae4ec30683c0f53b9f5ca901c6c6f91587175e38cfde88c713772cec027d` |

Line references below refer exclusively to that original source hash. No claim
is made about the currently attached chart, account, loaded input state or EX5.

## 1. Branch routing and checklist scope

`ProcessAutoEntry()` evaluates the sweep branch first. Only if it returns no
signal does it evaluate the confluence fallback. They are not a single shared
sequential filter pipeline.

`PassesVideoRuleChecklist()` (line 451) has two call sites, both inside
`CheckConfluenceSignal()` (lines 725 and 780). It checks directional permission,
H1 trend, pivot-close proximity, M5 EMA alignment and RSI range. The sweep branch
calls the shared H1-trend, EMA-alignment and RSI helpers directly, then applies
its own pivot sweep/reclaim geometry. It does not call the complete checklist
or require its separate close-proximity test.

Exit management, called Rule 4 in ancestor comments, is not part of that AND
checklist. `OnTick()` (line 1786) runs pending-order management, then management
of filled positions, then automated entry processing. Exit protection is
evaluated on post-fill ticks, not only at bar-open signal evaluation.

The optional manual-entry gate also calls selected helpers directly rather than
the full checklist. `InpGateManualTrades=false` in F0. This note does not grant
manual or automated account-execution authority.

## 2. Sweep geometry

On the previous closed M5 bar, let `body=max(abs(close-open), _Point)`.
The point floor gives a nonzero minimum comparison body for dojis and prevents
a zero or near-zero body from making the wick threshold trivial. This function
compares products rather than dividing by the body.

Long: `low < pivot`, `close > pivot`, lower wick >= `2*body`, and
`close >= open*0.9995 OR lower wick > 2.5*body`.

Short: `high > pivot`, `close < pivot`, upper wick >= `2*body`, and
`close <= open*1.0005 OR upper wick > 2.5*body`.

The confluence fallback has different candle-confirmation geometry. Its optional
RSI-divergence checks are disabled by `InpRequireRsiDiv=false` in F0.

## 3. Entry, target and broker-distance rules

`ResolveEntryReference()` (line 566) prefers a suitable pivot level. Otherwise,
buy entry is `ask-0.5*abs(ask-SL)` and sell entry is
`bid+0.5*abs(SL-bid)`. This is not necessarily the midpoint of the signal bar.
The 20-point adjustment applies only when the candidate limit is on the wrong
side of the quote, not as a universal distance floor.

TP is the nearest eligible pivot beyond entry with reward/risk >= 1.5;
3.5R is the fallback, not a hard cap. Broker stop/freeze levels, normalization,
placement acceptance and modification acceptance require runtime verification.

## 4. Signal consumption

With retries disabled, both accepted orders and failed execution attempts mark
the signal bar consumed. A skipped pre-attempt evaluation is a different state.
Future telemetry should distinguish executed, rejected-and-consumed and
skipped-before-attempt. That is an instrumentation recommendation; no parent
code has been changed to implement it.

The concurrency guard is per symbol and magic, not globally one trade per EA.

## 5. Cost-buffer units and timing

For F0 advanced management (`InpBeBufferAtrMult=0`,
`InpMaxSpreadPointsCost=0`, `InpEnsureNetProfit=true`):

```text
risk_price_distance = abs(entry_price - initial_SL_price)
registration_spread_price = max(ask_at_registration - bid_at_registration, 0)
spread_points_at_registration = registration_spread_price / _Point
BE_buffer_price = 500 * _Point
costBuffer_price = registration_spread_price + BE_buffer_price
                 = (spread_points_at_registration + 500) * _Point

partial_activation_price_distance = 1.0 * risk_price_distance + costBuffer_price
BE_activation_price_distance      = 1.0 * risk_price_distance + costBuffer_price
trail_activation_price_distance   = 1.0 * risk_price_distance + costBuffer_price

long_BE_price  = entry_price + costBuffer_price
short_BE_price = entry_price - costBuffer_price
```

All summed terms are price distances. The implementation stores ask-minus-bid
directly in price units; it must not multiply that stored spread by `_Point`
again. If the stored spread is absent or nonpositive, management falls back to
current spread. Capture occurs at metadata registration, not necessarily the
exact limit-fill instant. See lines 959 and 1266-1286.

If `InpEnsureNetProfit` were false, the added activation offset would be zero;
the BE-placement buffer itself is not switched off by that flag.

With `_Point=0.01`, 500 points is a 5.00 quote-price movement. It is not a fixed
USD profit per position. Monetary P/L depends on volume, contract/calculation
mode, tick values and currency conversion; net P/L also includes actual fees
and swap. The buffer is a heuristic, not an authoritative commission/swap model
or a guarantee of positive net liquidation under all conditions.

ATR14 trailing uses 2x ATR and a 30-point improvement step, subject to broker
and cost-distance checks. Setting partial percentage to zero alone does not
disable minimum-lot partials; `InpUsePartial=false` is required.

## 6. Daily gate and variant boundary

The original daily gate pauses fresh detection when prior D1 range is below
0.60x D1 ATR14. Existing positions and pending orders continue to be managed.
Missing D1 history/ATR can fail open. Its diagnostic text labels an already
scaled threshold as ATR; this is a log-label issue.

The separate sweep draft changes daily/regime missing-data behavior to fail
closed and adds logging. This is a declared behavior change under its own
identity. Fail-closed handling is required for future unattended research in
this campaign; it does not retroactively alter the original source's behavior
or authorize unattended trading. No retired parent is reopened or promoted.

## Gated engineering verification: pending

No compilation, runtime verification or deployment occurred while adopting
this note. Keep the following stages distinct:

1. Select one exact source/set identity, pin its dependencies/compiler, compile
   only in a separate environment, and record output hash plus errors/warnings.
   A successful compile alone does not prove parity with an older EX5.
2. Establish isolated runtime/data paths, custom-symbol persistence, authorized
   history/lookback, clock/session rules, broker specifications and dated costs.
   The existing evidence blockers remain in force; no tester execution yet.
3. After those gates pass, run a defined, preregistered smoke window and reconcile
   placements, cancellations, partials, BE/trail modifications, failed/consumed
   signals, missing-data states and every fill/fee. A no-trade smoke cannot prove
   unexercised management branches. Any synthetic missing-data test is a
   separately identified engineering fixture, not economic edge evidence.
4. If chart/build parity is later explicitly in scope, compare loaded build and
   effective inputs read-only. Do not attach, reload or replace an active EA as
   part of a parity check. No chart state was inspected in this mission.
5. Engineering parity is separate from economic verification. Deployment remains
   outside this research repository's execution authority.

Source-to-set consistency does not confirm EX5 freshness, runtime behavior,
broker specifications, realistic execution costs or out-of-sample expectancy.
