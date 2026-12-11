# M1 review checkpoint — blocked before instrumentation

Status: BLOCKED_TRANSPORT_PROVENANCE_REPRESENTATION. PM acceptance of corrected
M0 and authorization for bounded M1 are acknowledged. No further approval is
inferred for changing the accepted transport. This is not a completed M1 writer.

edge_status=UNVERIFIED
verification_stage=MT5_OBSERVATION_WRITER_PREPARATION

## Contract blocker

The requested raw capture must remain honest when historical clock proof,
history identity or historical symbol specification is missing; those omissions
must block admission rather than raw capture. The accepted V1 wire shape has no
such representation. In `src/ag_edgelab/contracts/mt5_export.py`, `Stamp.utc` and
`clock_segment_id` are mandatory; `Manifest.clock`, `history_sha256` and
`symbol_spec_sha256` are mandatory, non-null. `Stamp.validate_proof` requires
actual conversion evidence. `ExportBundle` additionally refuses all actual tester
exports. That final admission refusal is intentional and must remain.

Four synthetic counterexamples reproduce the representation gap in
`docs/validation/mt5_m1_validation.json`. Null clock, history identity,
specification identity and observation UTC each fail structural validation.
A valid synthetic envelope still serializes and round-trips successfully.
No dummy UTC, zero offset, synthetic digest relabelled as history, or invented
historical specification is an acceptable workaround.

`AGENTS.md` requires: "If code and documentation disagree, stop and report the
conflict rather than reinterpreting authority." The implementation guide also
requires stopping when documentation and authoritative code/audit constraints
materially conflict. Therefore instrumenting an alternative raw wire format or
weakening V1 without resolving this mismatch would exceed the accepted contract.

A concrete resolution is an explicitly versioned raw-capture envelope with raw
broker timestamps, nullable conversion/provenance accompanied by missing reasons,
and a capture-completeness result separate from admission. M2 would resolve
artifact bytes, convert clocks with evidence, and construct the existing strict
V1 envelope. This is a proposed contract addition, not an implemented or approved
wire format. Alternatively, require all actual provenance before any export;
that would narrow the requested raw-capture behavior and needs explicit agreement.

## Source and settings validation

WP1 `validate_source_pin` validated actual original source bytes and the actual
captured tester INI, comparing all 55 settings. Source SHA-256:
`85efb173b7889d672df1c4c40beae38dc28a1672a89e552a5ed7932176e81ce9`.
INI SHA-256: `8caf5c6ea82848c584f707014de2c11852efef8f2de0ccdad5b2508be4967952`.
Canonical settings SHA-256:
`561a795b0c72e80b733bd9125ea431aaeb45c85e6a7820a045a92d2eb9406417`.
Source is `../bybit-scalping-lab/reference/PivotEmaRsiScalper_v143.mq5`;
INI is its adjacent `PivotEmaRsiScalper_v143.BTCUSD.M5.20260606_20261206.400.ini`.
The version-label discrepancy remains declared, not resolved.

## Instrumentation-point map — proposed, not installed

| Original source site | Required observation |
| --- | --- |
| IsNewBar:178 / OnTick:1455-1503 | Retain original auto/new-bar/open-position short circuit; register declared opportunity once and capture suppression; do not call IsNewBar an extra time |
| CheckSweepConfirmationSignal:478-543 | Data availability and duplicate suppression; direction switches inside original AND chain; each reached H1/EMA/RSI result and per-pivot candle result; actual signed return |
| OnTick:1484-1492 | Sweep first; confluence only after actual zero return; preserve one opportunity |
| PassesVideoRuleChecklist:345-379 | Direction switches, H1, pivot close, EMA, RSI in original order; keep every early return |
| CheckConfluenceSignal:548-690 | Actual confirmation/divergence loop results and direction; no alternative-path evaluation after signal |
| ApplySlAtrFloor:457-473 | Disabled versus actual floor transition using existing values |
| EvaluateRiskAndSize:787-865 | Separate invalid SL and broker minimum reasons; spread; unavailable sizing metrics versus below-minimum lots; margin rejection versus OrderCalcMargin unavailable |
| ExecuteScalpOrder:938-1083 | Existing execution suppression, entry/SL geometry, order result and actual order/deal identifiers; accepted pending order is not a fill |
| ManagePendingLimits:1089-1130 | Cancellation request/result; eventual no-fill must reconcile actual deals |
| ManageOpenPositions:1136-1296 | Existing partial, below-minimum partial-done, BE and trailing transitions and request results; link actual earlier deals |
| Tester transaction observations / end | Reconcile actual order/deal/position identities and quantities; explicit NO_FILL / OPEN_AT_END / CLOSED; separate terminal outcome |

The opportunity denominator is still an unresolved governance matter. The future
writer must identify a declared capture population and must not present it as an
approved production denominator. The map is source inspection, not proof of an
implemented hook or measured parity.

## Writer requirements after contract resolution

Use an isolated source directory and a separately hashed writer include. Keep
original bytes and all 55 strategy inputs intact. Observation enablement defaults
off and export refuses outside MQL_TESTER. A run identifier and exclusive run
output ownership must prevent overwrite, including optimization agents. Preserve
source, instrumented source and EX5 identities separately without self-hashing
circularity. No chart attachment is authorized.

Observe existing expression results, arrays and local values; do not add
CopyRates/CopyBuffer/SymbolInfo calls to decisions. Wrapping each actually reached
Boolean operand must preserve MQL short circuit and order of evaluation. Audit
rows for unreached checks contain no invented feature values. Logging must not
consume or overwrite source error diagnostics or change selected position/order
state used by source logic. Transaction/history capture must be isolated from
strategy selection state and reviewed for those side effects.

Write errors must latch a permanent incomplete state. Never publish a success
marker after any serialization/write/flush/finalization failure. Missing marker,
truncation or inconsistent counts must fail downstream completion validation.
Strategy decisions must continue unchanged after an export failure; any alternative
abort policy requires an explicit parity interpretation. Writer-off, writer-on,
flush/buffer and failure-path runtime costs must be measured later: additional
CPU, memory and I/O may affect tester scheduling, and no overhead bound is proven.

## Regression checks

With PYTHONUTF8=1:

`.venv/Scripts/python.exe -X utf8 -m pytest tests/test_btcusdt_legacy_m5_binding.py tests/test_mt5_export_contract.py tests/test_branching_analytics.py tests/test_branching_contracts.py tests/test_branching_reference.py -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning`

Result: 119 passed in 17.66s, exit 0. These are Python contract, WP1 and branching
regressions, not MQL serialization execution. No MQL writer exists to test yet.
No full-suite result is claimed for this checkpoint. `git diff --check` exits 0.

## Source-diff review and compilation

No original source, instrumented source or writer was changed/created. Therefore
there is no implementation diff to certify. Compilation is UNVERIFIED; no compiler
was invoked, and no compilation errors or warnings are available for an M1
artifact. Available MetaEditor64 executables were found at
`C:/Program Files/VT Markets (Pty) MT5 Terminal/MetaEditor64.exe` (file/product
version 5.0.0.6380) and `C:/Program Files/VT Markets MT5 Live/MetaEditor64.exe`
(version 5.0.0.6316). These are file metadata, not compiler-log evidence. The
blocker is the stopped implementation, not compiler unavailability. No historical tester invocation was performed.

## Bounded parity-run proposal — no run authorization

Preparation artifacts would comprise isolated original/instrumented EX5 builds,
a preflight-only provenance verifier, frozen fixture INIs and a comparison harness.
The harness must default to validation only; this checkpoint does not implement a
launcher. Runs remain blocked until the transport gap, actual provenance and
fixture authorization are resolved.

Prefer one explicitly authorized synthetic/custom-symbol tick fixture with exact
tick bytes, historical specifications, clock evidence, initial state and tester
mode caption/code. It must exercise long/short sweep success, failed sweep then
confluence success, complete rejection, duplicate/entry suppression, both geometry
failures, spread/sizing/margin rejection and margin-calc unavailable, no-fill,
partial, BE, trail, closed and open-at-end. An unreachable source condition must
be documented, not forced by changing strategy decisions. Use a registered
DEVELOPMENT population only with separate explicit authorization and resolved
provenance; no protected data is needed.

Compare original, instrumented export-off and instrumented export-on on exactly
the same fixture and 55 inputs. Require equality of normalized chronological
orders, deals, entry/exit times, direction, quantities, prices, SL/TP modifications,
return codes, final balances and remaining positions/orders. Report explicit
numeric tolerances where the platform requires them, preserve native tickets
and compare stable linkage rather than assuming ticket allocation identity.
Check observation accounting and reached-node sequences separately from trading
parity. Repeat to assess determinism, record tester CPU/wall runtime and peak
resource use, and inject output failures on the same authorized fixture. All
mismatches block a parity claim. No edge/economic evaluation follows from parity.

## Remaining M2 importer gaps

- Resolve the raw-capture versus strict transport contract without weakening M0 admission.
- Resolve actual source/include/EX5/compiler/tester/INI/history/specification/initial-state bytes against declared hashes.
- Verify broker-clock evidence and ambiguous segment selection; never infer historical offset from the present clock.
- Enforce population/partition registration, C2/C3 authority and applicable C7/C8 requirements.
- Reconcile all candidates, fills, transitions and terminal records; reject incomplete captures and failed writes.
- Retain branch-aware rejection diagnostics; selected-path CandidateRecord stages alone remain insufficient.
- Preserve unavailable costs/cash-risk/R and existing admission authorities; no economic estimates or verification verdicts.

## Workspace and boundaries

BASE/PARENT_SHA=FINAL_SHA=`9affbd9d94d5b0aeb40bcce5b6417acbebb6e63d`.
TREE_SHA=`ba3b6717be820a0199ce28771837c334bdef147b`.
Branch `feat/bybit-public-data`; WORKTREE_CLEAN=NO. No staging operation,
commit/push/merge, broker mutation, account change, Algo Trading enablement,
live attachment, historical strategy evaluation, evidence-pin rewriting,
OOS or sealed-holdout access occurred. Existing work was preserved.
EXECUTION_CAPABILITY_ADDED=NO. M1 implementation and measured parity remain undone.
