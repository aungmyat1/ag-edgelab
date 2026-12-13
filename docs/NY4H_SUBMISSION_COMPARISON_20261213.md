# Owner-supplied NY4H EA comparison — 2026-12-13

Status: recording and offline source comparison COMPLETE. The supplied EA is a distinct implementation, not the frozen OR4H v1.00 candidate. No performance evidence exists for this submission. No compile, repair, tester launch, broker action, candidate promotion, or OOS access was performed.

## Preserved record and reference

The full attachment is preserved byte-for-byte as [owner_submission.txt](../config/research/ny4h_reentry/submissions/20261213/owner_submission.txt). Its fenced MQL5 source is extracted without code edits into a non-executable review file, [NY_4H_Range_5M_Reentry_EA.mq5.txt](../config/research/ny4h_reentry/submissions/20261213/NY_4H_Range_5M_Reentry_EA.mq5.txt). The [manifest](../config/research/ny4h_reentry/submissions/20261213/submission_manifest.json) records hashes and provenance. This is a submission record, not candidate registration or launch authority.

Comparison reference: `OR4H_Fakeout_Research_v100.mq5` from the preserved bundle for `R_DEV_20261213T083207Z`. Its raw SHA-256 was checked against the recorded pin `c5cf9f5424cb6208816295d7053295162fe3f98c45e28d702590de3e062b7549` before comparison. The latest terminal test was a separate `P1144985_TesterProbe` readiness probe; it is not the strategy reference here.

## Rule and implementation comparison

| Area | Submitted NY4H source | Tested OR4H v1.00 source |
|---|---|---|
| Broad setup | Closed M5 breakout followed by re-entry; fade direction; 2R target | Same broad setup and target |
| Clock | NY date and 00:00–04:00 window through automatic/manual conversion | Fixed broker 07:00–11:00 window; no NY conversion |
| Default clock implication | With winter offset 2, automatic formula algebraically gives server minus 7 hours both in DST and outside it | Fixed 07:00 anchor explicitly declared |
| Range completeness | Accepts any found window bars and minimum height 20 points; no exact 48-bar continuity check | Requires exactly 48 contiguous valid M5 bars and positive range |
| Lock timing | Uses latest closed bar's opening-hour label; normally locks at first tick of 04:05 NY after the 04:00 bar closes | Can lock at 11:00 broker; evaluates only closed bars opening at/after range end |
| Re-entry boundary | Inclusive: close equal to either boundary counts inside | Strictly inside; boundary touch alone does not trigger |
| Session end/reset | Entry-bar opening time before 22:00 NY; resets on NY midnight | Entry before next 07:00 broker anchor; session state resets there |
| Equity risk | 0.25% default | Fixed 0.5% |
| Small/invalid sizing | Fixed-lot fallback and minimum clamping can exceed fractional risk budget | Rejects invalid sizing or below-minimum volume; checks planned risk cap |
| Sizing method | Tick-value formula; lot normalization to two decimals | OrderCalcProfit; floor to broker volume step with eight-decimal normalization |
| Spread gate | 15% of stop distance default; configurable/disableable | Fixed 12%; executable ask-minus-bid |
| Stop buffer / ATR | 10 points, ATR(14), threshold 2.5 | Same nominal values |
| Wide-stop fallback | 12 bars; uses signal close to assess raw distance; missing ATR retains raw stop | 6 bars; executable entry quote; missing ATR rejects candidate |
| Stop validity | Absolute distance; digit rounding; no explicit directional or broker minimum-distance gate | Directional distance; tick-grid rounding; broker stop-distance checks |
| Frequency | Maximum three trades per NY day default | Multiple trades allowed, no daily count cap |
| Occupancy/state | Counts own positions only; keeps tracking breakout states while occupied; dry-run has no simulated positions | Checks own positions and pending orders; resets breakout while occupied |
| Execution scope | Dry-run default; disabling it exposes Buy/Sell without tester-only guard | Tester-only; optimization/forward rejected; retail hedging required; pinned inputs |
| Request acceptance | CTrade boolean used as execution success | Boolean plus accepted result-code checks |
| Margin | No explicit pre-order margin calculation | OrderCalcMargin and free-margin check |
| Audit | Signal/skip logs and daily counter | Candidate terminal reasons, request/accept counts, range count, summary and native self-test |
| Magic | 114498502 | 20261292 |

Both reset the opposite breakout on a completed close through the opposite range edge, incorporate the re-entry bar's extreme, and use fixed SL/TP with no explicit break-even or trailing logic. Neither ATR threshold guarantees the final stop is capped to 2.5 ATR: both can retain the original stop when no suitable tighter swing exists.

## Defects and text-versus-code conflicts

The supplied text describes a complete EA, but `OnTick()` references `g_lastBarTime` three times while the source declares only `g_lastM5BarTime`. Static inspection identifies an undeclared identifier and expected compilation failure. This was recorded without repairing or compiling it.

The narrative says the full four-hour range is confirmed. The implementation requires only one or more found window bars, so incomplete history can produce a locked partial range. The comment describes a nearby/nearest swing, whereas the loop selects the lowest eligible low or highest eligible high over its lookback, not a confirmed nearest swing pivot. These conflicts are reported as supplied; neither the prose nor the source was silently reinterpreted as authoritative strategy semantics.

The automatic timezone routine assumes the broker changes offset using the same US DST flag as New York. With its default winter offset, DST cancels algebraically and produces a fixed seven-hour shift. This does not establish historical America/New_York alignment for a broker with a different seasonal clock policy. No current or historical broker DST claim was verified in this offline comparison.

Dry-run only logs attempted signals and increments a counter; it does not simulate fills, open-position occupancy, SL/TP outcomes, or an equity curve. Therefore its default output cannot be compared as a trading backtest against the native OR4H result.

## Performance attribution and next task

The [completed OR4H baseline](OR4H_SPRINT2_BASELINE_RESULT_20261213.md) reported 92 trades, 33 wins / 59 losses, net +$319.66, cash PF 1.1105091941, and maximum native equity drawdown $813.39 (7.74%), from $10,000 initial balance, on BTCUSD M5 for [2026-08-01, 2026-10-01). Those results belong solely to the pinned tested implementation and settings. They cannot establish performance of this supplied source, and there is no basis to predict which implementation performs better from source differences alone.

The broader edge objective remains UNVERIFIED / INSUFFICIENT_EVIDENCE; production verdict NOT_ISSUED. Existing launch budget remains consumed. Next concrete task, if this submission is to become a candidate: owner resolves intended semantics for the reported text/code conflicts, then a separately versioned tester-only repair and explicit comparison protocol can be prepared. A new run requires its own governed authority; this recording does not create it.
