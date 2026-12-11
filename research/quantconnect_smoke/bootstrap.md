# Experiment on hold after setup cleanup

Current specification: `research/quantconnect_smoke/spec.yaml`. This file moved
from `bybit_h1off_bootstrap.md`; references below to former root paths are historical.
No prior run, test, verdict or authorization record is changed by this move.

# Bybit H1OFF: three-sprint bootstrap

Prepared 2026-12-10 (Asia/Rangoon). edge_status=UNVERIFIED.
verification_stage=SPECIFICATION_AND_CLOUD_CAPABILITY_PROBE_PENDING.
Scope: research-only QuantConnect Cloud backtests. No live deployment or MT5 changes.

## Identity and pins

Proposed adaptation: `BYBIT_BTCUSDT_P148_H1OFF_QC_V0_1`.
Parent: `PivotEmaRsiScalper_v148_H1_ARM_C_H1OFF`, RETIRED_NOT_PROMOTED.
This adaptation does not change the parent's disposition. Active chart/build/input
parity has not been checked; these are the saved reproduction package's pins.

| File | SHA-256, verified against local bytes |
| --- | --- |
| `Research_Releases/H1_RegimeGate/PivotEmaRsiScalper_v148_H1.mq5` | `d82aeec23c78e3c7b1bf04ccf20305e05785bba802d3b04eda0d38aa5595d668` |
| `Research_Releases/H1_RegimeGate/PivotEmaRsiScalper_v148_H1.ex5` | `63043b0adf8a70bbb028c75b86c6e140caea4d138d2eb09dc86586929a177abb` |
| `Profiles/Tester/P148v3_H1off_P0U.set` | `48b1f01ed6a772e72b5e36bbeddfcecf6fd64c0ada4f5b5beb50bf9a75f79381` |

Source authority: the pinned files above and
`artifacts/p148_revalidation/20261209T164606Z/strategy.json`.
All 65 inputs are captured in `spec.yaml`; capture is not completed port validation.
M5 execution, H1 EMA50 enabled, additional regime gate disabled, sweep first then
confluence fallback, partials disabled, BE and ATR trail enabled. No variant toggles.

## MT5-to-Bybit mapping

| Concern | Bootstrap decision / unresolved evidence |
| --- | --- |
| Instrument | Broker BTCUSD -> Bybit BTCUSDT USDT perpetual; declared venue adaptation |
| `_Point` | Original broker Point/Digits UNPINNED. Do not assume 0.01 or substitute exchange tick size. Convert `points * broker_point`, then apply declared exchange rounding |
| Quantity | Preserve risk-distance sizing intent; replace broker lots through explicit contract/quantity units and QC symbol properties. Historical tick, lot step, minimum notional and rounding remain unverified |
| Daily pivots | UTC 00:00 for adaptation; original broker-day equivalence UNPROVEN |
| Pending limits | Source uses ORDER_TIME_GTC. No timed expiry. Buy cancellation: ask >= entry + initial-order-risk * 1; sell: bid <= entry - initial-order-risk * 1 |
| Processing | Each source tick: pending cancellation -> position management -> automatic entry. Minute bars cannot establish tick parity |
| Costs | User-selected engineering assumptions: maker 0.0002, taker 0.00055, adverse one-tick slippage. Not verified fee authority or executable spread/queue model |
| Funding | Unmodeled for initial mechanical probe; net-economic result NOT_ESTIMABLE until an explicit supported model/evidence is bound |
| Warm-up | At least 50 closed H1 bars, 100 closed M5 bars, and prior D1/ATR14 dependencies. Indicator initialization/convergence must be reconciled, not inferred from these lower bounds |

## Sprint 1: specification, capability probe and mechanical smoke

Independent lanes: pin/spec inspection; QC data/account/export probe; smoke harness.
Do not wait for fee-tier modeling to write the harness. Do resolve units needed by
the harness, its exact seven-day UTC interval, account configuration and code identity.

1. Confirm authenticated QC access, create a backtest-only project and record project ID.
2. Confirm BTCUSDT CryptoFuture / Bybit symbol, minute and tick subscriptions, exact
   per-symbol coverage and entitlement. Dataset-wide start is not symbol coverage.
3. Declare a seven-day engineering window before reading its market observations.
   Keep stub identity separate from strategy identity; no H1OFF performance claim.
4. Stub submits one simulated limit, records acceptance/fill or no-fill terminal,
   and tests protective SL/TP update/cancel outcomes. Verify modifications actually
   execute; submitted updates alone do not satisfy the gate. No live-mode path.
5. Export a small run manifest and permitted derived order/event results through
   the account's supported result/export route. Verify byte count, sequence IDs,
   checksum and complete round trip. Missing/truncated events fail the gate.
6. Mark all inputs ported, excluded with reason, or unresolved; Sprint 1 only passes
   when every input has a reviewed disposition and all capability checks pass.

Current result: local pins PASS; cloud project/data/export/smoke NOT_RUN.
No QC connector was discovered in this session; account access is not established.

Continuation: prepared `research/quantconnect_smoke/main.py` and an export integrity
verifier. Six offline boundary tests passed using fake QC objects; cloud compilation
is untested. The stub declares a default seven-day engineering exposure window
[2024-06-03T00:00:00Z, 2024-06-10T00:00:00Z), without accessing its observations.
It uses QC default cost models, not the proposed fee/slippage assumptions, and
cannot establish H1OFF economics. Source hash is recorded in `spec.yaml`.
Opera Browser Connector reported disconnected; in-app browser host unavailable.
No cloud project or run was created. Account/export checks remain pending.

Local continuation validation (2026-12-10):

- Six focused probe boundary tests passed after final harness changes.
- Full suite: 1929 passed, 23 skipped, exit 0, 316.27 seconds; process-local
  PYTHONUTF8=1 and thread warnings treated as errors. No existing tests removed.
- Synthetic export checks: valid round trip accepted; wrong hash, wrong byte
  count and corrupt event sequence rejected. No market observations used.
- BASE/PARENT_SHA=05bcaae1e67d7cb892d2d7fe1182f46e79623d7c;
  FINAL_SHA unchanged (no commit created);
  committed TREE_SHA=9406b3a486bf57cd5694bf357b5a12a9af5dae3b.
- WORKTREE_CLEAN=NO; bootstrap/spec and research harness/tests are uncommitted.
- SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO (stub refuses live mode).
- STATUS=PASS for local preparation; BLOCKED for cloud access/run.

Changed files for this continuation: `bybit_h1off_bootstrap.md`, `spec.yaml`,
`research/quantconnect_smoke/main.py`, `research/quantconnect_smoke/README.md`,
`research/quantconnect_smoke/verify_export.py`, `tests/test_qc_smoke_probe.py`.
Remaining: account/project access, cloud compile, minute/tick entitlement probes,
permitted export/download round trip, reviewed input dispositions and MT5 fixture.

## Sprint 1 cloud attempt (2026-12-10)

- Fresh authenticated QuantConnect UI check: connected as Aung Myat. Existing
  project `40761976` remains untouched.
- Created separate project `40763549` (`Pensive Tan Manatee`). The platform's
  free organization allows one active code session; it is occupied by the
  existing project. Opening the new project's Code Environment returned
  `No Coding Session Available`. The existing editor shows unsaved oversized
  content, so its session was not stopped. The new project could not be renamed
  or receive the harness; no compile or backtest was submitted.
- Current official dataset documentation confirms BTCUSDT is a supported Bybit
  CryptoFuture pair with tick-to-daily data, but does not prove this account's
  BTCUSDT interval coverage or entitlement. No market data was accessed.
- Official platform documentation states Free organizations cannot write to
  Object Store, and Object Store downloads require Institution tier plus the
  derived-data agreement. Harness export was changed to the documented
  Backtest Results `Logs > Download Logs` route; that route remains untested.
- Updated harness SHA-256:
  `0d97a65caf26cfc14c6a02f28ce45a5411770325f4d441d14c9f22f6e84caf9b`.
  The declared interval remains
  `[2024-06-03T00:00:00Z, 2024-06-10T00:00:00Z)`, engineering exposure only.
- Local smoke tests: 6 passed after the log-export and OCO partial-fill fixes.
  Full repository regression is being rerun with `PYTHONUTF8=1`; the first
  default Windows-codepage run failed one existing ledger identity test because
  Unicode punctuation decoded as replacement characters.
- `edge_status=UNVERIFIED`; `verification_stage=ENGINEERING_SMOKE` (cloud run
  incomplete); parent remains `RETIRED_NOT_PROMOTED`. No holdout or raw data
  accessed; no execution capability added.

## Sprint 1 continuation after backup (2026-12-10)

- The user-provided external backup of project `40761976` was verified at
  265,298 bytes, 264,982 characters after newline normalization, SHA-256
  `608ba3dee0dbb48b44a45bfe410983e04222f9a40d815dd67ec747bdbcc2b32f`.
  The original cloud project was preserved; its workspace was closed after the
  user authorized this step.
- QuantConnect remained authenticated as Aung Myat. The intended new project
  route resolved to `40763549` (`Pensive Tan Manatee`). The coding environment
  still showed `Loading coding environment...` after waiting and reloading;
  the workspace view was blank. No rename, upload, compile, or backtest occurred.
- A separate `Well Dressed Fluorescent Yellow Rhinoceros` workspace appeared
  in the sidebar; its identity was unresolved and it was not modified.
- Current local harness SHA-256 verified as
  `7674dcf60d7e9b6305ad874fcfbdced4e14bbcafd01a67bb94a7a6442eb7cb76`.
  Focused local tests: 6 passed. These offline tests do not establish cloud or
  LEAN execution. The declared interval remains
  `[2024-06-03T00:00:00Z, 2024-06-10T00:00:00Z)`, exposed engineering data only.
- Cloud compile/backtest, Bybit entitlement, tick probe, order-mechanics
  coverage, and Logs download/export integrity remain unverified. No cloud
  market data or orders were accessed. `edge_status=UNVERIFIED`;
  `verification_stage=ENGINEERING_SMOKE` (incomplete); parent remains
  `RETIRED_NOT_PROMOTED`.

## Coding environment diagnosis (2026-12-10 16:48 +06:30)

- Verified project `40763549` by its `/project/40763549/workspace` URL and
  `PENSIVE TAN MANATEE` heading. The `code/list` response was HTTP 200 and
  contained exactly one active cloud session: `29d508e3f4a8a3486e6b6f8e154a6891`,
  PID `40761976`, `Crawling Red-Orange Leopard`. Although that workspace had
  been closed earlier, its cloud session record remains active. No session is
  allocated to `40763549`; no session was created or restarted.
- QuantConnect status page reported all services online at 2026-12-10 10:18 UTC,
  including Coding and Algorithm Lab. In 128 observed requests, the workspace
  and API calls returned 200; no 4xx/5xx was observed. CSS/JS and the algorithm
  tree JSON were reported as 304 Not Modified cache responses, not server errors.
- Console contained 15 Pusher presence-channel `WebSocketError` warnings:
  `Invalid signature` (signature values intentionally redacted). No console
  error or network evidence establishes this as the editor startup cause.
- Screenshot captured outside git:
  `C:\Users\aungp\Documents\qc-40763549-workspace-20261210T1648.png`
  (SHA-256 `b78bedef356651dc02586ea869f1fe577e5fa84af3f0f75225340fff6acc60e9`).
- No target session existed to restart. `Code Environment` was not selected
  because it might start another session. Harness upload, compile, backtest, and
  all data/export probes remain blocked; preserve the active `40761976` session
  and retry only after its allocation is resolved.

## Sprint 2: port and fixture parity

Signal and management work can proceed independently against one shared event
contract; integrate through pending -> manage -> entry ordering. Run one bounded
fixture bundle with expected observations and executable assertions. The bundle
must include tick/quote events for management, M5 bars for signals and sufficient
H1/D1 prehistory; 50-100 M5 bars alone cannot cover warm-up or prove tick behavior.

Target coverage: sweep entry, confluence fallback entry, BE move, ATR trail exit,
unfilled GTC limit cancelled at the 1R runaway threshold, and rejected/consumed signal.
Use long/short coverage and accounting/causality assertions in the same suite.
Do not fabricate a trace if one captured window misses a required event; add a
separately identified synthetic segment or report coverage incomplete.

Fixture source: an isolated tester using the pinned source/settings and pinned
broker history/specification. Existing running terminal remains untouched. Capture
expected indicator values, quotes, source event order, orders, fills and management
decisions. Fixture is NOT_YET_ACQUIRED. Existing reports do not provide this trace.

Exit: no unexplained drift under preregistered numeric tolerances; every required
event exercised. This is port reconciliation, not independent edge verification.

## Sprint 3: bounded DEVELOPMENT and EdgeLab intake

Declare/commit the full candidate contract and exact DEVELOPMENT interval before
evaluation. Confirm permitted hosted-data use and evidence export. Import linked
candidates, events, fills, costs and outcomes through a thin adapter; retain reject,
cancel and no-fill terminals. Recompute economics in EdgeLab and reconcile totals.
Missing funding/friction/provenance means unavailable economic claims, not zero cost.
Freeze only if the existing promotion policy passes. Fresh OOS remains separately
authorized; freezing and independent verification are not four-day guarantees.

## Sequence exception record (five lines)

1. Owner requested this three-sprint QC-first engineering path on 2026-12-10.
2. Scope exception: hosted QC/LEAN capability probe before the usual external-engine sequence.
3. This note records the exception request; it is not an independent audit or blanket data grant.
4. Mechanical probe results cannot promote the parent or establish economic authority.
5. Existing candidate, admission, OOS, freeze and verification requirements still apply.

## QC capability sources and checks

- [Bybit futures dataset](https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/quantconnect/bybit-crypto-future-price-data): documentation advertises tick-to-daily data beginning August 2020 dataset-wide; actual BTCUSDT coverage untested.
- [Cloud Object Store](https://www.quantconnect.com/docs/v2/cloud-platform/object-store): storage and download permissions are account dependent. Verify save AND download; storage capacity alone does not prove export permission.
- [Security and IP](https://www.quantconnect.com/docs/v2/cloud-platform/security-and-ip): respect licensed-data/output restrictions; use permitted derived-results export, not raw candle/quote extraction.

Before a cloud run, record entitlement, quotas, chosen export mechanism, project/code
identity, seven-day interval and exposure purpose. No market data, OOS or sealed
holdout was accessed while preparing this bootstrap. Sprint dates are estimates.

## QuantConnect engineering smoke checkpoint (2026-12-10)

- Project `40761976` was stopped using its visible **Stop Environment** control.
  The resulting stop calls returned HTTP 200 `{"success":true}`; a fresh UI-driven
  `code/list` at 10:53:51 UTC returned `sessions: []`. The project and external
  backup remain preserved; backup SHA-256:
  `608ba3dee0dbb48b44a45bfe410983e04222f9a40d815dd67ec747bdbcc2b32f`.
- Project `40763549` remains named **Pensive Tan Manatee** (requested rename not
  completed). Its initial code session `ffba0e294f141bb540ee371b30bba034` was
  stopped after observed WebSocket 502 and `File not found by name` errors. The
  single authorized restart created active session
  `70e103bf49bb61bcd786dbddd3d462bb`; do not restart again without new authority.
- Local smoke source hash is
  `7674dcf60d7e9b6305ad874fcfbdced4e14bbcafd01a67bb94a7a6442eb7cb76`
  and matches this spec. The visible UI upload reported success and harness
  symbols appeared after restart, but cloud-saved bytes were not independently
  verified. A Cloud Build click produced no build request/result in observed
  XHR/fetch traffic. No smoke compile ID or backtest ID exists.
- Declared engineering interval remains
  `[2024-06-03T00:00:00Z, 2024-06-10T00:00:00Z)`. It is exposed engineering data,
  not unseen/OOS evidence. Minute and tick runs were not completed; Bybit
  entitlement, order mechanics, fills/open positions, tick access and export
  remain unverified. No derived artifact was downloaded; no raw market data,
  OOS or sealed holdout was accessed.
- After restart the browser console again recorded a WebSocket handshake 502.
  It also recorded `ENOSPC: no space left on device` while creating
  `/home/lean-user/.vscode-server-oss/data/logs/20261210T110348`,
  `/home/lean-user/.qc-vscode`, and VS Code history directories. QuantConnect's
  status page reported Coding online at 11:00 UTC; this does not establish a
  project-level fix. No further reload/restart was attempted.
- Support screenshot saved outside git at
  `C:\Users\aungp\Documents\qc-40763549-cloud-editor-after-restart-20261210.png`
  (SHA-256
  `65bc34dec6672562bd70036fc7e44c6302f161324791416cb0099ef796875bed`).
- Engineering mechanics coverage: not run, no observations. Export integrity:
  not run. `edge_status=UNVERIFIED`;
  `verification_stage=ENGINEERING_SMOKE` (incomplete/blocked). Parent remains
  `RETIRED_NOT_PROMOTED`.
