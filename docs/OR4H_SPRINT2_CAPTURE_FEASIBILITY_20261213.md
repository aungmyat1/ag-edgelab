# OR4H prelaunch capture feasibility — 2026-12-13

Status: PRELAUNCH_BLOCKED. One authorized launch remains unconsumed.
edge_status=UNVERIFIED; verification_stage=DEVELOPMENT_BASELINE_AND_SPRINT1_GATE.
No preregistration bytes were amended, no candidate changed, no tester launched.

## Evidence interfaces

The [official MT5 tester documentation](https://www.metatrader5.com/en/terminal/help/algotrading/testing)
states that equity is plotted periodically between balance changes, and
deposit load represents margin/equity. Thus the native graph may support a
sampled equity/deposit-load record, not exact per-tick equity. An independent
[export guide](https://www.earnforex.com/guides/how-to-backtest-in-metatrader-5-strategy-tester/)
describes graph data export to CSV through its context menu. That secondary
description is not proof that this build exports the needed columns/precision.

The [official report documentation](https://www.metatrader5.com/en/terminal/help/algotrading/testing_report)
defines Margin Level as the minimum registered margin level; it is not an
OrderCalcMargin value for 1 lot. Native report headers/logs can establish
reported leverage, but cannot be relabelled as a direct effective-margin probe.

| Requirement | Available evidence | Prelaunch disposition |
|---|---|---|
| Applied leverage | Existing native initialization logs and report header | Supported post-run verification; immutable EA has no new abort hook |
| Equity export | Documented periodic graph; secondary description of CSV export | Numeric format/cadence and build-specific export remain unverified; not per-tick equity |
| Effective tester margin | Report minimum margin level; graph load definition | No direct tester-context 1-lot OrderCalcMargin observation established |
| Current terminal specs | Direct MQL snapshot, including margin/calculation fields | Current context only, not tester-context substitution |
| Identity/config receipt | Implemented new read-only preflight utility | Supported; not a native trade adapter or historical reconstruction |
| Native extraction receipt | Schema/mapping and actual graph/deal input format still needed | Not implemented or claimed closed by identity receipt |

Current terminal navigation was attempted without starting a test. Repeated
indicator alerts and tester-pane behavior prevented confirming the graph's
numeric export in this session. No unrelated EA graph data was imported into
OR4H evidence. The inspection does not prove export is impossible.

## Completed implementation and checks

`scripts/or4h_baseline_preflight.py` checks separate source/binary/preset pins,
fingerprints the preregistration and producer, and optionally checks requested
INI values. It rejects duplicate/default-inherited settings, wrong symbol,
window, leverage encoding, model and remote/cloud/forward/optimization options.
It writes a new exclusive-create identity receipt, never a launch request.
Requested config checks cannot certify the applied runtime environment.

An actual installed-artifact receipt is saved externally at
`C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Sprint2_Preflight_20261213/identity_preflight_receipt.json`.
Identity check PASS; config NOT_STAGED; launchable=false. The preregistration
sidecar was independently checked unchanged against SHA-256
985a1af11eeeffba64ac3381d176ada7ef8125aa0c055e3c4010644fbd8174af.

Validation: 21 tests passed across test_or4h_baseline_preflight.py and
test_or4h_validation_contract.py, including config drift, duplicate settings,
default inheritance and source tampering. No packages installed. No integration
or merge performed; no full-suite claim is made.

## Next task

Inspect/export the graph of an already completed known DEVELOPMENT test to
establish native CSV headers, timestamps, equity and deposit-load precision
without spending the authorized launch. Preserve that inspection as a separate
capability artifact, not new OR4H performance evidence. Determine whether a
supported tester-context margin export exists without candidate changes.
Then implement the prospective extraction receipt against the observed format.

If only periodic graph equity and aggregate margin are available, explicitly
propose a versioned preregistration amendment describing that narrower
measurement to the owner; do not silently treat it as the full capture frozen
in the current protocol or consume the run while the gates are unresolved.

## Native cash receipt implemented — continuation

Implemented the new prospective producer
`scripts/or4h_native_cash_receipt.py`, schema OR4H_NATIVE_CASH_EXTRACTION_V1.
It parses the single native report worksheet and exact Deals header, preserves
native rows and broker-labelled timestamps, pairs the supported single-position
entry/exit population and reconciles running balances and cash components.
Duplicate/malformed deal IDs, nonfinite numbers, unexpected symbols, partial
exits, nonchronological records and unpaired positions fail closed. It does
not silently generalize to netting, overlapping or partially closed trades.

Each receipt binds native XLSX bytes, current producer bytes and the compact
sorted JSON extraction object with SHA-256. It preserves the terminal's
`end of test` comment and labels boundary liquidation separately. It does not
derive risk, UTC, equity or effective margin. This is a new extraction producer,
not a reconstruction or authentication of the missing historical adapter.

Executed against the preserved owner-authorized two-month reproduction XLSX
620ead0b1723be5c3d2a4c51b72a62534922705ea0ed7ff5e7a04626284e79d3:
185 native rows including deposit, 92 paired trades, net +$319.66. Final
entry/exit deals 184/185 retain -$9.66 with tester-liquidation classification.
Every running native balance reconciles. No new backtest or market data read.

The external preflight directory now contains
`native_cash_capability_receipt_v2.json` and
`CAPABILITY_MANIFEST_20261213.json`; prior receipt versions are preserved.
Producer/output hashes and expected native cash/counts were independently
checked. The manifest is a capability inventory, not a run-evidence pass.
The current immutable preregistration and original candidate bytes are unchanged.

Focused verification now totals **30 passed** across native-cash receipt,
baseline preflight and validation-contract tests. This replaces the earlier
21-test count for the current implementation. The native extraction capability
is established for the inspected XLSX layout; full run-bound receipt assembly
will additionally need the new run's actual logs/config/report/equity artifacts.

Graph/export access remains pending direct inspection. The owner reported
the Graph visible, but the refreshed target-window view still showed the
live BTCUSD chart; a clarification is pending. Do not claim the numeric
export format has been observed. Next task: inspect that completed-test Graph
export, establish timestamps/equity/load precision and then resolve whether
a narrower sampled-equity/margin contract needs owner approval before launch.

## Graph export confirmed — supersedes pending-access finding

After the owner exposed the completed-test pane, selected Graph and observed
the context-menu entry `Export to CSV (Text file)`. Exported only the existing
graph, without launching or loading a new test, to the external preflight
directory as `existing_graph_capability_20261213.csv`.

Measured native SHA-256:
ac6b1f9edacfe8b0c5b886a603c9e7160baecc7ebf8e270988d78522496dc70f.
Format: UTF-16 BOM, tab-separated despite CSV extension; exact header:
`<DATE>`, `<BALANCE>`, `<EQUITY>`, `<DEPOSIT LOAD>`.
689 rows span 2025.12.01 00:00 through 2026.11.30 23:57. Monetary fields
are exported to two decimal places and deposit load to four decimal places.
Times are minute-labelled, with 32 adjacent same-minute pairs and a maximum
observed interval of 511,320 seconds. No uniform cadence is established.

This is a capability sample of the previously displayed completed test,
not an OR4H performance result or independently authenticated candidate-bound
equity path. Its terminal balance 7885.10 matches the previously inspected
SD_1M result, but this alone does not establish complete graph/run provenance.
Do not mix it with the separate OR4H cash receipt.

Implemented `scripts/or4h_graph_receipt.py` for this exact native layout.
It preserves duplicate minute-labelled points, checks chronology, finite
numbers, complete columns and nonnegative deposit load, and binds producer
and input hashes. It expressly leaves direct OrderCalcMargin and exact
intratick drawdown unavailable. External output: graph_capability_receipt.json.
Focused checks across graph, native cash, preflight and contract: **35 passed**.

Graph-export capability is now established at native sampled precision.
Direct effective tester margin per 1 lot remains unavailable from this export;
deposit load is a separate sampled measurement. Existing native cash receipts
remain valid; original preregistration is unchanged and launch remains blocked.
Next task: owner disposition of the [concrete proposed capture amendment](OR4H_SPRINT2_CAPTURE_AMENDMENT_DRAFT_20261213.md),
then freeze any accepted revision before preparing the launch gate receipt.

## Owner approval and amended prelaunch gate

The owner accepted the narrower measurement contract. Amendment V1 is now
separately frozen; original preregistration bytes remain unchanged. The
[amended prelaunch gate](OR4H_SPRINT2_PRELAUNCH_GATE_20261213.md) records PASS
for the authorized single research launch, with actual leverage and complete
same-run result capture still pending. Current demo specification refresh
matches the accepted reference, settings and producer bytes are pinned, and
all 35 focused tests pass. Launch count remains zero.
