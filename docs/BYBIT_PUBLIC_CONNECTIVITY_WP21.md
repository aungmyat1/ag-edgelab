# WP2.1 public connectivity / acquisition-validation checkpoint

Actual connectivity status: **BLOCKED_GOVERNANCE**, not a connectivity PASS or
HTTP failure. No Bybit requests have been issued. Independent orchestration and
deterministic end-to-end tests are implemented; existing WP1/WP2 files and
contracts are preserved unchanged.

`edge_status=UNVERIFIED`;
`verification_stage=DATA_ADAPTER_CONNECTIVITY_VALIDATION`.

## Predeclared fixture and exposure

`config/validation/bybit_wp21_fixture.json` records purpose and treatment before
any download. Its canonical object SHA256 is:

`402219e52b0257a719f536c7b5ff275d3f80623823a136fd80d7fd9639c442b1`.

- Public BTCUSDT linear candles, mark-price candles and funding history.
- Requested UTC interval: `[2026-12-01 00:00, 2026-12-01 02:00)`.
- First hour is warmup; second hour is a pipeline comparison span, not strategy
  evaluation. Closed-observation cutoff: `2026-12-02 00:00 UTC`.
- Treatment: `PIPELINE_VALIDATION_EXPOSED_NOT_UNSEEN`. This is a predeclared
  exclusion from unseen strategy evidence; `observations_retrieved=false`
  separately records that no actual observations have been read yet.
- M1 page size 40, at most 5 pages per stream, 2 attempts per page,
  5-second socket timeout and 5-second maximum retry wait.
- No historical funding schedule authority exists. Expected funding coverage
  remains NOT_ESTIMABLE; empty histories must never be filled or called proof
  of an eight-hour schedule.

## Why the real run is blocked

The unchanged adapter requires a registered DEVELOPMENT partition before cache
or HTTP access. No Bybit pipeline fixture exists in the authoritative
`config/governance/oos_access_log.json`. There is no pipeline-validation role
in the existing partition enum. A DEVELOPMENT role and a pre-retrieval
`dataset_hash` cannot simply be fabricated to satisfy a function signature.

The concrete ruling packet is
`docs/governance/rulings/PROPOSED_WP21_PIPELINE_VALIDATION_EXPOSURE.md`.
It requests an explicit permitted-role and pre-retrieval identity ruling, or
deferral. It does not register a partition, grant itself authority or rewrite
existing role semantics. Its Owner answer remains null. PM guidance and a
network opt-in flag cannot substitute for this missing registration.

## Commands

From the repository root, PowerShell:

```powershell
$env:PYTHONUTF8='1'
$wp21Cache = Join-Path ([System.IO.Path]::GetTempPath()) 'ag-edgelab-wp21-public'
.venv/Scripts/python.exe -X utf8 scripts/validate_bybit_public.py --help
.venv/Scripts/python.exe -X utf8 scripts/validate_bybit_public.py --public-network --cache-root $wp21Cache --report docs/validation/bybit_wp21_connectivity_result.json
```

Observed: help exited 0. Opt-in execution exited **3**, reason **fixture absent
from authoritative dataset_registry**, with **0 HTTP attempts**. The small
result manifest explicitly records null raw/dataset/provenance identities,
`cache_replay=NOT_RUN` and `coverage=NOT_OBSERVED` for all three streams.
No raw capture or normalized data is claimed to exist.

The script reads the fixed authoritative log and exact planned fixture; it has
no arbitrary authority-file or role-override flag. Registration checks and the
original acquisition partition guards both precede cache and HTTP access.
Opt-in alone never grants authorization. The original WP2 acquisition CLI and
its block remain unchanged.

The public integration test is outside default `testpaths=["tests"]`:

```powershell
# Safe default: integration test skipped, no HTTP.
$env:AG_EDGELAB_BYBIT_PUBLIC_SMOKE='0'
.venv/Scripts/python.exe -X utf8 -m pytest scripts/network_tests/test_bybit_connectivity.py -o addopts= -q

# Only after the actual fixture registration/identity ruling is resolved:
$env:AG_EDGELAB_BYBIT_PUBLIC_SMOKE='1'
$env:AG_EDGELAB_BYBIT_SMOKE_CACHE=$wp21Cache
.venv/Scripts/python.exe -X utf8 -m pytest scripts/network_tests/test_bybit_connectivity.py -o addopts= -q
```

The default-mode command was exercised: **1 skipped**, exit 0. The enabled
pytest integration command has not been run; the equivalent operational runner
above already establishes the missing governance precondition without HTTP.

## Prepared end-to-end evidence path

After real authorization, the runner uses the unchanged `PublicClient`,
`PageCache`, `acquire`, existing registry guards and `AcquisitionResult.derive`.
It records actual response-body SHA256 and raw Merkle identities, normalized
dataset/provenance hashes, original request/retrieval metadata, schema and
timestamp/decimal results, coverage/gaps/duplicates/unclosed rows, warmup split
and existing interchange manifests. Every body is reread through CAS verification.

A second run uses a transport that raises on any HTTP attempt. Both normalized
records and dataset/raw identities must match. An unavailable cached page is
not silently redownloaded for this proof. Missing source bars block accepted
derivations; no partial source/edge bucket is allowed to leak into M5/H1 proof.

The deterministic suite uses explicitly synthetic responses and test-only
authority, never writes those permissions to governance and never invokes
the public transport. Its complete fixture has 120 M1 records per candle
stream, three pages per stream, 24 complete M5 and 2 complete H1 bars. Overlap
tests use four pages and account for duplicates while preserving normalized
identity. Missing leading/internal/trailing bars block derived acceptance.
Funding schedule coverage remains unknown, including when the fixture returns
an empty funding history. These are mocked results, not actual Bybit evidence.

## Remaining qualification gaps

Real response schemas, reachability, raw/normalized identities, cache replay,
coverage and resampling have not been observed against Bybit because retrieval
is blocked. The manifest does not replace those absent measurements.
Historical instrument/funding schedule authority, tick/trade/quote execution
parity and real-data qualification remain separately scoped. No strategy
signals, optimization, OOS/holdout/DEV_VALIDATION access, replay, economic claims
or trading execution are enabled. `crypto_data_adapter` authority stays NONE.

## Completed deterministic regression

Existing project environment: Python 3.13.17. Commands ran from the repository
root with process-local `$env:PYTHONUTF8='1'`:

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_bybit_validation.py tests/test_bybit_public_data.py tests/test_btcusdt_legacy_m5_binding.py -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
.venv/Scripts/python.exe -X utf8 -m pytest -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
```

- Final focused: **155 passed, 0 failed, 0 skipped**, exit 0, 17.60 seconds.
- Final required full regression: **1702 passed, 0 failed, 23 skipped,
  0 warnings**, exit 0, 300.63 seconds. Total 1725, versus accepted WP2 total
  1705 (+20 deterministic orchestration tests, none removed).
- The explicit disabled-network suite separately reported **1 skipped**,
  exit 0, 0.82 seconds; it is excluded from default CI collection.
- Actual opt-in runner: **BLOCKED_GOVERNANCE**, exit 3, zero HTTP attempts.
  No actual raw or normalized identities, cache replay or coverage observations.
- All **17** pre-existing WP1/WP2 worktree files remain byte-identical to the
  starting snapshot. The authoritative log, role enums, guards, old CLI block,
  source qualification and all existing governance records are unchanged.

```text
STATUS=BLOCKED (actual connectivity/acquisition); deterministic implementation PASS
BRANCH=feat/bybit-public-data
BASE/PARENT_SHA=9affbd9d94d5b0aeb40bcce5b6417acbebb6e63d
FINAL_SHA=9affbd9d94d5b0aeb40bcce5b6417acbebb6e63d
TREE_SHA=ba3b6717be820a0199ce28771837c334bdef147b
WORKTREE_CLEAN=NO
HTTP_ATTEMPTS=0
SEALED_HOLDOUT_ACCESSED=NO
DEV_VALIDATION_ACCESSED=NO
OBSERVATIONS_RETRIEVED=NO
RESEARCH_EVIDENCE_ADMITTED=NO
STRATEGY_PERFORMANCE_EVALUATED=NO
EXECUTION_CAPABILITY_ADDED=NO
CRYPTO_DATA_ADAPTER_AUTHORITY=NONE
edge_status=UNVERIFIED
verification_stage=DATA_ADAPTER_CONNECTIVITY_VALIDATION
```

SHAs refer to the committed tree, not the uncommitted deliverables. No commit,
push or merge. Stop at this WP2.1 checkpoint for PM review of the missing role
and pre-retrieval identity decision; do not begin historical retrieval or WP3.
