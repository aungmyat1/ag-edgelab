# LSR external research bridge

Implemented 2026-12-10 (Asia/Rangoon). Research/evidence intake only; MT5 remains
the native engine for the current MQL5 candidate. This bridge neither changes
the candidate nor creates a Python translation or engine-parity claim.

## Reviewed sources and implementation choices

| Source | What was inspected | Applied here |
| --- | --- | --- |
| [AG Profit Trading](https://github.com/aungmyat1/AG-profit-trading-assit) | README blob `afd98e04d073d89a822645e9bc34a17ca680f0b0`, lines 1-110 | Separate deterministic/provenance checks from economic-edge and execution authority |
| [Bybit-Scalping](https://github.com/aungmyat1/Bybit-Scalping) | README blob `ade2d3ddcc85a7ee0ebedac8849f83231a56990d`, lines 1-100 | Explicit GET-only reads, identity checks and no implicit readiness from a connection |
| [Backtesting.py](https://github.com/kernc/backtesting.py) | `backtesting/backtesting.py`, blob `d356b21140e55b649104c01e0fe9afaa71dd2e1b`, lines 1095-1170 | Review spread/commission/margin semantics before substituting an engine; no engine installation or strategy port |
| [BacktestLoop docs](https://backtestloop.com/docs) and [API reference](https://backtestloop.com/api-reference) | Python/Backtrader runtime, market metadata and result pagination | A fixed-host, GET-only reader and explicitly non-authoritative observation importer |

The donor README claims are design context, not independently audited code
behavior. No donor strategy, broker execution path or third-party source code
was copied. The implementation reuses this repository's fingerprint helpers;
existing data admission, friction authority and production verifier remain
unchanged. It adds no engine dependency and preserves the documented engine
integration sequence.

BacktestLoop documents Python/Backtrader jobs, not native EX5 execution.
Backtesting.py documents a constant relative spread and scalar margin model in
the inspected interface. Neither establishes tick-level MT5/venue parity.
BacktestLoop fee models are simulated assumptions, not a dated VT Markets
BTCUSD contract/commission/swap authority. BTCUSD CFD, BTCUSDT spot and BTCUSDT
perpetual are distinct instruments; changing labels cannot make them equivalent.

## Implemented commands

Run from the repository using its Python environment:

```powershell
.venv/Scripts/python.exe -B scripts/backtestloop_bridge.py preflight
.venv/Scripts/python.exe -B scripts/backtestloop_bridge.py health
```

`preflight` verifies the candidate detached checksum and recorded artifact pins,
lists missing evidence and unresolved contracts, and exits 2 for BLOCKED. It
does not generate the MT5 pin header, switch flags, grant data authority or
launch a job. Valid file hashes prove identity, not economic admissibility.

`health` reads only the public health endpoint and sends no credential. A health
success does not establish authenticated access or instrument support.

Authenticated reads use `BACKTESTLOOP_API_KEY` from the local process environment.
Never paste the key into chat or a tracked file. No personal MCP configuration
or stored credentials are read or modified by this CLI.

```powershell
.venv/Scripts/python.exe -B scripts/backtestloop_bridge.py --output artifacts/btl_catalog.json catalog
.venv/Scripts/python.exe -B scripts/backtestloop_bridge.py --output artifacts/btl_export.json export --job-id 123 --result-id 456
.venv/Scripts/python.exe -B scripts/backtestloop_bridge.py --output artifacts/btl_observation.json inspect --export-file artifacts/btl_export.json
```

Replace example IDs with one explicitly selected, already-exposed completed
result. Do not read a sealed result as an integration test. Every output filename
must be new; overwrite is refused. The tool never executes downloaded code.

No native BacktestLoop tools are exposed in the inspected tool session. This
implementation supplies a read-only REST fallback from public documentation;
it does not change the separately configured read-only MCP profile or enable
create/run/upload operations. Authenticated REST reads remain untested here.

## Evidence and security behavior

- GET allowlist only: public health, reference metadata, a selected job, its
  result list and selected result's trade/order pages. No mutation endpoints.
- Fixed HTTPS API origin, bearer header only, no credential-bearing query URL,
  refused redirects, ten-second per-request timeout and bounded response/page
  sizes. Errors suppress provider bodies and transport exception details.
- Page identity, counts, limits and totals must reconcile; repeated or changing
  pages fail rather than produce a silently truncated export.
- Result parameters are taken from the selected historical result, not the
  current job configuration, which may have been edited after execution.
- Missing commissions remain missing. Reported P/L and commissions are kept
  separate: the API examples do not specify enough sign/inclusion semantics to
  derive reliable net money or risk units. Vendor headline metrics are ignored.
- Open trades remain visible. Naive/invalid timestamps, wrong instruments,
  invalid quantities/prices and non-finite values are rejected.
- The observations have `verification_admissible=false`, no official verdict,
  no computed net PF/R and no promotion. They are not canonical fill evidence.

## Current result and next boundary

The public health GET succeeded. The current draft.4 candidate's artifact pins
verify; its preflight is BLOCKED by missing data, clock/session, specifications,
cost authority, runtime fixtures and unresolved contract definitions. The
existing false MT5 pin flags and initialization refusal remain unchanged.

Before an external run can contribute comparable evidence, establish exact
venue/instrument/data identity, an explicit Python strategy implementation and
engine parity, complete native fills/positions/costs/initial risk, a trial/spend
budget and authorized DEVELOPMENT scope. Before MT5 smoke/replay, provide the
actual pinned broker evidence and finish the existing startup/runtime gates.
Neither path can obtain those historical broker facts from a GitHub README or
a generic web-service fee preset.

Only an eligible frozen development survivor may enter separately registered
unseen verification. Existing inspected windows never become fresh by moving
to another service. The parent remains retired and the current edge status
remains UNVERIFIED.
