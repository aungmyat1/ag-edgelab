# Bybit public-data adapter — WP2 review

Status: implementation and fixture validation only. `edge_status=UNVERIFIED`;
`verification_stage=DATA_ADAPTER_VALIDATION`. No historical observations were
downloaded or admitted. No strategy was evaluated. The canonical subsystem
`crypto_data_adapter` authority remains **NONE**.

## Entry points and reuse

- `data/authority/sources/bybit_public.py`: fixed-host unauthenticated GET client
  for BTCUSDT linear trade candles, mark-price candles and funding history.
- `data/authority/sources/bybit_acquisition.py`: bounded half-open UTC requests,
  existing partition guards, normalization, quality inventory and acquisition.
- `scripts/acquire_bybit_public.py`: help and dry-run planner. Its `--acquire`
  switch fails closed at the current review boundary. The adapter API is
  implemented with an injected or real public transport; future admitted missions
  can call it without manual downloads. No automatic registration is provided.

Existing components reused: `CasStore` (verified byte storage); `RawObject`,
`RawMember`, `merkle_root`, `member_index_document` (raw identity);
`canonical_json`/`sha256_json`; `CanonicalBar`, canonical CSV/hash and strict
series validation; `resample`/`closed_bars_asof`; `GapRecord`, `classify_gap`,
`trading_windows`; `SessionContract`; `DatasetPartitionRegistry` and existing
`DatasetManifest`/`DatasetArtifact` interchange contracts. No second data or
backtesting framework is introduced.

The FX annual assessor is not reused as a bounded crypto coverage verdict: its
denominator is the full calendar year. The adapter instead composes the same
session-window and gap-classification primitives over the exact requested span.

## Source contract

Documentation checked on 2026-12-07:

- https://bybit-exchange.github.io/docs/v5/market/kline
- https://bybit-exchange.github.io/docs/v5/market/mark-kline
- https://bybit-exchange.github.io/docs/v5/market/history-fund-rate
- https://bybit-exchange.github.io/docs/v5/rate-limit
- https://bybit-exchange.github.io/docs/v5/error

Requests always specify `category=linear`, `symbol=BTCUSDT`, start, end and
limit, plus interval for candles. Inclusive API end is requested exclusive end
minus one millisecond. Backward pagination advances to the oldest returned
timestamp minus one millisecond. Empty pages stop acquisition; short pages do
not imply completeness. Page count, retries, socket timeout, response-body size
and waits are bounded. Out-of-order pages are normalized; equal duplicate
observations are counted; conflicting duplicates fail. HTTP 403 stops requests,
including possible IP bans or regional restrictions. HTTP 429, selected 5xx,
API timeout/rate/server errors and transport timeouts retry within policy.
Retry-After and exhausted-limit reset headers are respected; excessive waits
fail for later resume instead of retrying early. Redirects are not followed.

API timestamps must be 13-digit milliseconds, with whole-second alignment;
seconds/microseconds are rejected, never guessed. OHLC and optional observed
volume/turnover are validated. Missing bid/ask, spread and tick volume remain
absent. Mark-price candles never acquire invented volume.

## Identity, cache and restart

Use an explicit cache root **outside any Git worktree**. The adapter does not
change global CAS semantics. The cache is single-writer, not a distributed lock
service. Responses, including HTTP/API error bodies, are stored without JSON
reserialization; CAS-addressed receipts record request URL, parameters,
retrieval timestamp, body SHA256, raw Merkle root and member-index identity.
Raw-object coverage fields describe the requested envelope, not proven coverage.

Validated closed-response receipts are published with an atomic request-index
replacement. Resume verifies the receipt, exact request, body and member index.
Missing/corrupted referenced bytes fail closed; corruption is never treated as
a cache miss. Unpublished `.part` files are not accepted. An interrupted run can
reuse completed pages and refetch the incomplete page.

Open observations are filtered using the minimum of the request cutoff,
capture time and source server time. Responses containing still-changing
observations are preserved but not published as resumable snapshots. A later
cutoff cannot promote an old, unclosed candle into evidence of its final close.

The deterministic dataset document binds stream kind, window, warmup boundary,
representation and normalized records. It excludes retrieval time, local paths,
page size and raw response layout. Raw-page Merkle identity and the separate
CAS provenance document retain those source distinctions. Existing canonical
bar documents are stored alongside the contextual dataset document. Returned
`DatasetManifest` is interchange metadata marked `NOT_ADMITTED`, not authority.

## Representation and policy boundaries

The only common-schema extension is BTCUSDT **eight-decimal storage precision**.
Nonrepresentable source prices are rejected, not rounded. This is a data format,
not historical tick size, Digits, MT5 Point or exchange instrument authority.
`tick_size("BTCUSDT")` explicitly refuses that inference. Existing FX values,
format, banner, serialization and hashes remain unchanged. No FX session
candidate/default is modified.

`BYBIT_EXPECTED_24_7_UTC_V1` is an explicit continuous expected-observation grid.
Outages remain dated gaps. It does not prove historical uptime or select a
strategy's daily-pivot boundary. Coverage reports the requested grid, expected
closed bars, observed bars, missing spans and requested unclosed bars. Partial
coverage is never silently certified complete. Existing resampling reports
partial buckets without filling them; derived output retains coverage and is
not admitted for research merely because an OHLC row can be formed.

Warmup and evaluation spans are separately exposed and both must fit the same
readable DEVELOPMENT partition. Protected/non-DEVELOPMENT overlapping records
are denied even under another family. VALIDATION, OOS, sealed and
DEV_VALIDATION exposure are rejected before cache/HTTP access. An in-memory
fixture partition used in tests is not an authorization or registry admission.

Funding is an event stream. Without a historical schedule contract, expected
coverage is `NOT_ESTIMABLE_MISSING_HISTORICAL_SCHEDULE`. An explicit schedule
requires its authority hash; missing events are inventoried and never filled.
Current funding interval or instrument metadata cannot prove historical rules.

## Dry-run examples

From the repository root, in PowerShell (no downloads or writes):

```powershell
.venv/Scripts/python.exe scripts/acquire_bybit_public.py --help
.venv/Scripts/python.exe scripts/acquire_bybit_public.py --kind candles --start 2024-01-01T00:00:00Z --evaluation-start 2024-01-01T01:00:00Z --end 2024-01-01T02:00:00Z --asof 2024-01-02T00:00:00Z --dry-run
.venv/Scripts/python.exe scripts/acquire_bybit_public.py --kind funding --start 2024-01-01T00:00:00Z --evaluation-start 2024-01-01T00:00:00Z --end 2024-01-02T00:00:00Z --asof 2024-01-02T00:00:00Z --dry-run
```

Dates above are request-plan examples only, not selected research partitions.
Real historical acquisition/admission, partition registration and strategy
replay require their separately scoped reviewed mission. Tick-level execution
parity still needs historical trades/quotes and execution semantics. Candle,
funding and mark acquisition alone makes no edge or qualified economic claim.

## Completed checkpoint validation

STATUS=PASS for bounded implementation and deterministic fixture validation.
Python: existing project environment, 3.13.17. All commands below ran from
`D:\edge lab bybit\ag-edgelab` with process-local `$env:PYTHONUTF8='1'`.

Baseline, before WP2 edits:

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_btcusdt_legacy_m5_binding.py tests/test_data_authority_r1.py -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
```

Exit 0: **132 passed, 0 failed, 0 skipped**.

Final focused regression:

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_bybit_public_data.py tests/test_btcusdt_legacy_m5_binding.py tests/test_data_authority_r1.py -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
```

Exit 0: **206 passed, 0 failed, 0 skipped**, 11.52 seconds. This includes
74 new WP2 cases. The initial focused attempt exposed an invalid one-minute
test-fixture evaluation boundary (50 passed, 9 failed); the fixture was corrected
without relaxing the interval guard. Intermediate focused runs passed 191 and
202 tests as coverage was added. No existing test was removed or weakened.

Final required full regression:

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
```

Exit 0: **1682 passed, 0 failed, 23 skipped, 0 warnings**, 292.07 seconds.
Total collected: **1705**, versus 1631 at the accepted WP1 checkpoint (+74).
One earlier full run was deliberately interrupted before completion to tighten
raw-object request identity and rate-limit validation; it is not counted as a
completed regression result. No new full-suite baseline run is claimed.

CLI `--help` and the candle dry-run example above both exited 0. The CLI fixture
also verifies that `--acquire` exits 2 at this checkpoint, that dry-run writes no
cache files, and that its output explicitly reports no network or admission.

Preservation audit: all 11 pre-existing untracked WP1 files match their starting
SHA256 values. Four synthetic FX canonical serialization hashes match the HEAD
implementation byte-for-byte. Existing authority/governance files and all frozen
evidence are unchanged. The only tracked-code diff is the five-line compatible
schema extension; other WP2 deliverables are new source/test/documentation files.

```text
START_BRANCH=fix/wp1-binding-corrections
FINAL_BRANCH=feat/bybit-public-data
BASE/PARENT_SHA=9affbd9d94d5b0aeb40bcce5b6417acbebb6e63d
FINAL_SHA=9affbd9d94d5b0aeb40bcce5b6417acbebb6e63d
TREE_SHA=ba3b6717be820a0199ce28771837c334bdef147b
WORKTREE_CLEAN=NO
SEALED_HOLDOUT_ACCESSED=NO
DEV_VALIDATION_ACCESSED=NO
HISTORICAL_MARKET_DATA_DOWNLOADED=NO
RESEARCH_EVIDENCE_ADMITTED=NO
STRATEGY_PERFORMANCE_EVALUATED=NO
EXECUTION_CAPABILITY_ADDED=NO
CRYPTO_DATA_ADAPTER_AUTHORITY=NONE (unchanged)
edge_status=UNVERIFIED
verification_stage=DATA_ADAPTER_VALIDATION
```

SHAs identify the committed tree, not these uncommitted worktree changes.
No commit, push or merge. Stop at WP2 review; do not start WP3 replay.
