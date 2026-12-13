# OR4H Sprint 1 offline readiness review — 2026-12-13

Disposition: **BLOCKED / INSUFFICIENT_EVIDENCE**. EDGE_STATUS remains
UNVERIFIED; PRODUCTION_VERDICT is NOT_ISSUED. No candidate rejection or
promotion is justified by this review. No new backtest is recommended.

Review base: `9d8a914b0ad1f9fa412a5f908d7518a1e8c7b5c2`.
`docs/OR4H_VALIDATION_PLAN.md` was already modified before this review and
was preserved. Scope is existing OR4H DEVELOPMENT evidence only, separate
from the SD_1M scalper displayed in the terminal.

## Independently checked evidence

Paths below use these roots:

- COMMON = `C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files`
- TERMINAL = `C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/9BB124B7D418C7FB69DF2865535BA9BF`
- A = `COMMON/EdgeLab_OR4H_Isolated_Execution/R_20261211T054051Z`
- C = `COMMON/EdgeLab_OR4H_Sprint1/R_20261211_COST_DATA_V1`

1. Every one of A/FINAL_MANIFEST.json's 52 members exists and matches its
   recorded SHA-256 and byte size. There are 54 actual package files; the
   only unlisted files are FINAL_MANIFEST.json and FINAL_ARTIFACTS.sha256.
   This review did not separately parse the checksum index.
2. C/canonical_trades.jsonl has 92 rows, 92 unique trade IDs, 92 unique entry
   deal IDs and 92 unique exit deal IDs. A/or4h_native_background/deals.json
   has 185 records, including the initial deposit.
3. Each canonical entry/exit deal resolves in the native export. Entry
   volume, entry price, exit price, gross P/L, commission and swap match for
   every trade. Every row's native-deals hash matches the inspected export.
   Cash components reconcile exactly. Every planned-risk denominator is
   positive; stored net R equals net cash divided by stored planned risk
   using Decimal arithmetic. This validates arithmetic, not the adapter's
   original derivation of planned risk.
4. Recomputed cash is +$362.61 gross price P/L, $0 observed commission and
   -$42.95 recorded swap, yielding **+$319.66**. Cash PF is 1.1105091941.
   Total R is 6.8051005827; mean R is 0.0739684846; R PF is 1.1146056015;
   closed-position cumulative R drawdown is 15.0087989749R. This is not
   intratrade equity drawdown. The final position has `end of test` as its
   exit comment; its governing outcome treatment remains unresolved.
5. The December 12 terminal-agent handoff hash matches the plan's recorded
   pin. Its broader conclusions were not accepted as independent evidence
   without the specific checks described here.

## Newer existing reproduction artifacts

The review located two December 13 diagnostic packages not covered by the
plan's December 12 handoff. Their preparation documents record separate
owner authorization and one consumed launch each. These are records authored
by another assistant, not independently authenticated owner instructions in
this conversation. They confer no permission for any further action. The
repository plan and exposure records need reconciliation with these later
events before progression; no historical record was edited here.

Native XLSX exports were read directly with Python's standard-library ZIP
and XML readers, rather than executing the earlier comparison scripts.
Closed positions were compared in chronological entry/exit sequence against
the baseline, with counts checked separately. Fields compared: side, volume,
entry/exit broker timestamps, entry/exit prices, gross P/L, commission, swap
and exit comment.

| Existing export | Positions | Differences in checked fields |
|---|---:|---:|
| TERMINAL/MQL5/Files/EdgeLab_OR4H_OwnerAuthRepro_20261213/R_20261212T183600Z/native_report_owner_auth.xlsx | 92 | 0 |
| COMMON/EdgeLab_OR4H_OwnerAuth_M1_20261213/R_20261212T194500Z/native_report_owner_auth_m1.xlsx | 39 against August-entry subset | 0 |

Both XLSX reports show leverage **1:1**, whereas their prelaunch records
specify **1:500**. This configuration deviation remains OPEN; matching trades
does not establish its general immateriality or acceptance under the approved
run contract. No independent-engine parity or historical-financing authority
follows from matching these exports.

Grouping baseline trades by broker entry month independently yields August:
39 trades, -$179.13; September: 53 trades, +$498.79. This is a descriptive
split of known DEVELOPMENT evidence, not a basis for selecting dates or
claiming unseen performance.

## Remaining readiness requirements

| Requirement | Finding and closure needed |
|---|---|
| Original adapter/schema | Unresolved: campaign contract names adapter hash ac5e01d1838d067b9ae55b24b28e84de2f95d49fd28360f4d842f2ca968855b6, but original implementation/schema/conversion receipt is not established by inspected evidence. Custodian must supply the existing pinned source and receipt. |
| Equity path and outcome policy | Recorded equity DD 7.74% and bootstrap interval were not independently recomputed here. Existing mark-to-market path and end-of-test outcome policy are required. Closed-trade R DD cannot substitute. |
| Supplier/research identity | Prior records explicitly distinguish supplier and research hashes. Existing repair inventory and approval adopting the pinned research identity remain required; this review did not reconstruct a diff. |
| Historical financing | Current specifications and matching swap deductions do not establish dated August–September financing terms, rollover boundaries/prices and multipliers. Existing dated authority remains required. |
| Tester configuration | Later leverage deviation is open; baseline/four-arm tester financing configuration and divergence root cause remain unresolved. V4 settings cannot certify another lane. |
| Execution costs | Observed zero commission is not account-specific fee authority. Applicable account/entity/product terms and supported execution-cost bounds remain required. No live account was inspected. |
| Data and broker clock | Captured coverage audit discloses August 15 CopyRates=-1 and August 29 count=12. API failure is not a measured zero-bar result. Full tick/M1 qualification, source identity, server clock and gap disposition remain unresolved; no market data was opened or repaired here. |
| Exposure/partitions | Existing exposure review is preliminary and explicitly not OOS clearance. Reconcile later diagnostic events and authoritative partitions; known DEVELOPMENT remains exposed. |

The absence of an API run/operator ID is not a standalone blocker. A baseline
manifest exists and passes the checks above. Neither should be repeated as a
missing-evidence claim. Four-arm cash/sizing causality and V4 evidence were
not independently re-audited in this review; their prior dispositions remain
scoped to those runs.

## Evidence pins measured in this review

| Artifact | SHA-256 |
|---|---|
| A/FINAL_MANIFEST.json | efaf4bc56856c68186c7de3b3b16d35bfd38cb5b0b22e23f3445a58104fe2dd6 |
| A/or4h_native_background/deals.json | 927d40989b31bf5f35cda1648b94014659f61f4ed388eaab9d8eba11c22d90f3 |
| C/canonical_trades.jsonl | 892bed028e7bda3713dca37e9a7def8083319421afca811725b887f8147688a5 |
| Two-month XLSX above | 620ead0b1723be5c3d2a4c51b72a62534922705ea0ed7ff5e7a04626284e79d3 |
| One-month XLSX above | ffac19c2ff04517d2a7d02ed19a4c85a977dbcb1d67f46ce13d8637675ad4ba5 |
| TERMINAL/MQL5/Files/EdgeLab_Agent_Handoff/20261212/OR4H_OFFLINE_RECONCILIATION_20261212.md | 1811ca9049595b0ad05c80d18b1734cd37a35d89ceaaceb5875a940d3b0999b2 |

## Next action and limits

Obtain existing custodian records for the open requirements, reconcile the
later diagnostic authorization/exposure records, and assess readiness again.
If records were never captured, record them as unavailable. Producing new
evidence requires a separately authorized, preregistered mission; this review
does not authorize one. Current recommendation: hold Sprint 2 and OOS.

Validation used read-only hash/size checks, native-deal reconciliation,
Decimal recomputation and direct XLSX comparisons. No automated test suite
was run because no implementation changed. Only this report was added; no
EA, preset, evidence artifact or governance record was changed. No tester
launch, compilation, data acquisition, account query, order, OOS/holdout
access, commit or push occurred. Execution capability added: NO.

## Follow-up closure work — 2026-12-13

This section supersedes the specific incomplete findings above. It does not
change a historical artifact or authorize another launch.

### Items resolved from existing evidence

- **Tester configuration inventory:** A/or4h.ini, or4h_background.ini,
  control.ini, control_background.ini and control_short_path.ini exist in the
  previously verified 52-member manifest. All specify BTCUSD M5, Model=4,
  [2026.08.01, 2026.10.01), Leverage=1:500 and ExecutionMode=0. The OR4H
  files select the pinned research Expert and comparison preset. Their
  existence closes the missing-written-configuration claim. It does not
  establish the applied leverage or contemporaneous symbol financing terms.
- **Repair inventory/rationale:** the existing
  COMMON/EdgeLab_OR4H_Fakeout_R1_20261211T043248Z/README.md lists ten repairs,
  including tester guards, exact range coverage, signal boundaries, stop
  extremes, setup replacement, sizing and logging. Its SHA-256 is
  685a1c878339cae4f5feb75eff281d833c5f6b27ec39af1d17c4a62a17eacd40.
  The inventory/rationale exists; identity-adoption approval remains open.
- **Canonical object identity:** independently parsed the existing trade-list
  JSON with the repository's current TradeListRecord model in `.venv`.
  Its 92 trades yield object hash
  0a3bc7eceb975de469c8fc87cc892179de330de2319b4a7f89c156b516cec0f4,
  matching the economics record. This differs legitimately from the file-byte
  hash 76f6dda4e48ac6846ad60d74ea35e0e87dbdb0684ca000f32c61d56af2c531bf.
  Current-model validation does not authenticate the historical adapter/schema.
- **Expectancy interval:** independently executed the repository's
  bootstrap_expectancy_ci on the existing canonical net-R values, 5,000
  resamples, seed 0. Estimate 0.07396848459425619R; 95% interval
  [-0.21764670490201146R, 0.3682931116129923R]. This exactly reproduces the
  recorded trade bootstrap. It crosses zero and remains a DEVELOPMENT
  diagnostic. The session-block interval was not recomputed.
- **Sprint 1 package integrity:** all 18 members of C/MANIFEST.json match
  their recorded byte sizes and SHA-256 values.

### Searches and limits established

An exact-hash search inspected 229 unique Python files under the repository
OR4H research directory, MT5Research/MQL5, the active terminal's
MQL5/Files/Temp, and COMMON's EdgeLab_OR4H-prefixed directories. No file
matches the declared original adapter hash ac5e01d1838d067b9ae55b24b28e84de2f95d49fd28360f4d842f2ca968855b6.
This is a bounded negative result, not proof that the adapter never existed.
No replacement adapter was manufactured or existing script executed.

The existing broker reply at
COMMON/EdgeLab_OR4H_ExternalSources/R_20261212_BROKER_REPLY_V1/broker_reply.txt
has SHA-256 34b048c0b1653a3e49340592467e0278ef92ced0b68a03bc2d29a1baa8b31bb3.
It declines individual historical tick-gap/zero-tick verification and the
requested detailed historical records/verification format, and explicitly
says current specifications do not confirm historical conditions. This is
an inspected captured reply, not a newly authenticated broker response or a
claim that every possible broker record is unavailable. No message was sent.

### Concrete remaining-evidence handoff

| Item | Existing evidence to supply or decision to record | Responsible party |
|---|---|---|
| Original conversion | Original adapter at the declared hash, historical schema/version and native-to-canonical receipt; otherwise explicitly record unavailable | Original run/adapter custodian |
| Equity/outcome | Captured mark-to-market equity series and original end-of-test outcome policy; otherwise explicitly record unavailable | Original run custodian |
| Candidate adoption | Existing approval adopting repaired source c5cf9f54… and its disclosed behavior as the campaign identity | Owner/governance custodian |
| Financing/cost/data | Dated account-specific financing/fee and server-clock/data-quality authority, or an explicit evidence-unavailable disposition | Broker/account/data custodian |
| Leverage | Evidence explaining requested 1:500 versus reported 1:1; approve a disposition only after supported diagnosis | Tester configuration custodian and owner |
| Exposure | Reconcile the two later known-window diagnostic events and their authorization records; assign future partitions only through governance | Owner/governance custodian |

If records are unavailable, the concrete future mission must preregister a
new evidence contract before collection: exact research-source adoption,
documented applied tester settings, per-run symbol specifications, versioned
adapter/receipt, full equity capture, dated cost/clock/data authority, exact
population and partition identities, and a launch/stopping budget. A new
replay alone cannot manufacture historical broker authority. This is a
preparation checklist, not an approved configuration or permission to run.

**Final follow-up disposition: BLOCKED / INSUFFICIENT_EVIDENCE.** The
resolvable inventory/hash/statistics gaps above are closed; the original
provenance and authority gaps remain. No honest claim that all blockers are
fixed is supported. EA, presets, terminal state and governance records remain
unchanged. New launches, account queries, messages, downloads, OOS/holdout
access and execution capability added: all NO. The pre-existing plan edits
are preserved. No test suite was necessary for these documentation changes;
verification consisted of the checks and exact recomputations above.

## Owner reconciliation — 2026-12-13

The [owner sign-off](OR4H_OWNER_SIGNOFF_20261213.md) resolves current candidate
adoption, owner custody, demo-only target and owner confirmation of the two
December 13 diagnostics. Prior contemporaneous written/logged approval
records remain unavailable; no historical approval timing is inferred.
Standard STP live is explicitly not approved. Historical live-target fields
must not be treated as the current objective.

Original adapter/schema/receipt are now owner-declared unavailable; do not
reconstruct them. Equity series is unavailable unless explicitly attached in
the bundle; original end-of-test policy remains unavailable pending raw-log
confirmation of behavior. These requirements are not waived. The installed
research source was rehashed and matches the full approved c5cf9f54… pin.

Readiness remains INSUFFICIENT_EVIDENCE. Next task: review preserved raw logs
for final close-out and applied leverage, then prepare the prospective
demo-research evidence contract without launching a test or opening OOS.

## Raw-log findings and prospective contract — 2026-12-13

Independently decoded preserved logs; line numbers are logical decoded lines.

| Log | SHA-256 | Evidence |
|---|---|---|
| A/or4h_native_background/agent_bounded.utf8.log | c45a513c9c72843e4c07ec1dd98e295f05881709263ec304d9ed014ab59dc6ea | Line 2 reports leverage 1:500; line 1740 records end-of-test liquidation; lines 1744–1750 record final balance $10,319.66, 92 accepted requests, test passed and thread finished |
| TERMINAL/MQL5/Files/EdgeLab_OR4H_OwnerAuthRepro_20261213/R_20261212T183600Z/agent_log_tester_20261213.log | ec21a3b03f00c038b94b68863a5bfabfd912d774fb6017b07b3fbd38a10efb8f | Line 2 names loaded INI; line 28 reports 1:1 leverage; line 1766 records the same boundary liquidation; lines 1770–1777 show normal completion |
| COMMON/EdgeLab_OR4H_OwnerAuth_M1_20261213/R_20261212T194500Z/agent_log_tester_20261213.log | 77700b659039c9f84a1db06e9034ae0be1b1d07d8abc4c01dfedff05d876b35e | Contains both later runs. August block begins at line 1778; line 1803 reports 1:1; lines 2784–2786 show $9,820.87 final balance, 39 accepted requests and test passed |

Observed boundary behavior is confirmed: at broker time 2026.09.30 23:59:55,
MT5 closes short order 184, 0.04 BTCUSD, opened at 83439.03, at 83680.57,
with exit deal 185. This matches the canonical final trade's -$9.66 cash and
`end of test` comment. It is tester liquidation, not a strategy SL/TP exit.
No additional liquidation marker occurs in the August-only block. This
resolves observed behavior, not the unavailable original preregistered outcome
policy or equity path. Shared earlier blocks are not independent evidence.

Leverage discrepancy is confirmed but unexplained: baseline initialization
reports 1:500; later diagnostics report 1:1 despite written 1:500 configs.
Current pre/post symbol snapshots do not expose the tester's account-setting
resolution mechanism, and report zero tick size/value as unusable for risk
derivation. No root cause or immateriality is established. No INI was changed.

Prepared the [prospective evidence contract](OR4H_DEMO_EVIDENCE_CONTRACT_DRAFT_20261213.md),
with required captures, stop conditions and unassigned launch-critical fields.
It is not launchable and does not replace the missing historical adapter.

Readiness remains INSUFFICIENT_EVIDENCE; edge_status=UNVERIFIED;
verification_stage=DEVELOPMENT_BASELINE_AND_SPRINT1_GATE. Next task: offline
capture-feasibility/settings-diagnosis specification, followed by a bounded
implementation mission for owner review. No launch, account query, download,
OOS access or execution capability was added. Documentation-only changes;
validation consisted of raw-log inspection and document whitespace checks.
