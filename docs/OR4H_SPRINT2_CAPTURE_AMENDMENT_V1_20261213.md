# OR4H capture amendment V1 — approved and frozen

Owner approval: explicit message in this conversation, 2026-12-13 Asia/Rangoon.
Parent protocol OR4H_DEMO_BASELINE_DEV_R1 SHA-256:
985a1af11eeeffba64ac3381d176ada7ef8125aa0c055e3c4010644fbd8174af.
This separately versioned amendment supersedes its full-equity/direct-margin
capture requirements only as stated here. Parent bytes/sidecar remain unchanged.

## Accepted measurement contract

1. Preserve every row and raw byte of the new run's native irregularly sampled
   balance/equity/deposit-load CSV. Retain minute-labelled timestamps,
   duplicate-minute points, observed intervals and rounding. Report native
   summary Equity Drawdown separately from sampled graph drawdown. No per-tick
   equity, intratick maximum or interpolated equity claim is permitted.
2. Set requested INI Leverage=100. Actual initialization log and report must
   both show 1:100 or the result is INVALID_OR_INCOMPLETE_EVIDENCE and the
   single launch is consumed. No added OnInit hook, candidate modification,
   recompilation, pre-bar-1 abort claim or automatic retry.
3. Cross-check native deposit-load percentages and native deal volumes against
   the pinned requested leverage and December 13 BTCUSD specification. Report
   calculation mode, contract/tick/volume facts and any anomalies. This is a
   sampled consistency check, not a direct tester OrderCalcMargin(1 lot)
   measurement or proof of a crypto cap. Do not infer precise position state
   at a second within a minute-labelled graph point; disclose ambiguous joins.
   Direct tester margin probe remains NOT_AVAILABLE and is no longer a blocker
   to this narrower research diagnostic. Old margin/live claims remain blocked.
4. Bind requested INI, preset, source/binary, actual native report, full run
   logs, deals receipt, graph receipt and refreshed specs to one run folder.
   Check source/binary/preset pins before launch and after completion. Reconcile
   native cash and final graph/report balance. Wrong-run, missing or malformed
   artifacts invalidate the capture; retain failures without relaunching.
5. Retain every tester boundary liquidation in net cash with its explicit
   label and separate contribution. No counterfactual exit or historical
   adapter/equity reconstruction. New extraction producers authenticate their
   own outputs only, not missing historical code.

## Frozen population and constraints

Unchanged research candidate c5cf9f54… with separately pinned binary 5b393b60…
and preset ab166e72…; fixed 07:00 broker anchor, exact 12% spread gate.
VTMarkets-Demo 1144985, BTCUSD M5, Model=4 real ticks, USD 10,000,
requested leverage 100, ExecutionMode=0 assumption, no optimization/visual/
forward. DEVELOPMENT [2026-08-01 00:00, 2026-10-01 00:00) broker labels,
with disclosed July 31 warm-up context. IS means this known DEVELOPMENT
population only; OOS/holdout NONE and unopened. No example IS/OOS windows are
adopted. One launch total, no smoke test/retry, external spend $0.

This yields only a sampled tester diagnostic. No historical financing/data/
clock authority, economic promotion, OOS eligibility, EDGE_VERIFIED or live/STP
permission follows. Current observations do not certify future or historical
conditions. Refresh specs before launch; retain changes and stop on unexplained
differences. Report losses, gaps and failures without adjusting the protocol.

## Prelaunch and next task

Prepare the unique output folder and exact INI, pin this amendment and all
three extraction/preflight producers, verify prior capability receipts and
candidate artifacts, refresh current demo specs and issue a separate launch
gate receipt. Its prelaunch PASS covers requested configuration and capture
feasibility only; actual leverage and completed evidence remain post-run gates.
Do not confuse the identity-only utility's launchable=false with a complete
owner-approved amended gate assessment; preserve its scope unchanged.

Next task after prelaunch passes: use the existing one-launch clearance for
the single known-DEVELOPMENT baseline and collect all declared artifacts.
