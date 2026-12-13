# LSR offline pinning-input audit

Implemented 2026-12-10 (Asia/Rangoon). This implements file diagnostics for the
owner's proposed custom-symbol preparation sequence. It does not connect to
MT5, create or alter a symbol, import files, change pin flags or execute tests.

## Corrections to the reference tables

The broker values in the supplied tables are examples, not dated authority.
Keep them unresolved until actual broker/specification and historical cost
evidence is supplied. Digits 2 does not prove tick size 0.01. Do not choose
CFD versus Forex calculation mode, chart basis, 24/7 sessions, rollover day or
commission schedule by analogy. The candidate's USD 10,000 / 1:100 account
requirement remains fixed; the table's alternative 1:20 is not adopted.

The [MT5 custom-symbol documentation](https://www.metatrader5.com/en/terminal/help/trading_advanced/custom_instruments)
distinguishes duplicate minute bars from repeated ticks: bar timestamps must be
unique, while ticks can share timestamps or even identical parameters. The
auditor counts both forms of tick repetition and preserves their order/content;
it does not deduplicate them or silently classify all repetitions as errors.
The same documentation says not to supply tick flags in the native file-import
view. Preserve original export bytes/flags as provenance; a separately hashed
import view can omit flags without rewriting raw evidence.

`SYMBOL_SPREAD_FLOAT`, actual bid/ask records and observed tester behavior must
be reconciled; a zero spread field alone is not evidence of floating spreads.
Explicit zero commission or swap is acceptable only if it is actually supported
by the applicable dated evidence. Daily/monthly fees may be separate cash-charge
deals; do not assume every fee is immediately attached to a position fill.

Freeze specifications before importing. Destructive changes can remove history;
verify persistence and re-export before a smoke test. Request delay is separate
from server-side pending-order triggering. The suggested 20-50 ms values are not
measured latency, and native random delay is not a configurable 20-50 ms band.

## Run the offline audit

```powershell
.venv/Scripts/python.exe -B scripts/audit_lsr_pinning_inputs.py `
  --template config/research/liquidity_sweep_reclaim_v010/environment_pin_template.json `
  --evidence-root 'D:\path\to\selected\evidence' `
  --windows 'D:\path\to\expected_quote_windows_utc.json' `
  --output artifacts/lsr_pinning_input_audit/new_audit.json
```

Use actual local paths. `--windows` is optional for inventory, but explicit
quote-session intervals are necessary for coverage measurement. No 24/7 grid is
inferred. The new output filename must not already exist. Exit 2 means diagnostic
observations were produced and replay remains blocked; exit 1 is invalid input.

The template's `history.m1_path` and `history.tick_path` resolve only inside the
explicit evidence root. Relative path escape or symlink escape is rejected.
If a declared content hash exists, the source must match it. Inputs are hashed
before and after scanning so a changing file cannot produce a stable audit.

Accepted audit interchange headers are exact:

```text
timestamp_utc,open,high,low,close,tick_volume,real_volume,spread_points
timestamp_utc,bid,ask,last,volume
```

The first is M1, the second ticks. These are audit schemas, not native MT5 import
schemas. Normalize raw broker/MT5 files only through a separately declared clock
and field-mapping procedure, keeping original bytes and lineage. The auditor
performs no time shift, DST inference, forward-fill, rounding or conversion to a
native import file. Raw MT5 Date/Time or flag-bearing headers are rejected rather
than guessed. Blank optional fields stay missing, not zero.

Coverage file shape (example boundaries are synthetic, not approved test scope):

```json
[
  {"start": "2025-01-01T00:00:00Z", "end_exclusive": "2025-01-01T00:02:00Z"}
]
```

Use sorted, nonoverlapping, minute-aligned UTC quoting intervals covering the
authorized warm-up and evaluation population. Trading intervals, broker D1
boundaries and historical offset/DST mappings must also be pinned separately;
an input window list alone does not establish their authority.

## What is measured

- Missing spec/cost/history/INI fields, plus chart/execution mode, margin mode,
  duplicate-tick policy and outlier-review policy omitted by the earlier template.
- M1 chronology, unique timestamps, minute alignment, OHLC containment, numeric
  validity and explicitly missing optional observations.
- Tick chronology at millisecond precision, positive bid/ask, crossed quotes,
  same-timestamp and repeated-payload counts. Missing quotes are not forward-filled.
- Optional price-grid checking against a supplied tick size, independently of
  point/digits. No price correction is performed.
- Missing M1 minutes, expected minutes without ticks and observations outside
  the explicitly supplied windows. Two million expected M1 minutes and one
  hundred million tick rows are diagnostic resource bounds, not strategy rules.

The presence of at least one tick per minute does not prove complete real-tick
history, and it does not establish the tester's real-tick percentage. Spike
review, quote-basis parity, indicator convergence, higher-timeframe resampling,
symbol persistence and actual cost accounting remain separate acceptance tasks.

## Current state and order of operations

The current template audit finds 69 unresolved fields and no supplied M1/tick
files to scan. Report: `artifacts/lsr_pinning_input_audit/20261210/input_audit.json`.
The source, EX5, set and manifest are unchanged, and MT5 startup remains blocked.

Obtain actual evidence, audit/pin its bytes, verify custom-symbol and fee settings
in the isolated instance, then regenerate/rebuild pins only through the existing
admission boundary. Run separately identified engineering fixtures and a narrow
smoke after readiness passes. A short smoke cannot prove a three-loss halt if it
does not exercise that event sequence.

Smoke readiness is an engineering state; edge status remains UNVERIFIED.
Continue to preregistered DEVELOPMENT evaluation before any separately authorized
unseen verification. The old Y1-Y4/B1-B6 windows are inspected development data;
future dates need a separately frozen map, without shifting the old boundaries.
BacktestLoop remains read-only external observation and cannot establish MT5
fill parity or supply missing historical broker costs by default.
