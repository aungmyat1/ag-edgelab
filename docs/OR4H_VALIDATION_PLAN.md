# OR4H Fakeout v1.00 Backtest Edge-Determination Plan

> **Latest owner disposition — 2026-12-13:** Sprint 1 reconciliation is
> [closed with declared limitations](OR4H_SPRINT1_CLOSURE_20261213.md).
> Historical evidence remains INSUFFICIENT_EVIDENCE / UNVERIFIED and
> non-promotable. The owner clears a fresh instrumented demo-research baseline
> once concrete prelaunch requirements are satisfied. This supersedes earlier
> blanket no-new-run statements only for that bounded research scope; it is
> not a Sprint 2 economic gate pass, OOS authority or execution permission.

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
At the time of that audit this plan was untracked and unpublished; it was
subsequently committed and pushed on `feat/or4h-validation-contract` as
`0c1d9fa`. The audit observations above still describe the local bytes
examined then, not a committed evidence bundle.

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
occurred. At that time the plan was an untracked, unpublished local report; it
was later committed and pushed on `feat/or4h-validation-contract` as `0c1d9fa`.

## Common Files review addendum — 2026-12-12

**EDGE_STATUS=UNVERIFIED; Sprint 1=INSUFFICIENT_EVIDENCE; OOS=NOT_RUN;
PRODUCTION_VERDICT=NOT_ISSUED; NEW_BACKTESTS_AUTHORIZED=0.** No candidate or
governance status is changed. Earlier sections remain historical observations
under their stated search scopes. Their missing-file findings must not be
read as global absence: the subsequently cited Common Files archives contain
the baseline manifests, logs, native exports and canonical files.

### Exact evidence locations and scope

All aliases below are relative to
`C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/`:

| Alias | Directory |
|---|---|
| A | `EdgeLab_OR4H_Isolated_Execution/R_20261211T054051Z` |
| B | `EdgeLab_OR4H_Fakeout_R1_20261211T043248Z` |
| C | `EdgeLab_OR4H_Sprint1/R_20261211_COST_DATA_V1` |
| D | `EdgeLab_OR4H_ClosureRework/R_20261211_V2/post_rework` |
| Q | `EdgeLab_OR4H_BaselineQuoteAudit/R_20261211_V1` |
| W | `EdgeLab_OR4H_Live5_SpreadWeek/R_20261211_V1` |
| E | `EdgeLab_OR4H_Live5_ExecutionReference/R_20261211_V1` |
| L | `EdgeLab_OR4H_Live5_Costs/R_20261211_READONLY_V1` |
| G | `EdgeLab_OR4H_GapClosure/R_20261211_GUARDS_COST_V1` |

The bounded review used D's manifest/gate record and selected members of the
directly pinned packages. It did not follow references inside those members
to further evidence, inspect an account, or independently recompute raw quote
archives. Package integrity and recorded findings are distinct from economic
authority or backtest reproduction.

### Independently supported checks

Measured manifest hashes:

| Path | SHA-256 |
|---|---|
| A/FINAL_MANIFEST.json | `efaf4bc56856c68186c7de3b3b16d35bfd38cb5b0b22e23f3445a58104fe2dd6` |
| B/artifact_manifest.json | `5381dcbbc1e80eda348885a03e981da2e5bff5af2380af44f2056f9b66caed99` |
| C/MANIFEST.json | `557d62d1456a47db546c96036d09b97e180431e0029d374bc633bfee4443f323` |
| D/manifest.json | `219abcfb8ec18c14928446dc0bdb23029628569cd6c67803f21ca85bd8ef4e16` |
| Q/MANIFEST.json | `8d5c23e02a471b39955eea7d8fb4d1d617d681b5e6b7aea79f6cfac459093788` |
| W/MANIFEST.json | `6d1201ede7c29041bcb3ec87829684f948bfaa442a3ab95c10da2c9cee4f8806` |
| E/MANIFEST.json | `8ccfe1c80ed62a5b4ef9bf9ead5d9bb28a8c305659aafa43956b4c508793517f` |
| L/MANIFEST.json | `ea98a01d1df818eea29d2393b928fdfb140ea14891239d94e8fed63212310085` |
| G/MANIFEST.json | `28c76ce9bee7476d0b300db3bcc158445c5230248be1e21dc58eeebc9da0bb38` |

D/sprint1_gate_record.json hashes to
`e428ad218ae7677978c18fb60ab189b4ef619ada78de1d9ef4d6b3da4e0d75fd`.
Its seven referenced manifest pins (A/C/Q/W/E/L/G) match the measured bytes.
Selected reviewed member sizes/hashes also match their enclosing manifests;
this is not a claim that every referenced raw archive was analyzed.

The earlier bounded Common Files check independently established:

- A/or4h_native_background/native_report.htm matches
  `f15561e916fe63dd85aa8546e3237a9bde2fb373e6a2ba940c28e7ac1773af04`.
  A's manifest pins the native report, orders, deals, derived positions and logs.
- C/canonical_trades.jsonl matches
  `892bed028e7bda3713dca37e9a7def8083319421afca811725b887f8147688a5`;
  C/canonical_trade_list.development.json matches
  `76f6dda4e48ac6846ad60d74ea35e0e87dbdb0684ca000f32c61d56af2c531bf`.
  All 92 detailed canonical rows reference A's measured deals hash and agree
  with native exports on checked entry/exit order references, times, prices,
  volumes and net cash; no mismatches were found in those fields. Their net
  cash sums to $319.66, and ordered trade IDs agree between canonical files.
  This does not independently validate every canonical field, net R or schema.
- A's bounded log matches the provenance-recorded lines 708–2457 of its
  archived UTF-16 snapshot after decoding. It contains INIT/RANGE/SIGNAL/PLAN/
  END/SUMMARY records; SUMMARY records 127 candidates, 127 terminals, 92
  requests, 92 accepted and 60 ranges. Completeness here is limited to that
  documented run slice; a snapshot is not a newly collected full agent log.
- B's build receipt binds the pinned research source/binary/compile log;
  A's preparation receipt records matching source/binary/preset copy hashes.
  These provide a captured provenance chain, not independent engine parity.

The $319.66 cash result therefore has internal native/canonical corroboration.
The reported 7.74% equity drawdown and expectancy interval remain unverified
by this review. Report arithmetic and selected-field agreement do not establish
a reproduced run or an independently verified edge.

### Evidence authority and remaining gates

The baseline is **VTMarkets-Demo BTCUSD CFD**, August–September 2026.
The intended **Standard STP live** account is a separate owner-declared target.
Archived **VTMarkets-Live 5** observations are a third evidence scope. Shared
broker/company names do not establish product-tier or historical applicability.

| Cited evidence | Supported scope | Gate limitation |
|---|---|---|
| D/execution_cost_model.json; D/historical_cost_transfer_policy.md | December 11 V2 accounting policy and hypothetical component sensitivities | Full friction remains NOT_ESTIMABLE; no empirical execution bound. Retain embedded spread and recorded swap once. Earlier financing proxy is explicitly withdrawn. |
| Q/summary.json; Q/quote_decomposition.json | Recorded conditional spread decomposition for 92 baseline trades, linked to canonical hashes | Exit quotes lack native fill milliseconds. The $318.30395 transfer scenario is conditional on fixed fills and excludes unknown execution/financing differences; raw quote arithmetic was not independently recomputed here. |
| W/capture_plan.json; W/coverage_groups.json; W/summary.json | Live 5 December 4–10 sampled-window records: 56 windows, 601,127 valid updates as recorded | Contemporary sampled spreads, not August–September historical-cost authority or full-session coverage. |
| E/plan.json; E/broker_reference.json; E/summary.json | Archived October 23–December 8 request scope; broker-stored execution references | Recorded 21.85 maximum adverse SL-reference difference is neither client-request slippage nor a guaranteed bound; client latency is unproved. |
| L/live_cost_summary.json | December 11 capture; returned October 23–December 7 Live 5 deal labels | Recorded zero commission/fees/swap is not a future tariff or swap-free authority. Standard STP tier remains owner-declared. |
| C/friction_binding.json; G/live_cost_evidence.pending.json | Declares intended Standard STP live target and missing bindings | Intended entity/server, applicable charges and execution bound remain unresolved; early pending state is not a denial of later Live 5 observations. |
| G/snapshot.json; G/gap_closure_status.json | December 11 07:17/07:22 UTC Demo snapshot and point-in-time corrected research controls | Not historical/live specifications or permission for another launch. |
| G/public_cost_source_manifest.json; G/cost_guide.html; G/standard_stp_guide.html | General official guides captured December 11 07:19 UTC; HTML checksums verified | No account/entity-specific BTCUSD authority follows. |
| C/coverage_audit.json; D/data_qualification_audit.json | Known-window disclosures: 60 full ranges, two incomplete sessions | August 15 CopyRates=-1 denotes API failure/unavailability, not zero bars; August 29 observed 12. Later observations cannot recreate tester-time availability. Full tick/M1 qualification and causes remain unresolved. |
| C/timestamp_binding.json; C/sources/source_manifest.json | Published summer UTC+3 binding scoped to July 31–October 1; source captures December 11 | Not server-specific attestation or a full-span independent clock binding; do not extend across DST. No referenced web pages were fetched. |
| C/dataset_roles.json; C/exposure_review.json | Known DEVELOPMENT, disclosed comparison/selection history; preliminary exposure review | Composite run identity is not approved raw-tick authority. Broader partitions and OOS/WF remain unassigned; absence of exposure events is not unseen clearance. |

### Explicit unresolved provenance and outcome requirements

| Requirement | Current evidence and disposition | Existing evidence owner/custodian must supply |
|---|---|---|
| Original adapter and schema | **UNRESOLVED.** C/campaign_contract.json records adapter hash `ac5e01d1838d067b9ae55b24b28e84de2f95d49fd28360f4d842f2ca968855b6` and schema names TradeListRecord/TradeOutcome. These declarations and matching output rows do not validate the original adapter implementation/schema version. No cited governing requirement waives them. D/sprint1_closure.py is a closure generator, not established as that adapter. | Original adapter author/run producer: existing adapter source at the recorded hash, exact schema/version and conversion receipt binding native inputs to canonical outputs. Do not reconstruct the adapter. |
| Equity path and outcome policy | **UNRESOLVED.** Native deal balances support realized cash/balance checks, not intratrade equity DD. One end-of-test exit requires explicit treatment. No cited policy waives outcome reconciliation or makes the reported 7.74% independently measured here. | Original tester/export custodian: captured mark-to-market equity path and original outcome/boundary-close policy. If never captured, state unavailable. |
| Supplier-to-research repair lineage | **UNRESOLVED.** B/run_contract.json explicitly says source_equivalent_to_supplier=false and distinguishes supplier hash `3e83713857177b3c5e34d891325a70d3ce1dc05da4a7099e9e2e2859098540e5` from research hash `c5cf9f5424cb6208816295d7053295162fe3f98c45e28d702590de3e062b7549`. B/supplier_provenance.json records preservation, not execution, of supplier code. These records do not independently adjudicate each repair or its approved strategy identity. | Original source/build custodian and owner: existing repair inventory/diff, rationale and identity-adoption approval tying the supplier draft to the pinned research candidate. No new repair/diff reconstruction is authorized. |

Accordingly, “unchanged v1.00” means the fixed pinned research candidate in
this campaign, not demonstrated equivalence to the supplier draft. The current
ledger's canonical ID OR4H_FAKEOUT_V1_00 and historical alias
OR4H_M5_FIXED0700_FAKEOUT_R1 must remain distinguishable from per-signal
candidate ordinals in trade rows. Archive scope does not amend current policy.

Native API run/operator IDs are not explicit required fields of the inspected
OR4HValidationContract. Their absence alone is not an additional gate failure;
required identity/provenance must still be demonstrated by the captured chain.
No missing requirement is waived merely because a manifest validates.

### Remaining owner handoff and stop

In addition to the three unresolved items above, request only already-existing
evidence from the following custodians:

| Blocker | Custodian and required existing evidence |
|---|---|
| Applicable execution-cost authority | Owner/original account-evidence custodian: entity/server/product-tier binding, applicable BTCUSD commission/fee terms and measured or justified execution/latency bound. Do not inspect a live account under this task. |
| Historical financing | Original financing-evidence custodian: dated August–September terms, actual rollover event boundaries/prices and applicable daily/weekend multipliers. Current terms and calendar-midnight counts do not supply them. |
| Data qualification / incomplete ranges | Original data/run custodian: captured raw-source identity and quality inventory, M1/tick validation and session-gap disposition. Do not repair history or generate missing coverage. |
| Broker clock | Original server/data custodian: existing server-specific clock attestation covering warm-up and baseline, including applicable DST conventions. |
| Exposure and partitions | Owner/governance custodian: existing authoritative exposure reconciliation and preregistered population/partition bindings. Known DEVELOPMENT cannot become unseen evidence. |

If these artifacts were never captured, record them as unavailable rather than
manufacturing replacements. Missing authority remains INSUFFICIENT_EVIDENCE,
not DEVELOPMENT_REJECTED or production NO_EDGE. Only a separately authorized,
preregistered future mission could produce new evidence.

This update appends only to this report. No ledger/status, evidence artifact,
EA or other repository file was edited. No broad search, reconstruction,
collection, tester/replay/compile, account inspection, OOS/holdout access,
commit or push occurred. No tests were rerun for this documentation-only update.

## Canonical trade-field recomputation — 2026-12-12

A read-only Decimal recomputation was performed from
`C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\EdgeLab_OR4H_Sprint1\R_20261211_COST_DATA_V1\canonical_trades.jsonl`
(SHA-256 `892bed028e7bda3713dca37e9a7def8083319421afca811725b887f8147688a5`).
The file contains 92 rows, 92 unique trade IDs and 92 unique entry-order
references. All rows have positive planned-risk denominators; every stored
`net_r` equals `net_pnl_usd / planned_risk_usd` to the stored precision.

Recomputed from those canonical fields:

- net cash `+$319.66` = gross price PnL `+$362.61` + swap `-$42.95` +
  commission `$0.00`; cash PF `1.1105091941`;
- total R `6.8051005827`, expectancy `0.0739684846R`, R PF `1.1146056015`,
  closed-position cumulative R drawdown `15.0087989749R`, and maximum
  consecutive losses `12`.

These match the corresponding values in `baseline_economics.json`
(SHA-256 `c68132dcab30b7a807ae72b06e155a0f57167c7631ac6581b03da8ca49b5140b`).
This recomputes metrics from the canonical output; it does not independently
validate how the adapter derived planned risk, the original adapter/schema,
native position IDs (all absent), mark-to-market equity drawdown, or the
reported bootstrap interval. It is not a new backtest or edge verdict.

The owner-selected scope for this recomputation is the pinned research source
and the VTMarkets-Demo baseline. This does not amend the separate Standard STP
live target recorded in the existing friction binding; cost applicability
between those scopes remains unresolved.

`EDGE_STATUS=UNVERIFIED`, Sprint 1=`INSUFFICIENT_EVIDENCE`, and OOS=`NOT_RUN`
remain unchanged. This addendum used only existing canonical records; no
evidence artifact or governance record was changed, and no tests were run.

## Owner decision — generated research assets in git — 2026-12-12

Commit `0c1d9fa` committed generated research assets under `config/research/`
(`.ex5` binaries, `.mq5` sources, `.ini`, `.set`, compile logs; ~4,880
insertions). This exceeds the `CONTRIBUTING.md` rule 9 externalization
guidance and the rule 10 delta target.

**Owner decision: keep these assets in git and record an explicit,
owner-approved exception.** Rationale: the OR4H campaign needs the pinned
source, binary, preset and compile log to remain retrievable alongside the
contract and tests while the Sprint 1 evidence gate is open. This is an
owner-approved exception, not a reinterpretation of the size rules.

Conditions carried forward:

- The exception covers only the already-committed OR4H/P1489–P1491 research
  assets in `config/research/`; it does not authorize committing further
  generated evidence or raw datasets.
- Future large generated evidence should still be externalized through
  `config/governance/external_artifact_registry.json` unless the owner grants
  a new explicit exception.
- No pushed history was rewritten to remove these assets.

This decision changes no candidate status: `EDGE_STATUS=UNVERIFIED`,
Sprint 1=`INSUFFICIENT_EVIDENCE`, `OOS=NOT_RUN`.

## MT5 built-in agent access constraint — 2026-12-12

The owner states that the MT5 built-in agent can access only under the MT5
terminal. Prompts for that agent must be self-contained and use paths relative
to the selected terminal's data directory. Do not require repository access,
Copilot session-state access, or access to another terminal's files. Confirm
the selected terminal data directory before resolving the Expert and preset;
report missing files rather than substituting or downloading them.

This records an access constraint only. It does not reopen the consumed run
budget, resolve Sprint 1 evidence gaps, or authorize a new tester run. The
current state remains `EDGE_STATUS=UNVERIFIED`, Sprint 1 readiness
`INSUFFICIENT_EVIDENCE`, `OOS=NOT_RUN`, and `new_backtests_authorized=0`.

## Terminal-agent reconciliation handoff — 2026-12-12

The terminal agent saved its additive offline report at
`C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/9BB124B7D418C7FB69DF2865535BA9BF/MQL5/Files/EdgeLab_Agent_Handoff/20261212/OR4H_OFFLINE_RECONCILIATION_20261212.md`.
This session independently measured its size (15,738 bytes) and SHA-256
`1811ca9049595b0ad05c80d18b1734cd37a35d89ceaaceb5875a940d3b0999b2`,
matching the handoff. Report integrity is verified; its underlying evidence
checks were reported by the terminal agent, not independently repeated here.

The report retracts the missing-baseline-manifest claim and missing-native-run-ID
standalone blocker. It reconciles 52 manifest members versus 54 directory files
as including the manifest and checksum index. It reports the $42.09 control
cash difference as $28.64 financing plus $13.45 from two lot-step differences.
V4-only risk-budget/specification evidence and its invalid-run disposition
remain scoped to V4; they do not certify the four-arm control. Shared agent-log
lineage and byte-identical trace audits do not constitute independent parity.

Original adapter/schema, equity path/outcome policy, supplier-to-research
lineage, historical financing, and per-run tester configuration remain
unresolved or unavailable as specified in that report. Previously documented
execution-cost, data/clock and exposure/partition requirements also remain in
force; this handoff is not an exhaustive replacement gate checklist.
No new run is recommended or authorized. `EDGE_STATUS=UNVERIFIED`, Sprint 1
`INSUFFICIENT_EVIDENCE`, `OOS=NOT_RUN`, and `new_backtests_authorized=0` remain
unchanged. Only documentation was updated; no tester or evidence code ran.

## Current owner scope and reconciliation — 2026-12-13

The [owner sign-off](OR4H_OWNER_SIGNOFF_20261213.md) records the owner's
current approval of the pinned repaired research identity and narrows the
current target to **VTMarkets-Demo research only**. Standard STP live is not
approved; older live-target declarations are historical. No demo/live order
authority follows. The owner confirms both existing December 13 diagnostics
for research reconciliation; prior written/logged approval records are not
available, and this confirmation does not create them retrospectively.

Original adapter/schema/conversion receipt and original end-of-test policy
are owner-declared unavailable; equity series is unavailable unless explicitly
attached in the artifact bundle. Missing mapping artifacts must not be
inferred or reconstructed. The owner adoption closes current identity-adoption
approval, not supplier equivalence or historical provenance gaps.

Readiness remains INSUFFICIENT_EVIDENCE; edge status UNVERIFIED; OOS NOT_RUN;
production verdict NOT_ISSUED; new launches authorized zero. See the
[updated offline review](OR4H_OFFLINE_READINESS_REVIEW_20261213.md).
Next task: inspect preserved raw-log evidence for final close-out and applied
leverage and prepare a prospective demo-research evidence contract. No new
collection or replay is authorized by this documentation update.
