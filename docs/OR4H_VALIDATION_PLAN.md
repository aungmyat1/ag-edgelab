# OR4H Fakeout v1.00 Backtest Edge-Determination Plan

**Status:** `UNVERIFIED`; current Sprint 1 readiness is
`INSUFFICIENT_EVIDENCE`. Existing backtest evidence is not a verified edge.
Sprint 2, OOS, and new tester runs remain on hold; this plan does not authorize
a replay, data acquisition, strategy mutation, OOS access, or execution.

## Objective and claim

Determine whether governed backtests establish a repeatable, statistically
supported, cost-aware edge for the unchanged owner-supplied OR4H v1.00 rules.
The task is to falsify or verify the fixed candidate—not to optimize until a
positive result appears. Valid outcomes are `EDGE_VERIFIED`, `NO_EDGE`, or
`INSUFFICIENT_EVIDENCE`; no outcome or completion date is guaranteed.

The existing OR4H backtest lane is VT Markets BTCUSD CFD on MT5 M5. Its
results are market- and venue-specific and do not establish an FX edge, a
Bybit BTCUSDT perpetual edge, or the broader owner objective of one candidate
independently verified on FX and crypto. Each additional instrument or venue
requires its own explicit data, clock, contract, friction, and exposure
binding; evidence cannot be transferred silently.

## Current answer: is there a verified edge?

**No verified edge has been established.** The current evidence supports
`edge_status=UNVERIFIED`, not `EDGE_VERIFIED` and not a production `NO_EDGE`.
The corrected Sprint 1 gate is `INSUFFICIENT_EVIDENCE`: the candidate is
neither rejected nor promoted, and the known-sample 95% expectancy interval
crosses zero.

The previously reported VT Markets BTCUSD CFD DEVELOPMENT baseline on
`[2026-08-01, 2026-10-01)` lists 92 closed positions, net +$319.66,
PF 1.1105, and 7.74% equity drawdown. It includes -$42.95 recorded swap and
zero observed commission. These are known-window development results, not
unseen verification evidence. The previously reported 95% expectancy interval is `[-0.218R,
+0.368R]`. These figures are reported aggregates, not independently verified
by this offline audit. A previously reported sampled spread-transfer sensitivity leaves +$318.30 conditional
on fixed fills; it does not resolve historical execution or financing.

Material blockers remain: account-specific execution-cost authority,
historical financing/transfer evidence, complete tick/M5 and broker-clock
qualification, exposure reconciliation, and disclosed missing opening-range
coverage. Observed stop-loss reference differences reach $21.85 per BTC. The
single authorized diagnostic-run budget is consumed. The prior review also
records a reproduction-drift / invalid-run disposition; that is a process
failure, not proof of `NO_EDGE`. There have been no authorized OOS opens for
this candidate and no further replay is authorized.

The current result must therefore be reported as:

```text
EDGE_STATUS = UNVERIFIED
SPRINT1_READINESS = INSUFFICIENT_EVIDENCE
PRODUCTION_VERDICT = NOT_ISSUED
OOS = NOT_RUN
NEW_BACKTESTS_AUTHORIZED = 0
```

The evidence and launch-budget disposition above comes from the preserved
OR4H Sprint 1 gate and review records. The implementation and decision order
below upgrades that existing plan; it does not reopen the consumed run budget.

## Frozen v1.00 rule identity

The immutable rule contract mirrors the supplied tester-only source:

- M5 bars; fixed 07:00 broker-server anchor every day; exact contiguous
  48-bar/240-minute opening range.
- Breakout requires a completed-bar close strictly outside the range.
  Opposite breakouts replace the pending setup. Entry is a market order on the
  first tick after a completed-bar close strictly inside the range.
- Stop uses the breakout extreme plus a 10-point buffer. If its distance is
  greater than 2.5 ATR(14), the six-bar swing may tighten it only when the
  proposed stop remains valid; it never widens the stop.
- Risk is 0.5% of equity, volume is floored to broker steps, and fixed-lot
  sizing is disabled. The target is 2R; spread-to-stop must not exceed 12%.
- Multiple trades are allowed; new entries are considered only before
  24 hours after the anchor. Existing positions have no time-based close and
  are managed by fixed SL/TP only.
- Tester-only execution is fixed to retail hedging mode, magic number
  `20261292`, and 20-point maximum deviation; optimization and forward modes
  are rejected by the source.

The source, compiled Expert, build receipt, and each market's tester preset are
content-pinned. A behavior change is a new strategy identity, not an edit to
this v1.00 contract.

## Required market bindings

Each FX and crypto binding must provide:

1. Instrument authority, broker/server identity, and broker-server timezone.
2. One or more UTC, M5 `DEVELOPMENT` dataset manifests and one or more
   non-overlapping, later UTC, M5 `OOS` manifests. Windows are half-open;
   all development windows must end no later than the first OOS window.
3. Hash-pinned broker-clock, data-quality/provenance, friction, exposure, and
   per-market acceptance authorities, plus the market-specific tester preset.
4. Explicit independent acceptance results for every declared binding.

The `OR4HValidationContract` model and offline loader enforce the structure,
cross-market coverage, market/dataset consistency, role and window separation,
artifact hash formats, contract hash, and local authority-file hashes. They do
not read dataset artifact paths or OOS bytes. Dataset authority, friction
completeness, exposure eligibility, and gate semantics remain the responsibility
of their governing authorities; a hash pin alone does not establish that those
authorities pass.

The preflight is fail-closed: missing market bindings, windows, required
authorities, files, or matching hashes reject the contract. It never repairs
or supplies missing values. The all-market gate helper requires exactly one
result per market and passes only when every result is `PASS`; it does not
issue `EDGE_VERIFIED`, `NO_EDGE`, or `INSUFFICIENT_EVIDENCE`.

For the existing BTCUSD CFD lane, keep the declared venue and contract
specific. A Bybit BTCUSDT perpetual, other BTCUSD CFD account/server, FX
instrument, or different clock is a separate binding/campaign, not a
substitution into the existing results.

## Upgraded implementation plan

This upgrades the existing Sprint 1 / Sprint 2 / Sprint 3 plan rather than
creating a second campaign:

1. **Sprint 1 — close existing evidence gaps before another backtest.** Audit
   the existing native-to-canonical adapter and 92-position baseline; close
   account-specific execution cost, dated financing, tick/48-bar clock and
   coverage qualification, and exposure reconciliation. Pin exact source,
   binary, preset, canonical trades and each input manifest. Recompute cash,
   planned-risk denominators, net R, PF and drawdown from trade-level evidence;
   account for embedded spread/swap once. Unknown costs remain null, never
   zero or a guessed proxy.
2. **Gate Sprint 1.** A completion result is an evidence-readiness decision,
   not an edge verdict: either `READY_FOR_SPRINT_2`, a justified DEVELOPMENT
   rejection, or `INSUFFICIENT_EVIDENCE`. The known 95% interval crossing zero
   is not by itself `NO_EDGE`. If cost, identity, exposure, or data gaps remain,
   stop here.
3. **Sprint 2 — fixed unchanged-rule DEVELOPMENT qualification, only after
   Sprint 1 passes and a new run is explicitly authorized.** Preregister the
   exact already-authorized time windows, sample schedule, data-quality rules,
   costs, metrics, stopping rule, and zero-variant budget. Do not select or
   extend dates after observing profitability. Use the existing isolated MT5
   setup sequentially, unique output folders, real-tick mode where supported,
   and capture source/binary/preset, report, orders/deals, and full agent logs.
   Reconcile every run independently; stop on invalid identity or missing
   evidence. This step is **not authorized by the current plan state**.
4. **Development decision and freeze.** Assess after-cost expectancy/R,
   uncertainty, drawdown, concentration, monthly/session/regime stability and
   cost/delay sensitivity against preregistered criteria. Sample targets are
   diagnostics, not substitutes for uncertainty. Keep behavior unchanged;
   any rule mutation requires a new candidate identity, separate preregistration
   and a new budget. Freeze exact candidate and authorities only after all
   promotion/stability requirements pass.
5. **Sprint 3 — unseen verification, only after separate authorization.**
   Before opening OOS, lock candidate, data roles, exposure events, friction,
   walk-forward folds, regime policy and verifier policy. Require qualifying
   per-market evidence, chronological folds and independent-engine parity as
   required by the canonical verifier. Do not access sealed holdouts without
   explicit governance approval. OOS failure rejects that frozen identity;
   it cannot be tuned and retried on the same window.
6. **Issue the governed verdict.** Only the production Edge Validator may
   issue the final result. Use `EDGE_VERIFIED` only when every required
   evidence, economic, friction, statistical, robustness, exposure, provenance
   and parity gate passes. Use `NO_EDGE` only when coherent authorized
   verification evidence supports it. Missing or invalid evidence yields
   `INSUFFICIENT_EVIDENCE` / `UNVERIFIED`, as defined by the verifier.

### Current production verifier gates

The OR4H campaign must use the existing `EDGE_VERIFICATION_V1` policy; the
values below are read from `src/ag_edgelab/verification/production.py` and
must not be weakened for this strategy. They apply at verification, not as a
shortcut for DEVELOPMENT readiness:

- At least 30 OOS trades, expectancy `> 0R`, profit factor `> 1`, and maximum
  drawdown `<= 20R`.
- The canonical 5,000-resample, seed-0 expectancy bootstrap lower bound must
  be `> 0R`.
- Friction stress at `1.0x`, `1.25x`, and `1.5x` must remain positive and
  nonincreasing with higher modeled friction.
- At least three coherent walk-forward folds, at least 30 trades per fold,
  and positive expectancy in at least 60% of folds.
- Regime evidence must be coherent, with at least 10 observations in each
  evaluated regime and positive expectancy; authority-backed parameter
  stability must pass.
- Independent parity must pass per-trade checks, trade-count delta `<= 1`,
  and expectancy delta `<= 0.02R`, with coherent independent engine authority.

Passing these numeric checks alone is insufficient: provenance, unseen-state,
dataset role, friction, walk-forward, stability, parity, and all other
canonical verifier coherence gates must also pass. For the broader FX-and-
crypto objective, apply the gates independently to each preregistered market;
do not pool results to compensate for a failed or unsupported market.

## Current blockers and next task

- The prior one-run diagnostic budget is consumed; no new backtest, ablation,
  Sprint 2, or OOS evaluation is authorized.
- Sprint 1 is complete as an assessment but remains
  `INSUFFICIENT_EVIDENCE`; execution-cost authority, historical financing,
  complete data qualification, and exposure/partition lock remain unresolved.
- Current BTCUSD CFD DEVELOPMENT results are known/exposed and cannot be
  relabeled as fresh OOS. The original owner objective across FX and crypto is
  not answered by this single-market campaign.
- The next task is offline review and closure of the Sprint 1 evidence gaps
  using already captured artifacts. Do not acquire data, re-run the tester,
  change the EA, or open OOS without a separate explicit authorization and
  applicable governance approval.

## Offline Sprint 1 evidence audit — 2026-12-12

**Disposition: BLOCKED; readiness = INSUFFICIENT_EVIDENCE.**
`edge_status=UNVERIFIED`, `PRODUCTION_VERDICT=NOT_ISSUED`, `OOS=NOT_RUN`,
and `new_backtests_authorized=0` remain unchanged. This audit stopped at the
required-artifact/authority gate; it neither rejects nor promotes the candidate.

Audit base commit: `85f50a64d2c2524a929a96656e13925fda9109b6`;
base tree: `a0014e34f0e851509ac5a9f2f857562362eb22d9`.
The worktree already contained modified and untracked campaign files. These
observations concern the current local bytes, not a committed evidence bundle.
This plan is currently untracked and is not a published campaign record.

### Identity and input pins

SHA-256 values computed offline:

| Input | SHA-256 | Finding |
|---|---|---|
| Ledger source location under `C:/Users/aungp/AppData/Local/EdgeLab/MT5Research/MQL5/Experts/EdgeLab_Parallel/or4h/OR4H_Fakeout_Research_v100.mq5` | `c5cf9f5424cb6208816295d7053295162fe3f98c45e28d702590de3e062b7549` | Matches the ledger's source pin. |
| `config/research/or4h_fakeout/OR4H_Fakeout_Research_v100.ex5` | `5b393b60e176ef3a421e25502179f8d1acd2854609f932228e6589661f1d3141` | Observed hash only; no baseline run manifest was located to authenticate this binary as the baseline producer. |
| `config/research/or4h_fakeout/OR4H_Fakeout_Research_v100.mq5.compile.log` | `e083d0f63b5a34e41f0b9e73c61000609a2178ab96a13cdde01ed2cd9c15fc04` | Records zero errors/warnings; does not establish source/binary/run linkage. |
| `config/governance/candidate_ledger.json` | `caa2b82d4ec4c0f524c9599c049bada3c5b01090de8fd57caac4ca87d1e61b13` | Current local status/aggregate authority consulted; not a trade-level receipt. |
| `config/governance/oos_access_log.json` | `316ec2b0839d4ffa077ee16ce463519642a9bfe42b6cb69ef52af69d03e44f01` | No OR4H entry located. Absence does not establish unseen eligibility or a campaign partition lock. |
| `config/governance/external_artifact_registry.json` | `9e0ffca03a486a4a9b43e5195a010558289385bb7994796f26f8f4babd081440` | No OR4H artifact reference located. |

### Missing evidence and unresolved checks

Repository filename/content searches found the OR4H contract model and its
tests, but no native-to-canonical adapter source, baseline preset, populated
campaign/run manifest, full 92-position canonical ledger, orders/deals report,
or full baseline agent log. The campaign directory's ignored-file inventory
also contains Python bytecode caches and
`review_drafts/20261212/broker_financing_packet/six_tester_positions.csv`.
Neither cached bytecode nor a six-position draft substitutes for the missing
full baseline and its pinned producer identity. They were not executed or
treated as authoritative evidence. No wider filesystem evidence discovery,
data acquisition, or artifact reconstruction was attempted after this gate failed.

Consequently, the following remain unverified:

- Cash totals, planned-risk denominators, per-position net R, PF and the
  expectancy interval cannot be independently reconciled. The ledger's 92
  positions, +$319.66, PF 1.1105 and interval [-0.218R, +0.368R] remain recorded
  aggregates, not recomputed findings of this audit.
- Embedded spread/swap and commission cannot be checked for omission or
  double-counting. Recorded -$42.95 swap and zero observed commission do not
  establish complete historical financing or account-specific execution costs.
  Unknown costs remain unknown; no zero-cost substitutions were made.
- Tick/M5 completeness, 07:00 broker-clock alignment, 48-bar range coverage,
  missing opening-range counts/reasons and the reported stop-reference
  differences cannot be qualified without pinned coverage and execution evidence.
- The known DEVELOPMENT window cannot be called unseen. Exposure reconciliation,
  campaign-specific partition registration and identity-bound authority remain
  unresolved; no OOS or sealed evidence was opened.
- Reproduction drift/invalid-run remains a process issue, not evidence of NO_EDGE.

The existing `contracts/or4h.py` loader validates metadata and artifact hashes;
it is not a trade adapter or cash/R reconciliation validator. No replacement
adapter or validator was invented without the required input schema/evidence.
Closure requires the already-captured, authority-linked artifacts above to be
made available; it does not authorize producing new backtests or acquiring data.

### Focused verification and boundaries

`.venv/Scripts/python.exe -m pytest tests/test_or4h_validation_contract.py -q -p no:cacheprovider`:
**11 passed**. These exercise contract validation using fixtures, not baseline
reproduction or production verification. An earlier attempt with default Python
failed collection because that interpreter lacks `pydantic`; no packages were installed.

Only this report section was added. Governance verdicts, EA, unrelated files,
and existing untracked artifacts were left untouched. No MT5/tester launch,
replay, ablation, Sprint 2, OOS/holdout access, data acquisition, broker tool,
order, commit or push occurred. Execution capability added: NO.

## Bounded offline evidence intake — 2026-12-12

**Readiness remains INSUFFICIENT_EVIDENCE; EDGE_STATUS=UNVERIFIED;
OOS=NOT_RUN; new_backtests_authorized=0.** This follow-up extends discovery
to the documented MT5 research directory. It supplements the earlier
repository-only findings without retroactively changing them.

### Search scope and located evidence

Read-only filename inventories covered the repository (including ignored
campaign files, excluding `.git` and `.venv`) and the documented
`C:/Users/aungp/AppData/Local/EdgeLab/MT5Research` directory. Content inspection
was limited to project/governance documents, the OR4H report and preset below,
and an OR4H-pattern check of `Tester/logs/20261212.log` (no matches). No
other filesystem root, broker, data service, OOS or holdout was searched/read.

Under that MT5 research root, newly located files and measured SHA-256 pins:

| Relative path | SHA-256 |
|---|---|
| `reports/OR4H_ISOLATED_20261211T054051Z/or4h.htm` | `f15561e916fe63dd85aa8546e3237a9bde2fb373e6a2ba940c28e7ac1773af04` |
| `MQL5/Profiles/Tester/or4h_FIXED0700_COMPARISON_R1.set` | `ab166e72f84509f52b7ad83ce11e80a1507555b67299ce4c3911351bf1824d5d` |
| `MQL5/Profiles/Tester/OR4H_Fakeout_Research_v100.set` | `195bb68aed06214f6ea19d680f693a6a017aa10f69b49e36b2c93a574dfe17ee` |

The installed source rehash matches the ledger's
`c5cf9f5424cb6208816295d7053295162fe3f98c45e28d702590de3e062b7549`.
The installed binary rehash is
`5b393b60e176ef3a421e25502179f8d1acd2854609f932228e6589661f1d3141`,
matching the repository binary measured earlier. These are current-byte
measurements, not retrospective proof of baseline producer identity.

The native report identifies VTMarkets-Demo build 6380, BTCUSD M5,
2026.08.01–2026.10.01, USD 10,000 initial deposit and the expected v1.00
inputs. The fixed-comparison preset's inspected inputs match those reported
inputs. No captured manifest authenticates either preset as the actual run
input. The report contains native Orders and Deals tables; therefore a native
orders/deals report is now located, rather than missing. A complete canonical
position ledger and its original adapter remain unlocated.

### Independently checked report arithmetic, with limits

A read-only, standard-library HTML extraction with Decimal arithmetic checked
all 184 BTCUSD deal rows: 184 unique deal IDs, 92 entry rows and 92 exit rows.
This is a deal-row count, not authenticated canonical position-ID reconciliation.

- Profit column sum: +$362.61; swap: -$42.95; commission: $0.00 as recorded.
- Net cash: +$319.66; final balance: $10,319.66. All intermediate deal balances
  reconcile exactly from the $10,000 deposit; zero balance discrepancies.
- Positive net deal cash: $3,212.27; absolute negative net deal cash: $2,892.61;
  their ratio is 1.1105091941, consistent with the reported PF 1.1105.
- Realized-balance maximum drawdown: $739.18, or 7.0738448% of its associated
  running balance peak. This agrees with the report's balance drawdown rounding.
  The reported 7.74% equity drawdown is not independently recomputed: deal
  balances do not supply the intratrade mark-to-market equity path.
- One exit is labeled `end of test`; its boundary treatment needs the original
  outcome policy. It must not silently be treated as an ordinary SL/TP exit.

These checks validate internal cash arithmetic of this captured native report.
They do not independently reproduce the backtest or authenticate the run.
Planned-risk denominators, net R and the reported expectancy interval
[-0.218R, +0.368R] remain unverified. Swap is included once in this cash sum;
no additional spread deduction was made. Fill prices alone do not quantify
embedded spread or establish historical slippage/financing authority. Zero
recorded commission is an observation, not proof of an applicable zero-fee tariff.

The report asserts 100% real ticks, 17,225 bars and 8,081,506 ticks. Those are
native summary claims, not independently qualified tick/M5 coverage. They do
not resolve the 07:00 broker clock, missing opening ranges, or source gaps.
Exposure/partition lock remains unresolved; known DEVELOPMENT stays known.

### Required handoff checklist and stop

The bounded search did not locate the required linked evidence below. Intake
stops here; nothing is reconstructed, repaired or inferred.

| Missing or unlinked artifact | Why required | Who / captured source must supply it |
|---|---|---|
| Full canonical 92-position ledger, including native order/deal/position mapping | Establish position population, complete cash/R outcomes and boundary handling | Owner or original baseline evidence producer: original archived canonical export |
| Original native-to-canonical adapter source, version/hash and schema | Audit pairing, rounding, cost inclusion and R calculation | Original adapter author/run producer: captured source and conversion receipt |
| Baseline run manifest and actual preset hash | Bind window, venue/account specs, model, source/binary/build, report and preset to one authorized run | Original run operator: existing run-folder manifest and launch receipt |
| Complete baseline agent log with OR4H_PLAN/SIGNAL/END/SUMMARY records | Establish planned risk, acceptance accounting, rejected ranges and completeness | Original run operator: archived tester-agent log for the baseline, not a new launch |
| Build receipt linked to the baseline executable | Prove source/compiler/binary identity at run time | Original build producer: captured build receipt and run-time binary pin; current compile log alone is insufficient |
| Captured equity path and original outcome policy | Recompute equity DD and classify the end-of-test close | Baseline report/export producer: archived mark-to-market evidence and policy |
| Tick/M5 quality inventory, 07:00 server-clock authority and session/range rejection inventory | Qualify exact 48-bar ranges, missing sessions, gaps and clock alignment | Original data/run custodian: already-captured quality/clock records and agent logs |
| Dated account-specific financing, execution-cost and contract evidence | Verify swap transfer, commissions, spread/slippage and observed stop-reference differences | Owner/original cost-evidence custodian: existing archived venue/account evidence; no new collection authorized |
| Campaign exposure history and partition lock | Authenticate known DEVELOPMENT scope and prevent unseen relabeling | Owner/governance custodian: existing preregistration, exposure receipts and dataset bindings |

**Exact next owner action:** provide the existing archived baseline evidence
bundle (or exact paths within the documented research locations), with its
original manifest and the checklist artifacts. If an item was never captured,
state that it is unavailable; do not regenerate it under this task. Any future
backtest requires separate owner/governance authorization and preregistration.

Only this evidence-report section was added during intake. No EA, governance
record, adapter or evidence artifact was changed. No test/replay code was run;
the in-memory HTML cash check above was the only calculation. No MT5/tester,
ablation, Sprint 2, OOS, holdout, acquisition, broker tool, order, commit or push
occurred. The plan remains an untracked, unpublished local report.
