# M5 v1.485 volatility/spread research child

Status: IMPLEMENTED_AND_COMPILED; A–D market runs NOT_RUN. Edge status UNVERIFIED.

This is a tester-only child of M5 v1.432 UTC gate ON, not a replacement for
M15 v1.483 EXP5 and not a Bybit port. The helper accepts M5/M15 explicitly;
this EA deliberately accepts only M5. All four presets retain every parent
input, including 0.50% risk, UTC gate ON and `InpMaxSpreadToSL=12.0`.

The additional 15% spread gate can reject candidates earlier but is generally
redundant with the inherited 12% gate for executed trades. Stop rounding and
quote-read timing must be checked before asserting exact equivalence. Do not
disable the inherited gate to manufacture a benefit. A separate preregistered
experiment would be needed to replace it.

| Arm | Master | Minimum range / ATR | Maximum range / ATR | Spread / stop maximum |
| --- | --- | --- | --- | --- |
| A | OFF | bypassed | bypassed | bypassed |
| B | ON | 0.50 | 2.50 | disabled |
| C | ON | disabled | disabled | 15% |
| D | ON | 0.50 | 2.50 | 15% |

Zero disables an individual range/spread threshold. All enabled arms require
a valid completed-bar ATR(14); ATR <= 0 is a low-ATR rule rejection. Invalid
or unavailable data is a separate evaluation error. This shared validity
condition means C is spread-only conditional on valid ATR data.

## Implementation

`P148_VolSpreadFilter.mqh` uses an immutable local copy of the shared helper
for cached handles. The live shared helper is unchanged. OHLC and ATR use
shift 1, with explicit timeframe, series arrays and copy/calculation checks.
The shift-0 read is a timestamp only, to establish that shift 1 has closed.
One atomic quote snapshot supplies entry geometry and spread. Stop distance
uses the normalized stop that would be sent to the tester. The inherited
risk/sizing and position-management rules remain in force.

The hook runs at each actual market/limit submission attempt before inherited
risk checks, after preliminary limit geometry checks. Counters measure those
attempts with valid quote snapshots, including retries, not unique signals,
trades or a complete funnel. Invalid snapshots fail before the entry hook.
First-failure order is low ATR, low range, high range, spread. Independent
bit masks (1/2/4/8) preserve overlap without double-counting the closure.
An evaluation error prevents submission and follows the parent's existing
nonretryable-rejection handling. Range/ATR rejections are nonretryable; spread
rejections retain the parent's retryable policy so the new spread check does
not silently consume an opportunity the inherited gate would retry. Disabled
A bypasses the filter's OHLC/ATR reads and validation.

`OnTick` calls pending management, open-position management, then automatic
entry. Init/submission/tick guards prevent live execution, optimization and
forward runs and require magic 20261266. Eleven native rule-boundary checks
are compiled into init and will fail initialization if they fail. They have
not yet been executed in MT5. The Python tests audit packaging and hostile
journal inputs; they do not prove MQL numeric or runtime parity.

The modify counter measures PositionModify calls and CTrade true returns,
not confirmed server modifications. Native deals/order history must reconcile
them before publishing an OrderModify performance measure.

## Build and isolation

`prepare.py` reconstructs the EA and four UTF-16 SET/template files from the
hash-pinned local parent. It does not launch a terminal or install an EA into
the active terminal. `protected_before.json` records the protected files;
`protected_after.json` verifies their bytes after preparation and compilation.
MetaEditor compiled the child with 0 errors, 0 warnings; see `compile.log` and
`artifact_manifest.json` for paths, binary hash and build evidence.

No live chart, chart attachment, preset, position or order was changed by this
work. This is a statement about actions taken, not a fresh broker-account
snapshot or a claim that the existing live EA did not trade autonomously.

## A–D execution gate

The declared DEVELOPMENT window is broker-date `[2026.08.01, 2026.10.01)`.
This includes September 30, unlike a midnight September-30 endpoint. It was
previously inspected and is not fresh OOS. It is a requested bounded candidate
window, not a claim to be the longest verified real-tick window.

No arm has been launched. The existing recovery contract does not admit the
isolated runtime/data yet and prohibits using the active-terminal tester.
This implementation does not silently waive those constraints. The prior
one-year runs also contained explicit generated-tick fallback despite Model=4;
their counts cannot certify this window or this new build.

Before turning `.ini.template` into runnable configuration:

1. Commit the child source/presets/run contract and pin the commit in a run
   receipt. Prove an isolated tester-agent runtime works, with active-terminal
   access and remote/cloud agents disabled. Do not reuse live credentials.
2. Establish broker symbol/clock metadata, exact date coverage and admitted
   bounded data identity. Run the same A–D window with Model=4, no optimization
   or forward mode, USD 10,000, leverage 1:500, and declared zero delay assumption.
3. Audit each bounded journal with `audit_run.py`. Require completed run,
   self-test PASS, exact input hashes, actual Model=4 selection, no tick fallback,
   zero evaluation errors, closure and mask consistency, and logical cleanup.
   The CLI audits counters/fallback only; it does not establish all these gates.
4. Reconcile native deals, initial cash risk and costs before computing net
   dollars/R expectancy, drawdown or selecting a winner. Missing commission,
   financing or execution-cost authority means net economics NOT_ESTIMABLE.
   Report spread already present in quotes separately; do not double charge it.
5. Verify A against the parent on identical admitted data before interpreting
   B/C/D. Repeatability and a frozen population are required; the atomic quote
   change means parent parity is not proven merely by unchanged input values.

No optional E, threshold search, OOS opening or promotion is authorized by this
package. `run_contract.json` and `results.json` distinguish planned settings
from measured evidence. No filter is recommended for promotion yet.

## Handle lifecycle interpretation

The final log reports filter-cache handles created, release calls requested,
and logical references remaining. These do not include the parent's seven
indicator handles. MT5 documents that IndicatorRelease is not executed in
Strategy Tester, so physical release cannot truthfully be certified there:
[MQL5 IndicatorRelease documentation](https://www.mql5.com/en/docs/series/indicatorrelease).
The runtime closure and logical lifecycle have not yet been measured.
