# LSR v011 execution-checked research child

Candidate: `LiquiditySweepReclaim_v011_ExecutionChecked`, revision
`0.11.0-draft.1`, compiler version label `1.011`. Status: CANDIDATE_UNVERIFIED.
This is a separate engineering child, not a revival of the retired pivot parent.

## Implemented changes

Both pending-limit submissions use the new `LSR_V011_Execution.mqh` path. The
path checks a single pre-submission MqlTick snapshot, error-checked symbol
properties, direction permission, limit/SL/TP/GTC permissions, volume bounds and
grid, price tick grids, quote-side placement, stop distances, minimum RR and
the existing spread-to-SL threshold. It rejects an off-grid price rather than
moving it. Existing decimal rounding before this boundary remains inherited.
The snapshot is not the signal-stage quote; inherited signal/risk code can read
other quotes. No quote-age threshold or latency claim is introduced.

The exact pending request is checked then sent without mutation. Pending filling
is explicitly ORDER_FILLING_RETURN, following native pending-order policy rather
than market FOK/IOC selection. OrderCheck success requires boolean true, no
terminal error and check retcode 0; the official example reports 0 for this
check, unlike the subsequent OrderSend result. Send success requires boolean
true and PLACED with an order ID, or DONE with an order/deal ID. This is request
acceptance, not proof of complete fill or profitable execution.

The journal records signal bar, branch tag, magic, quote timestamp, bid/ask,
intended prices, size, price risk, RR, spread ratio, check fields, send fields
and identifiers. Rejections before constructing a request carry a reason;
these are not full candidate-funnel telemetry. Existing transaction logs and
whole-position fee/streak reconciliation remain inherited. Full native
position-lifecycle telemetry and delayed-fee runtime validation remain pending.

A terminal-global intent marker is written/flushed before submission. A known
acceptance or enumerated rejection with no order/deal identity clears it;
timeouts, partial/unknown results or inconsistent identities leave submissions
blocked. There is no automatic reconciliation, retry or repricing. The marker
is deliberately candidate-wide: a leftover marker can block another job using
the same tester-agent global namespace. Do not automatically delete it or reset
a failed job. Reconcile orders/deals first and establish a fresh, documented
isolated scope. Tester-agent global persistence, restart recovery, interrupted
writes and agent isolation still require native fixtures. This code is not a
demonstrated crash-safe or multi-instance concurrency protocol.

## Preserved contract

Sweep/regime logic, sizing formula, pivot entry/targets, cancellation and exit
management are unchanged. The 65-input SET is byte-identical to v010. Startup
guards are independently copied/renamed and still reject missing history,
symbol and cost pins. The three-completed-net-loss run halt is unchanged.
Market execution is additionally refused; the inherited exact-input startup
gate already requires limit mode. No short-only or fixed-exit economic variant
has been implemented or evaluated.

The new execution checks can reduce entries. They are behavior changes, not
proven economic improvements. Freeze this child's identity and actual compiled
hashes before comparing it on admitted DEVELOPMENT data.

## Validation and remaining work

Build and file evidence are in the child's `manifest.json` and detached
`manifest.sha256`. Six offline integration/lineage checks verify parent artifact
hashes, SET parity, unchanged signal/risk/management functions, limit routing,
checked-request immutability, ambiguity-lock wiring and false startup pins.
They do not execute or emulate MQL5 trading APIs.

No terminal, strategy tester, smoke, engineering fixture or economic replay has
run for v011. Required native fixtures include valid/off-grid limits, quote
crossing, stop/volume/mode errors, successful OrderCheck followed by rejected
send, true send with invalid result, timeout, partial acceptance, state-write
failure, reinitialization, duplicate-prevention and complete fee accounting.
Data, clock, cost, symbol and runtime-isolation blockers remain in force.

Primary references: [OrderCheck](https://www.mql5.com/en/docs/trading/ordercheck),
[OrderSend](https://www.mql5.com/en/docs/trading/ordersend),
[order filling policy](https://www.mql5.com/en/docs/constants/tradingconstants/orderproperties).
