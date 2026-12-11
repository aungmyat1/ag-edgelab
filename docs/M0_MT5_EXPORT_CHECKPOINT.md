# M0 MT5 export contract checkpoint

Status: technical contract preparation; PM review pending. This is not a historical run,
writer, production import adapter, strategy graph selection or data-admission authority.
The existing donor plan and draft remain byte-identical.

## Workspace and scope

Checkout: `D:/edge lab bybit/ag-edgelab`; branch `feat/bybit-public-data`.
BASE/PARENT_SHA and FINAL_SHA: `9affbd9d94d5b0aeb40bcce5b6417acbebb6e63d`.
HEAD tree: `ba3b6717be820a0199ce28771837c334bdef147b`.
The 33 pre-existing staged files are preserved; no staging operations were performed.

## Delivered contract

`src/ag_edgelab/contracts/mt5_export.py` provides strict transport models, a
source-observation catalog derived from WP1, cross-record validation, and an
in-memory synthetic projection proof. It deliberately rejects actual tester
exports. `docs/contracts/MT5_FUNNEL_EXPORT_V1.schema.json` describes the wire
shape; semantic validators are also mandatory (JSON Schema alone cannot prove
cross-record references, chronological routing, pins or admission).
`docs/contracts/MT5_FUNNEL_EXPORT_V1.mapping.json` pins observation definitions.
These observation hashes are not approved trading RuleVersion identities.

| Source observation | Existing EdgeLab representation |
| --- | --- |
| Caller-registered opportunity and disposition | One CandidateRecord plus preserved terminal sidecar |
| Actual reached Boolean decision, selected path/direction | RuleResult inside existing FunnelStageResult |
| All branch results, alternative direction decisions and audit states | FunnelEvent with run/candidate/sequence metadata in canonical input_json |
| Distinct stop geometry | GEOMETRY, semantic RISK |
| Distinct spread, sizing, margin | EXECUTION, semantic RISK |
| Actual no-fill/open/closed state | Separate ExecutionResult; rejected/suppressed candidates have none |
| Actual order/deal quantities and signed costs | Separate Fill records, retained without cost estimation |
| Final/open outcome and management | Separate Outcome and chronological MANAGEMENT observations |

No frozen enums, CandidateRecord, FunnelEvent, EventRow/EventTable, canonical
serializer, WP1 settings, identities or authority thresholds change. EventTable's
all-pass/actual-trade assumptions cannot represent the legacy OR route and are
not used. CandidateRecord.passed only summarizes available selected-path Boolean
observations; it is not a trade, admission or economic-success flag. No
TradeOutcome is fabricated when R/regime inputs are unavailable.

## Chronology and accounting

Global contiguous sequence numbers span candidate registration, observations,
fills, outcomes and terminal disposition. UTC is nondecreasing; arrays retain
source order. One registered candidate remains one opportunity through sweep
and confluence. Sweep returns first; confluence is reached only after zero sweep
return. Unreached confluence audit rows are optional; they never enter Boolean
failure counts. Entry and duplicate suppressions retain explicit dispositions.
Alternative branch failure never becomes failure of the successful fallback.
Direction is retained on observations and fills. Both source-side and shared
risk results remain distinct from semantic display order.

The contract validates source-function return chronology and risk dependencies;
it does not implement MQL signal calculations, per-pivot loop reconstruction or
prove original/instrumented trade parity. The four enabled captured risk checks
cannot be labelled DISABLED. Optional ATR-floor DISABLED is representable without
invented features. The source's OrderCalcMargin failure is explicitly
NOT_EVALUABLE/MARGIN_CALC_UNAVAILABLE and is not converted into a failed margin
check or an invented source rejection.

Registered candidate IDs and their canonical inventory hash reconcile exactly
to terminal records, including rejects and suppressions. This proves accounting
of the declared synthetic population, not completeness against unseen market
bars. The population policy ID/hash must be explicit. No denominator ruling is
made; C3 remains pending for production instrumentation.

Management references actual earlier deal IDs; partial quantities reconcile to
remaining position size. Missing commission, financing, cash risk or R is null
with a reason, never zero by default. No-fill has no invented fills/outcome;
OPEN_AT_END has remaining quantity and no final R. Outcome records are separate
from decision-stage evidence and carry original exit reasons without guessing a
canonical stop/target category.

## Identity and time

Manifest identities distinguish original source, instrumented source, compiled
EA, captured tester INI bytes, canonical 55-settings object, actual history,
symbol specification, initial state and observation catalog. Compiler/tester
build and literal tester mode code/caption are mandatory; code 4 is not an
independent proof of historical tick quality. Source/settings pins reuse WP1.
Only in-memory synthetic manifests use hashes of explicitly synthetic objects;
no such digest is a claimed real compiled EA or historical dataset identity.

Every timestamp retains raw broker civil epoch milliseconds, an explicit clock
segment ID and UTC with millisecond precision. The manifest requires conversion
policy/proof and per-segment evidence hashes, validity ranges and offset seconds.
Ambiguous clock transitions need explicit segment selection and real evidence;
no current broker offset or host timezone is guessed. Feature availability is
explicit and cannot be later than the observation. Signal M5 bars must be closed.
An actual historical conversion proof remains absent, not inferred.

Synthetic partition/DEVELOPMENT labels are fixture metadata only. No partition
registry is edited, no guard is bypassed, and no actual evidence is admitted.
M2 must resolve artifact bytes against declared hashes and existing admission
and partition authorities before allowing historical exports. M0 rejects them.

## Review and deferred decisions

See `docs/governance/rulings/PROPOSED_M0_MT5_EXPORT_MAPPING.md` for the bounded
transport proposal, C2/C3 compatibility and production gates. Historical
Point/Digits (C8), pivot adaptation (C7), actual history/spec/EX5/build pins,
conversion proof, population authority, writer parity and economic qualification
remain unresolved where applicable. No new owner ruling is inferred from PM
guidance. Implementation of a model does not promote crypto_data_adapter.

M1 tester-only writer and M2 production file/admission adapter are not delivered.
No historical strategy evaluation, protected-data access, broker mutation,
network request, commit, push or merge was performed.

## Validation commands

All commands run from the checkout above in PowerShell. Exact results are in
`docs/validation/mt5_m0_validation.json`.

```powershell
$env:PYTHONUTF8='1'
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_btcusdt_legacy_m5_binding.py -o addopts= -q
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_btcusdt_legacy_m5_binding.py tests/test_mt5_export_contract.py -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
.venv/Scripts/python.exe -X utf8 -m pytest -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
```

edge_status=UNVERIFIED
verification_stage=ADAPTER_CONTRACT_PREPARATION
SEALED_HOLDOUT_ACCESSED=NO
EXECUTION_CAPABILITY_ADDED=NO
WORKTREE_CLEAN=NO

## PM correction and reviewed evidence

The PM result was reproduced on the actual dirty checkout: **108 passed, 1 failed**
in 3.55s. `test_ruling_proposals_are_unanswered` failed because this proposal lacked
`## Owner answer`. The proposal now ends with the required unanswered `null`.
The existing WP1 test is unchanged. The prior reported 109-pass focused result
was not reproducible; prior results are retained as superseded in the validation JSON.
Corrected focused command above: **112 passed, 0 failed** in 3.30s
(61 WP1 + 51 M0, including three new PM regression cases).
Repeated focused run with `$env:PYTHONUTF8='1'`: **112 passed** in 4.02s.
Existing branching regression: **7 passed** in 1.16s:

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_branching_analytics.py tests/test_branching_contracts.py tests/test_branching_reference.py -o addopts= -q
```

First full run omitted the documented PYTHONUTF8 prerequisite: **1784 passed,
1 failed, 23 skipped** in 319.14s. The evidence-verifier subprocess emitted Windows
encoded text while its parent expected UTF-8; warnings-as-errors caught the reader
thread decode error. No test or authority was changed to suppress it. Isolated
rerun with the prerequisite restored: **1 passed** in 1.86s:

```powershell
$env:PYTHONUTF8='1'
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_data_authority_r1.py::TestEvidenceVerifier::test_verifier_passes_on_a_clean_checkout -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
```

The full regression was then rerun using the exact documented UTF-8 environment.
**Final result: 1785 passed, 23 skipped, 0 failed in 181.87s (exit 0).**
This is 1734 pre-existing passes plus 51 M0 passes.

## Synthetic reached-population example

`project_contract.diagnostic_runs` provides one existing `FunnelRunResult` per
registered opportunity, including complete rejection and suppression. It selects
only actual PASS/FAIL RULE_DECISION and BRANCH_RESULT observations before calling
existing `compute_branching_analytics`. Raw observations must not be passed to
that analytics function: it counts every supplied event, including audit rows.
Branch returns are separately identifiable nodes, not extra opportunities or
substitutes for individual rule decisions. Nodes retain branch and direction;
NONE means no direction was observed for a zero-signal return.

The tested example has four opportunities: complete rejection, failed sweep then
successful LONG confluence, successful SHORT sweep, and entry suppression.
Counts below are reached inputs/pass/fail; branch-return rows are labelled explicitly.

| Observation / branch / direction | Input | Pass | Fail |
| --- | ---: | ---: | ---: |
| H1_TREND / SWEEP / LONG | 2 | 1 | 1 |
| H1_TREND / SWEEP / SHORT | 1 | 1 | 0 |
| EMA_ALIGNMENT / CONFLUENCE / SHORT | 1 | 0 | 1 |
| EMA_ALIGNMENT / CONFLUENCE / LONG | 1 | 1 | 0 |
| SWEEP_REJECTION return / SWEEP / NONE | 1 | 0 | 1 |
| CONFLUENCE_CONFIRMATION return / CONFLUENCE / NONE | 1 | 0 | 1 |
| SWEEP_REJECTION return / SWEEP / LONG | 1 | 0 | 1 |
| SWEEP_REJECTION return / SWEEP / SHORT | 1 | 1 | 0 |
| CONFLUENCE_CONFIRMATION return / CONFLUENCE / LONG | 1 | 1 | 0 |

The complete rejection contributes four reached events despite having no selected
branch. The successful fallback retains its sweep failure in branching diagnostics;
its selected-path Boolean stages pass. SHORT confluence after sweep success is
UNREACHED and contributes zero inputs. Suppression contributes one opportunity
and zero evaluated inputs. Each reached shared risk observation for LONG and SHORT
has input/pass/fail = 1/1/0. No stage aggregate combines alternative branches.
The full node counts are stored in the validation JSON. No example trades or
counterfactual returns exist; economic statistics remain null.

Remaining adapter gap: selected-path `CandidateRecord.stage_results` is empty for
complete rejection and cannot provide complete branch-aware population diagnostics.
Its `passed` property is not a terminal disposition. The filtered branching runs
supply compatible node counts; production graph identity, denominator authority,
file admission and economic attribution remain deferred. M1 has not begun.

## Risk granularity

The source `EvaluateRiskAndSize:791-807` contains two early geometry returns:
`slDist <= _Point` (Invalid SL distance) and `slDist < minAllowedDist`
(broker stop/freeze minimum). Both belong to STOP_GEOMETRY, but distinct synthetic
reason codes `INVALID_SL_DISTANCE` and `SL_BELOW_BROKER_MINIMUM` survive in
RuleResult.failure_reason/rejection_code and FunnelEvent provenance.reason_code.
Observed features preserve the corresponding distance/point/minimum values.
These codes are proposed transport labels, not claims of existing MQL writer output.
Two parameterized tests demonstrate preservation; no source calculation is rerun.
Spread, quantity sizing and margin remain separate observations. Thus four risk
observations preserve five rejection conditions; downstream checks after geometry
failure are UNREACHED and excluded from evaluated counts.

## Reviewed worktree preservation

This review used the existing dirty worktree, not a clean commit. HEAD/branch/tree
remain those above. All 33 pre-existing staged worktree files remain byte-identical to review start.
The index initially hashed `55001e55f28ebf8f276ab036c6d13cd5030554f4e8f24279d503fc55d0b26f2b`;
a later Git status refresh changed its bytes to
`1767a4a7cfd74a946d42882ad4bd7819ad6e03a2a20fc8ca5f7c3aa80e80a983`.
Therefore final index byte identity is not claimed. The staged file inventory is
unchanged; its current blob IDs are recorded for review. No tracked unstaged changes exist.
Seven M0 files remain untracked. The validation JSON records the initial status,
per-file preservation hashes and reviewed M0 hashes (excluding the self-record).
`git diff --check` exits 0. Captured `git diff --cached --check` exits 2 with
583 pre-existing trailing-whitespace diagnostics. No staging operation was performed.
