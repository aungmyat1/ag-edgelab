# Crypto backtesting implementation roadmap

Updated: 2026-12-09 (Asia/Rangoon). Status: IN_PROGRESS.

This is the implementation checklist for the research-only crypto backtesting
extension. It supplements README.md, ARCHITECTURE.md and the existing funnel
roadmap; it grants no acquisition, dataset-admission, OOS or execution authority.
The live checkpoint is [CRYPTO_BACKTEST_PROJECT_STATUS.md](CRYPTO_BACKTEST_PROJECT_STATUS.md).

## Recommended architecture

Optional hosted research connection: [BacktestLoop checkpoint](BACKTESTLOOP_INTEGRATION.md).
Metadata/result access is configured read-only; job execution and evidence admission
remain pending. This does not change the work-package order below.

Admitted market evidence -> EdgeLab versioned strategy/funnel -> thin simulation
adapter -> canonical candidate/fill/outcome records -> EdgeLab diagnostics ->
promotion gate -> immutable freeze -> separately authorized verification.

Use Backtesting.py first where semantics fit, vectorbt for DEVELOPMENT throughput,
Freqtrade for crypto diagnostics, and LEAN for independent reproduction. External
engines produce evidence; only the existing production verifier issues verdicts.
Keep engines optional and isolated. Do not replace the authority core or revive
the excluded execution-capable Nautilus integration.

## P0 / WP-F0: baseline and reuse inventory

- [x] Read project entry points, branching policy and applicable governance.
- [x] Record branch, committed baseline and initial worktree state in live status.
- [x] Inspect acquisition registration, operational runner and existing replay.
- [x] Record adapter capability gaps and recommendations in the status document.
- [x] Prepare [offline adapter capability and accounting review](CRYPTO_SIMULATION_ADAPTER_REVIEW.md).
- [x] Complete full-suite baseline: 1785 passed, 23 skipped, exit 0 (1808 collected).
- [ ] Select a complete versioned strategy specification before candidate work.
- [ ] Consult candidate ledger and OOS log before defining/evaluating a candidate.

Exit: reviewed reuse/gap inventory; no invented strategy semantics. Inventory work
does not select a candidate or expose market observations.

## P1: acquisition registration and connectivity

- [x] Locate existing tested scope/implementation identity proposal.
- [ ] Exact acquisition scope receives an actual Owner ruling reference.
- [ ] Actual implementation bundle receives its separate technical review.
- [ ] Append approved records to a separately activated acquisition catalog;
      preserve the proposal and existing authority history.
- [ ] Migrate the pipeline runner to the reviewed catalog and guarded capture API.
- [ ] Run the existing bounded pipeline fixture after both approvals and wiring.
- [ ] Validate pagination, timestamp units, duplicates, gaps and raw-byte hashes.
- [ ] Replay cache with zero HTTP and identical normalized evidence identities.
- [ ] Record exposure as pipeline validation; retain no automatic research role.

Exit: captured pipeline evidence, reproducible offline, still not admitted research
evidence. Empty funding records do not establish funding schedule completeness.

Dependency: docs/governance/rulings/PROPOSED_WP21_ACQUISITION_REGISTRATION.md.
Missing scope approval blocks retrieval only; independent offline work continues.

## P2: dataset admission and simulation contract / WP-F1-F3

- [ ] Prepare a separate research admission package; pipeline approval is insufficient.
- [ ] Declare instruments, source, exact intervals and protected partitions before research.
- [ ] Pin raw/derived bytes, UTC conventions, gaps, duplicates and causal resampling.
- [ ] Establish contemporaneous fee/funding evidence and explicit spread/slippage assumptions.
- [ ] Specify signal availability, earliest entry, expiry and unfilled-order behavior.
- [ ] Specify stop/target collision, partial exits, break-even and gap behavior.
- [ ] Specify precision, quantity, margin/liquidation limitations and portfolio overlap.
- [ ] Specify open-at-end accounting and any forced-close policy separately.
- [ ] Define run/candidate/event identities and per-fill accounting using existing contracts.
- [ ] Document unavailable counterfactual outcomes; never invent rejected trades.

Exit: admitted DEVELOPMENT dataset plus reviewed deterministic simulation contract.
Unknown cost evidence remains NOT_ESTIMABLE. Synthetic fixtures validate mechanics only.

## P3: Backtesting.py adapter / WP-F5

- [ ] Assess a pinned package version against the P2 contract in an isolated environment.
- [ ] Add optional dependency/environment pin after compatibility review.
- [ ] Implement thin adapter and explicit unsupported-capability errors.
- [ ] Preserve all candidates, including reject/expiry/no-fill terminals.
- [ ] Bind strategy/dataset/engine/code/configuration/cost identities to results.
- [ ] Export individual fills and outcomes linked to canonical candidates.
- [ ] Verify hand-calculated long/short, partial exits, funding and fee cases.
- [ ] Verify no future-bar access, collision handling, gaps and repeatability.

Exit: supported fixtures reproduce expected records and stable evidence hashes.
Do not infer engine suitability from installation success. If semantics cannot be
represented faithfully, report the mismatch before selecting a replacement.

## P4: end-to-end report, comparison and freeze / WP-F4,F6-F9

- [ ] Run one preregistered strategy on admitted DEVELOPMENT evidence.
- [ ] Reconcile phase/rule input/pass/fail/route/terminal populations.
- [ ] Compute gross/net expectancy R, PF, DD, sample and cost breakdowns.
- [ ] Trace every metric to canonical evidence; label unavailable values explicitly.
- [ ] Record parent/child versions, rejected trials and declared search budget.
- [ ] Reuse existing optimizer and freeze contracts; do not duplicate them.
- [ ] Freeze only when the applicable promotion policy passes.
- [ ] Validate handoff without opening OOS or sealed evidence.

Exit: reproducible BTCUSDT DEVELOPMENT report and, if earned, immutable freeze.
Good development performance alone does not change edge_status to EDGE_VERIFIED.

## P5: vectorbt acceleration / WP-F10

- [ ] Measure a repeatable DEVELOPMENT throughput bottleneck first.
- [ ] Implement only supported rule/parameter neighborhoods and preserve trial ledger.
- [ ] Reconcile selected cases with reference semantics before accepting acceleration.
- [ ] Demonstrate improved throughput without changing evidence populations or rules.

## P6: Freqtrade diagnostics / WP-F11

- [ ] Pin isolated research environment; translate the same explicit strategy spec.
- [ ] Convert admitted data with provenance and closed-bar semantics preserved.
- [ ] Run lookahead/recursive diagnostics and import detailed backtest records.
- [ ] Reconcile timing, entries, exits, quantities and costs before aggregate metrics.
- [ ] Classify differences; account for default no-slippage fill assumptions.

Exit: traceable diagnostic report; no broker credentials or trading commands.
Preserve WP-F10-before-F11 order unless a reviewed mission changes priority.

## P7: independent parity / WP-F12

- [ ] Select approved genuinely independent engine identities for frozen survivors.
- [ ] Implement frozen rules independently in LEAN and pin environment/data conversion.
- [ ] Preregister trade-matching rules and numeric tolerances before comparison.
- [ ] Reconcile independent records; keep discrepancies and insufficient evidence visible.
- [ ] Route only authorized evidence through existing verification policy.

## Delivery and maintenance

Keep each integration reviewable, normally below the CONTRIBUTING.md source delta
target. Use existing branch policy; do not create branches without checking lane limits.
Run focused behavioral tests and the full suite after integration steps. Stop on an
unexpected test-count drop or protected-evidence/frozen-byte violation. Record only
actual test results, never copied historical counts as current validation.

At every completed work package update the checklist and live status with baseline,
files changed, validation command/results, remaining blockers and next action.
The console status command refreshes repository observations on each invocation;
the Markdown checkpoint is manually maintained and dated, not a background service.

```powershell
.venv/Scripts/python.exe -X utf8 scripts/crypto_backtest_status.py
.venv/Scripts/python.exe -X utf8 scripts/crypto_backtest_status.py --json
```

No OOS evaluation, data download, commit, merge or publication is implied by checking
off planning tasks. Research candidate identity and exact contract must be committed
before dataset evaluation as required by CONTRIBUTING.md.
