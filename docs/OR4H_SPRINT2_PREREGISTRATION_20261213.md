# OR4H single DEVELOPMENT baseline preregistration — 2026-12-13

Protocol version: OR4H_DEMO_BASELINE_DEV_R1. Owner decisions and exact window
are recorded before any launch under this protocol. **Execution status:
PRELAUNCH_BLOCKED.** Freezing this document does not certify capture feasibility.
Amendments must be separately versioned and hashed before launch.

## Hypothesis and population

Purpose: measure reproducibility and evidence completeness of the unchanged
research EA under explicitly requested 1:100 tester leverage and captured demo
context. This known-window diagnostic does not test unseen generalization or
issue an edge verdict. No date, parameter, rule or metric is selected from a
new result. Compare with the preserved 92-trade baseline descriptively; report
all divergences rather than requiring its profit to recur.

- Source SHA-256: c5cf9f5424cb6208816295d7053295162fe3f98c45e28d702590de3e062b7549.
- Binary SHA-256: 5b393b60e176ef3a421e25502179f8d1acd2854609f932228e6589661f1d3141.
- Preset SHA-256: ab166e72f84509f52b7ad83ce11e80a1507555b67299ce4c3911351bf1824d5d.
- Candidate: OR4H_FAKEOUT_V1_00; fixed 07:00 broker anchor, exact 48 M5 bars,
  spread gate 12%, equity risk 0.5%, TP 2R; all pinned preset inputs unchanged.
- Target: VTMarkets-Demo, login 1144985, retail hedging, exact symbol BTCUSD, M5.
- DEVELOPMENT [2026-08-01 00:00, 2026-10-01 00:00), broker labels. Existing
  July 31 warm-up/range context is known and must be identified separately.
  No UTC mapping is invented. OOS/forward/holdout: NONE; not opened.
- Model=4, every tick based on real ticks. Deposit USD 10,000; requested
  leverage 100; ExecutionMode=0 assumption; optimization and visual mode off.
- Budget: one tester launch TOTAL, including any initialization failure or
  invalid/incomplete run. No smoke test, automatic retry or optimization.
  External spend $0; no demo/live orders, account switches or STP promotion.

## Runtime boundaries and accounting

No source edit, candidate recompile or new OnInit hook. Existing closed-bar
strategy behavior and native self-tests remain as-built. Video/NY descriptions
do not override this particular candidate's 07:00/12% identity; this narrow
decision does not waive AGENTS.md's general conflict-stop instruction.

Actual tester leverage must be established from initialization log/report as
1:100. Any discrepancy invalidates the result; no assertion that an external
monitor can abort before bar 1 is made. A read-only snapshot outside the tester
cannot prove tester-internal leverage or effective margin. Establish a
supported tester-context margin/capture path before launch or remain blocked.

The December 13 11-member baseline manifest pin is
afba734581d237ad30629305ddbbd740f410b0df2377cda4ac8371a139ddf26d.
Refresh and compare current snapshots before use; retain swap -20/0, Friday
multiplier 3 as the accepted reference, not historical authority or settings
the immutable EA can enforce. Stop on unexplained specification differences.
Do not modify broker symbols to force matching values. Historical clock
authority remains separate; TimeGMT inside tester cannot validate UTC offset.

Include all actual closed trades in native net cash, commission and swap.
Retain any final tester-liquidated position, label TESTER_END_OF_TEST_LIQUIDATION,
and report its count/cash separately from strategy SL/TP. No extrapolated
later exit or selective exclusion. Exposed historical results are not OOS.

## Evidence acceptance — distinct from profitability

PASS_EVIDENCE_COMPLETE requires ALL of:

1. Source/binary/preset and every launch-config byte match their pins; target,
   symbol/window/model and actual leverage agree with this protocol.
2. Native orders/deals, complete run-bound agent log, report and candidate
   terminal counts reconcile without disappearing or duplicate records.
3. Full equity-series export has a supported capture mechanism, timestamps,
   sampling precision and valuation convention established BEFORE launch.
   A graph image, realized balances or reported maximum DD is not that series.
4. A prospective, explicitly versioned extraction receipt binds native inputs,
   mapping/schema, producer and outputs; it must not reconstruct or claim to
   authenticate the missing historical adapter. Risk derivation must be
   supported before R-based claims; otherwise mark R unavailable.
5. Current and tester-specific specification/margin observations are kept
   distinct; historical cost/data/clock limitations remain disclosed. No
   economic verification pass may be inferred from package completeness.

Otherwise INVALID_OR_INCOMPLETE_EVIDENCE, preserve all outputs and consume
the one-launch budget. Stop after one launch regardless of profitability.
Report trade counts, cash PF/net, supported R, drawdown with precision scope,
boundary contribution, data gaps and baseline divergences, including losses.
No N>=100 combined-IS/OOS shortcut or substitute EDGE_VERIFIED threshold is
introduced. Canonical production verifier gates remain unchanged and unused.

## Prelaunch disposition and next task

Identity hashes verified in both installed terminal locations. Exact window
and one-launch/no-retry budget resolved by the owner. **Still blocked:**
supported full equity-series export, tester-context margin capture and the
prospective receipt producer are not yet established for this unchanged EA.
The existing report only establishes aggregate equity DD, not the full series.
No runnable launch config is staged and no tester has been launched.

Next task: establish these three capture capabilities offline, using existing
platform/export interfaces without a smoke test or candidate modification.
Then issue a versioned prelaunch gate receipt and freeze any implementation
amendment before consuming the authorized single launch.
