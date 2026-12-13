# OR4H amended baseline prelaunch gate — 2026-12-13

**PASS_FOR_AUTHORIZED_SINGLE_RESEARCH_LAUNCH. No launch performed.**
edge_status=UNVERIFIED; verification_stage=DEVELOPMENT_BASELINE_AND_SPRINT1_GATE.
This is a preparation/capture-feasibility decision, not a runtime leverage
check, completed evidence result, economic gate pass or edge verdict.

## Frozen owner approval and configuration

The owner explicitly approved the narrower native sampled-equity/deposit-load
contract. [Capture amendment V1](OR4H_SPRINT2_CAPTURE_AMENDMENT_V1_20261213.md)
SHA-256:
f50a6379b5a5b5b7e22c3ed6fb03e2361b65e6d5db88de2842fb516cd0bd9155.
The original preregistration remains unchanged at
985a1af11eeeffba64ac3381d176ada7ef8125aa0c055e3c4010644fbd8174af.

Run ID: **R_DEV_20261213T083207Z**.

- VTMarkets-Demo 1144985, BTCUSD M5, known DEVELOPMENT
  [2026-08-01 00:00, 2026-10-01 00:00), broker labels. No OOS/forward/holdout.
- Real ticks Model=4, USD 10,000, requested Leverage=100, ExecutionMode=0,
  local agent only, no optimization/visual mode/cloud/remote agents.
- Unchanged source c5cf9f54…, separately pinned binary 5b393b60… and preset
  ab166e72…; fixed 07:00 broker anchor and exact 12% spread gate.
- One launch total, no smoke test/retry, $0 external spend. Consumed=0;
  remaining=1. Any invalid initialization or capture consumes the grant.

External bundle:
`C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Sprint2/R_DEV_20261213T083207Z`.

Staged tester settings:
`C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/9BB124B7D418C7FB69DF2865535BA9BF/MQL5/Profiles/Tester/OR4H_SPRINT2_R_DEV_20261213T083207Z.ini`.

Load through the existing terminal's tester-settings interface; do not restart
the terminal with global startup configuration, change its account or alter
chart trading controls. The INI is staged, not yet loaded or executed.
Native report/export output directory has been created uniquely under
the terminal's MQL5/Files/EdgeLab_OR4H_Sprint2 with the same run ID.

## Checked gates

| Gate | Result |
|---|---|
| Paired source/binary/preset pins | PASS; verified installed bytes and retained copies |
| Requested config | PASS; dates, model, leverage encoding, target and no-forward/optimization/cloud settings checked by read-only utility |
| Staged INI identity | PASS; byte-identical to bundle baseline.ini |
| Refreshed current demo specs | PASS; direct clock/spec export clock_spec_1797150671_123084921.csv matches accepted reference across identity/leverage/swap/contract/tick/volume/margin fields and measured clock difference |
| Native cash extraction capability | PASS on preserved native XLSX, not new-run performance |
| Graph capture capability | PASS for exact observed UTF-16 TSV numeric layout; irregular sampling acknowledged |
| Narrower margin/equity measurement | OWNER_APPROVED; direct margin probe and exact per-tick equity remain unavailable |
| Tests | 35 focused tests pass |
| Preparation bundle | 15 manifest members verified for SHA-256 and size |

PRELAUNCH_MANIFEST.json SHA-256:
fb221be1961d1f62f39a45eb6fac2b54d381d16272a9384845bf0e4d79be73ae.
Capture/preflight producer copies and hashes are pinned in that manifest.
The identity-only receipt intentionally retains launchable=false because it
does not evaluate owner-approved amendments; the separate amended gate receipt
records this broader decision explicitly without altering that utility's scope.

## Runtime gates and next task

After recording budget consumption immediately before Start, launch once.
Actual leverage must show 1:100 in initialization and report. Capture native
report/XLSX, run-bound complete logs, Graph CSV and native deal receipt, bind
all artifacts to this run and verify final cash/graph/report consistency.
Review sampled load percentages and deal lots under the pinned specification;
retain ambiguous minute-level joins and distinguish aggregates from direct
margin calculations. Label/include tester end-of-test liquidations.

If leverage differs, artifacts are wrong-run/missing or reconciliation fails,
preserve everything, classify INVALID_OR_INCOMPLETE_EVIDENCE and stop with
zero remaining launches. Do not repair data, optimize, recompile the candidate,
request another run automatically, access OOS or issue an edge verdict.

**Next task:** execute the existing authorized single baseline using this
frozen configuration, then collect and validate the declared result bundle.
