# OR4H authorized DEVELOPMENT baseline — 2026-12-13

**Run completed normally; applied leverage verified as 1:100.**
Run ID R_DEV_20261213T083207Z. Capture disposition:
COMPLETED_WITH_DECLARED_SAMPLED_MARGIN_LIMITATIONS.
edge_status=UNVERIFIED; production verdict NOT_ISSUED; OOS NOT_RUN.
The single launch is consumed; remaining launches=0. No retry performed.

## Frozen scope and execution

Owner instruction `go` followed the approved preregistration and capture
amendment V1. Loaded the pinned INI through the existing terminal's tester
settings interface, without restarting the terminal or changing its account
or chart trading controls. Before Start, recorded exclusive-create
launch_consumption.json: consumed 1, remaining 0. The original launch_budget.json
is the initial preparation snapshot and is superseded for current counts by
that consumption event; it was preserved to retain its manifest identity.

The observed tester UI showed the research EA, BTCUSD M5, approved dates,
real ticks, deposit 10,000 USD, leverage 1:100, disabled optimization and
unchecked visualization. Pressed Start exactly once. The new log block records:

- Expert OR4H_Fakeout_Research_v100, BTCUSD M5 on VTMarkets-Demo,
  [2026.08.01 00:00, 2026.10.01 00:00), known DEVELOPMENT.
- Initial deposit 10,000 USD, **leverage 1:100**; report independently agrees.
- OR4H_INIT fixed 07:00 broker anchor, 4H range, 0.5% equity risk, 2R TP,
  SL/TP-only management; original inputs and exact 12% spread gate retained.
- OR4H_SUMMARY candidates=127, terminals=127, requests=92, accepted=92,
  ranges=60; 8,081,506 ticks, 17,225 bars; test passed and thread finished.

Prestart full-log snapshots and hashes prove the dated tester-log prefix was
unchanged. The appended new-run block was separately extracted and pinned.
Full dated tester, terminal and agent logs are retained; the agent's dated
file may also contain older runs and is not treated as a unique new-run slice.

## Reconciled results

| Metric | Result |
|---|---:|
| Initial / final balance | $10,000.00 / $10,319.66 |
| Net cash | +$319.66 |
| Gross price P/L | +$362.61 |
| Observed commission | $0.00 |
| Recorded swap | -$42.95 |
| Cash profit factor | 1.1105091941 |
| Closed trades / wins / losses | 92 / 33 / 59 |
| Native reported maximum equity DD | $813.39 (7.74%) |
| Sampled graph equity DD | $813.39 (7.7432234%) |
| Native minimum margin level | 17,914.96% |
| Native graph samples | 263 |

Native XLSX parsing reconciles all 185 Deals rows, including initial deposit,
each running balance and all 92 entry/exit pairs. Final Graph balance/equity
are both 10,319.66 and agree with native cash and the log/report.

All 92 positions match the preserved baseline on checked side, volume,
entry/exit broker times/prices, gross P/L, commission, swap and exit comment.
No discrepancy was found in those fields. This establishes reproduction of
that known trade population under the applied leverage, not independent-engine
parity, future performance or general leverage immateriality.

The final position, entry order/deal 184 and exit deal 185, is retained as
TESTER_END_OF_TEST_LIQUIDATION with -$9.66 cash. It is not relabelled SL/TP or
excluded. No hypothetical later outcome or new R metrics were manufactured.

## Sampled margin findings and limits

The native UTF-16 graph CSV exports minute-labelled, irregular balance/equity/
deposit-load observations. It spans August 1 00:00 through September 30 23:59;
maximum observed interval is 271,560 seconds. It is not per-tick equity.
Agreement with the report's rounded DD does not change that precision scope.

All 92 entry volumes meet the pinned 0.01 lot minimum/step and 100-lot maximum.
The 78 positive-load points all have at least one potentially overlapping
native position. 59 have a unique position spanning the labelled minute;
19 are boundary/ambiguous joins. Rounded equity times load/100 yields a
sampled margin proxy of approximately $4.58–$55.22 for the unambiguous positive
points; this is not OrderCalcMargin or a 1-lot measurement.

**51 graph rows show zero load despite a native position spanning their
labelled minute.** These are preserved in run_reconciliation.json. The native
graph's field synchronization/timing is not established sufficiently to
explain this. Do not infer zero actual margin, an exact crypto leverage cap,
or full effective-margin validation. Margin consistency is INCONCLUSIVE.
The capture is retained with this limitation rather than labelled a full
margin/economic verification pass. No rerun is allowed to resolve it.

Direct pre/post demo snapshots agree on inspected identity/leverage/swap/
contract/tick/volume/margin facts. They are current terminal context only,
not historical or tester-internal specification authority. Historical data,
financing and clock qualification limitations remain in force.

## Evidence and verification

External bundle:
`C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Sprint2/R_DEV_20261213T083207Z`.

- FINAL_MANIFEST.json: 34 members, hash/size verified;
  SHA-256 bf205e439549e860bfc2e2a066acb2468f05d707e2f32403e30c8198e6968570.
- final_result.json SHA-256:
  5a93f9c0ec26a965bfff2385c3fdda9c310fc7dd73bac1ce34c18bc150a896e6.
- Native Open XML XLSX report, graph CSV, producer receipts, actual run-log
  slice/binding, full raw logs, pre/post specs, source/binary/preset/config and
  frozen protocol/amendment are preserved. Requested automatic HTM report was
  not produced; native XLSX was exported manually from the completed result.
- Candidate source/binary/preset and all three frozen producer copies were
  rechecked unchanged. Focused prelaunch tests: 35 passed. Post-run validation
  used the frozen extraction producers plus independent cash/count/hash,
  report-leverage, graph-DD/final-balance and baseline-field comparisons.
- No new launch, optimization, candidate edit/recompile, history repair,
  OOS/holdout open, demo/live order action or external spend occurred beyond
  the single authorized tester simulation. Read-only snapshot helper ran.

## Next task

Review the 51 zero-load graph rows against the preserved native report/logs
and documented export semantics, entirely offline. Determine what margin
claims are supportable; otherwise formally retain INCONCLUSIVE. Then assess
the DEVELOPMENT decision against the existing authority gaps. Do not promote
to OOS or claim EDGE_VERIFIED from this reproduced known-window result.
