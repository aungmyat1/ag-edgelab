# v1.489 — observation-only attempt trace

Status: compiled; native replay/parity **NOT RUN**. Edge status UNVERIFIED.
Behavioral parent: `P1488_M5_PIVOT_EMA_RSI_DIV_50_ATR_V1`.
Child artifact identity: `P1489_M5_OBSERVATION_CHILD_OF_P1488_V1`.

This child records why each existing submission attempt returns. It does not
change the pivot/EMA/divergence setup, order prices, stops, sizing, exits,
partial volume, risk checks, retries, schedule or trading inputs.
The supplied SET is byte-identical to the frozen v1.488 preset.

## Evidence this is instrumentation, not a rule change

`prepare.py` checks the parent source hash, applies six reversible source edits,
then reverses every edit and requires exact recovery of the normalized parent.
`source_recovery_check.json` records the result; `instrumentation_patches.json`
contains the complete before/after edits for review.

The helper owns only observation state. Its quote, margin and limit-order
proxies call the same original operation once and return its original Boolean.
`ObsReject` returns false exactly where the parent returned false. The outer
execution wrapper returns the core's unchanged result. No logger outcome adds
an entry gate or changes an existing return/flag/price/volume. Native runtime
parity is still required; source recovery is not proof of universal equivalence.

## Trace protocol

Each journal message starts `P1489_OBS ` followed by one JSON object:

- `signal`: sequential ID, source bar in broker-server time, side, intended
  pivot entry, protective stop and target.
- `attempt`: sequential attempt ID, signal ID and retry number; one record per
  execution-function return, including formerly silent paths.
- `signal_end`: one terminal disposition per detected signal, including retry
  consumption, bar expiry, existing-order consumption and end-of-algorithm.
- `summary`: trace counts and the independent inherited signal/attempt counters.

Attempt fields include candidate quote and its time, normalized entry/stop,
risk-check quote separately, spread-to-stop percentage, broker minimum stop,
raw/final lots, margin observations, first failed condition, API call Boolean
and raw post-call CTrade result fields. Observation flags distinguish values
actually reached from zero placeholders for stages not reached.

Numeric observations are decimal strings to avoid malformed JSON for unusual
numeric values. The audit rejects nonfinite captures; the EA itself retains
the parent's handling rather than introducing a new guard.

`request_called` means the CTrade entry method was invoked. It is not proof that
an OrderSend reached the broker. In particular, raw post-call result getters
can be stale after a local method failure. Do not label every false Boolean a
confirmed broker rejection. Native order/deal records remain execution evidence.
Similarly `RETURN_TRUE` is the parent's Boolean result, not a claim of a fill.

First-failure reasons cover quote read/validation, wrong-side pivot, existing
position/order, stop geometry, broker stop distance, spread ratio, account/symbol
metrics, split-volume sizing, margin and order-method failure. The parent's
ignored OrderCalcMargin failure remains ignored; it is observed, not repaired.

## Historical gap index

`reference_gap_index.json` indexes the frozen journal's 37 signal fingerprints,
12 previously silent signal IDs and the 38-attempt arithmetic gap. It does not
infer rejection reasons. Those 38 attempts need not all belong to the 12 signals.

After native trade parity passes, compare all child signal fingerprints against
the reference (bar, side, entry, stop and TP, at the reference's eight decimal
places) before joining by signal ID. Then report every first-failure outcome
for the 12 signals and reconcile all 101 attempt outcomes, not only that subset.

## Audit commands and limits

`python audit_trace.py JOURNAL` checks encoding, sequence, first-failure records,
signal endings, summary closure and disclosed tick fallback. It makes no trade
parity claim without native exports.

Add `--candidate-deals deals.json --candidate-orders orders.json
--candidate-report native_report.json` for comparison against the pinned sealed
reference. The table JSON must use native `records` arrays and English field
names. Correct shared-string decoding is required before extraction.

Deal comparison ignores generated ticket IDs and checks the full trading-deal
sequence, times, sides, volumes, prices, costs, profit and comments. Entry-order
comparison checks initial plans. The only legacy header alias supported is
`163` for the sealed original's numeric entry-price column; it is never used as
a metric value. Report metrics are compared at their displayed precision.
Require complete position-volume closure, 5 positions and 12 trading deals.
This proves only observed parity on the declared evidence, not all-market
behavior or an independently certified tick population.

The runner must additionally verify actual inputs/model/dates, the whole native
report's quality label, all 37 signal fingerprints and the inherited management
summary (117 trail, 2 BE, 119 SL/TP requests in the frozen reference). The CLI
does not replace those separate checks or assert profitability.

## Native replay gate

Use BTCUSD M5, Model=4, `[2026.08.01,2026.10.01)` broker dates, USD 10,000,
1:500, risk target 0.50%, magic 20261266 and the exact existing inputs.
No optimization, forward, remote/cloud agents, new window, tuning or promotion.

Run a fresh v1.488 reference first using its observed post-run executable,
preserved with its full hash; compare to the sealed first run. If it drifts,
stop. Then replay the v1.489 child and compare to both references. Export native
tables immediately after each run. Never overwrite the sealed baseline or
correction records. Do not recompile or replace the parent to force parity.

Only current-terminal tester use is intended. No live chart/position/order,
account/global Algo Trading changes, terminal restart or new terminal process.
Any current-terminal exception is recorded additively, not by rewriting the old
recovery contract. Existing positions and waiting-order management are unchanged.

The current desktop inventory failed with `codex app-server` path not found
(os error 3), and the browser host was unavailable. No replay was launched by
this preparation session; native loadability, complete trace emission and runtime
parity remain unverified. Use RUN_AGENT_PROMPT.md with working tester controls.
