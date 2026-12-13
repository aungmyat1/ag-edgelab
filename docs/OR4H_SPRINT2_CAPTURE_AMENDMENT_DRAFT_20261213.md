# Proposed capture amendment — not yet approved

This is a concrete proposed amendment to
[OR4H_DEMO_BASELINE_DEV_R1](OR4H_SPRINT2_PREREGISTRATION_20261213.md), whose
frozen SHA-256 remains
985a1af11eeeffba64ac3381d176ada7ef8125aa0c055e3c4010644fbd8174af.
No launch is granted by this draft and no existing requirement is silently waived.

The native graph exporter has now been exercised on an existing completed
test. An unchanged Expert can produce a native sampled equity/deposit-load
export without adding instrumentation to its code. It does not expose direct
OrderCalcMargin(1 lot) or exact per-tick equity.

## Proposed measurement contract

1. Capture every row of the new run's native Graph CSV, preserving UTF-16
   bytes, minute-labelled timestamps, native balance/equity and deposit load.
   Report cadence/gaps and duplicate-minute points; never interpolate a
   purported full per-tick equity path. Compute any graph drawdown only as
   sampled-equity drawdown and retain native reported equity DD separately.
2. Verify requested account leverage 100 against both initialization log and
   report. Mismatch invalidates the run, consumes the one launch and ends work
   without retries. External inspection is post-run validation, not a claimed
   pre-bar-1 abort in the unchanged EA.
3. Record tester-reported minimum margin level and sampled deposit load as
   aggregate/sampled observations. Direct tester OrderCalcMargin(1 lot)
   remains NOT_AVAILABLE. Do not infer a crypto leverage cap or exact margin
   rule from those aggregates. Current terminal specs remain separately scoped.
4. Bind graph, report, complete logs, requested config, unchanged source/binary/
   preset and native deal receipt to the same new run. Reconcile graph final
   balance with report and native cash. Reject wrong-run or missing exports.
5. Preserve all existing strategy settings, known DEVELOPMENT window,
   one-launch/no-retry cap, boundary inclusion and restrictions. This amendment
   permits only a measurement-complete **sampled tester diagnostic**, not
   historical economic authority, OOS qualification or EDGE_VERIFIED.

## Approval boundary and next task

Owner acceptance is required because the frozen preregistration leaves launch
blocked until its equity and tester-margin capture gates are resolved. Native
sampled measurements and an explicit unavailable direct-margin probe are a
narrower contract, not proof of the originally requested observations.

Next task after acceptance: freeze a separately versioned preregistration
amendment and producer hashes, prepare the exact leverage-100 INI and unique
output folder, refresh the current demo snapshot and issue the prelaunch gate
receipt. Preserve the original frozen document and its sidecar unchanged.
