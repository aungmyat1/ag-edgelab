# WP-F13-AUDIT — BTC Three-Funnel Backtest Preflight

**Mission ID:** WP-F13-AUDIT
**Project:** AG EdgeLab
**Repository:** `aungmyat1/ag-edgelab`
**Target branch:** `main` (read-only baseline)
**Candidate:** `ST_LIQUIDITY_SWEEP_RETEST_V1` / BTC Sweep Retest V2
**Market:** BTC crypto
**Proposed instrument:** BTCUSDT
**Status:** PROPOSED — OWNER AUTHORIZATION REQUIRED
**Mission class:** READ-ONLY AUDIT / RESEARCH PREPARATION

---

## 1. Objective

Audit existing BTC strategy definitions, historical crypto data, data provenance,
canonical funnel contracts, backtest capabilities and governance restrictions.

Prepare a technically complete implementation and backtest plan for a sequential
three-funnel research process:

- Funnel 1: Trigger target-reach objective — 80%.
- Funnel 2: Confirmation target-reach objective — 60%.
- Funnel 3: Management activation objective — 60%; final net win-rate objective — 50%.

These percentages are research targets, not guaranteed outcomes or permission to
tune until they pass.

The mission must determine whether the existing BTC strategy and available data
can support these measurements honestly and reproducibly.

## 2. Roles

- **Owner:** User — final scope, strategy and execution authorization.
- **Maker:** [Owner to assign named implementation agent].
- **Independent Checker:** [Owner to assign a separate named reviewer].
- Maker and Checker must not be the same agent.
- Checker must independently inspect the evidence and verify the Maker's conclusions.

No role assignment is implied by this draft.

## 3. Required reading and governance

Read, in order:

1. `AGENTS.md`
2. `README.md`
3. `docs/PROJECT_CHARTER.md`
4. `docs/ARCHITECTURE.md`
5. `docs/FUNNEL_MODEL.md`
6. `docs/FUNNEL_DEVELOPMENT_AND_EDGE_VERIFICATION_ROADMAP.md`
7. `docs/AGENT_IMPLEMENTATION_GUIDE.md`
8. `docs/governance/BRANCHING_POLICY_V1.md`
9. `config/governance/candidate_ledger.json`
10. `config/governance/oos_access_log.json`
11. `config/governance/data_authority_gap.json`
12. `config/governance/friction_authority_gap.json`
13. `config/governance/candidate_contamination_registry.json`
14. `config/governance/canonical_subsystems.json`
15. Relevant crypto data adapter reviews, candidate contracts and existing tests.

If code and governance documentation disagree, stop and report the conflict.

## 4. Audit scope

### A. BTC strategy identity
Inspect:

- Existing BTC Sweep Retest V1/V2 definitions and archived evidence.
- Exact trigger conditions.
- Confirmation conditions.
- Context and location requirements.
- Entry conditions and invalidation.
- Stop-loss definition.
- Target definitions.
- Trade-management rules.
- Timeframes, symbol conventions and market-specific bindings.
- Strategy hash, version and parent/child lineage.
- Whether the existing candidate can be reproduced from source.

Do not infer missing trading rules from strategy names or comments.
Report every missing or ambiguous rule.

### B. Existing crypto historical data
Inspect the existing Bybit and Binance acquisition implementations and their
archived review records.

Check:

- Exchange and market type: spot or perpetual.
- Instrument identity and contract conventions.
- OHLCV timeframe coverage.
- UTC bar-open timestamp convention.
- Coverage start/end.
- Expected versus actual candle counts.
- Missing-bar and duplicate-candle handling.
- Raw source archive availability.
- Raw archive SHA-256.
- Derived dataset SHA-256.
- Immutable dataset manifest.
- Funding history for perpetual contracts.
- Fee, spread, slippage and funding assumptions.
- Source retrieval dates and endpoint provenance.

Do not silently deduplicate data or fill missing bars.
Do not treat synthetic data as real BTC market evidence.

### C. Data authority
Compare available data against the existing `data_authority_gap.json` and crypto
adapter contract.

Report whether the dataset satisfies:

1. Real public exchange data.
2. Raw-byte checksums before derivation.
3. Immutable source and dataset manifests.
4. Complete 24/7 bar-grid validation.
5. Explicit duplicate rejection.
6. Deterministic acquisition and pagination.
7. Real funding history for perpetual economics.
8. Explicit market and timestamp conventions.
9. Development/OOS/holdout partition controls.
10. Provenance and reproducibility.

If any requirement fails, mark the data authority BLOCKED or INSUFFICIENT.

### D. Existing funnel analyzer
Audit and reuse the canonical implementation:

- `src/ag_edgelab/analytics/funnel.py`
- `src/ag_edgelab/analytics/diagnostic.py`
- `src/ag_edgelab/contracts/diagnostic.py`

Inspect:

- Trigger target-reach observations.
- Confirmation target-reach observations.
- Frozen observation-policy semantics.
- MFE/MAE calculations.
- Exit-policy diagnostics.
- Wilson confidence intervals.
- Sample-size handling.
- Candidate identity and event accounting.
- Multi-exit trade-management calculations.
- Chronological processing and lookahead protections.

Identify the smallest implementation gap between existing capabilities and the
requested three-funnel BTC workflow.
Do not create a parallel analyzer.

### E. Governance and data partitions
Inspect candidate ledger, contamination registry and OOS access log.

Determine:

- Whether the BTC candidate has a frozen identity.
- Whether any existing BTC data is eligible for DEVELOPMENT.
- Whether candidate or dataset exposure is known.
- Whether any windows have been consumed.
- Whether any partitions are sealed or restricted.
- Whether a proposed experiment would contaminate future verification.

Do not open OOS or sealed holdout data.

## 5. Prohibited actions

This mission is strictly read-only. The following are prohibited:

- Backtest execution.
- Strategy Tester execution.
- Historical replay.
- Parameter optimization or tuning.
- Strategy rule modifications.
- Candidate promotion or freeze.
- OOS access.
- Sealed holdout access.
- Market-data acquisition or downloads.
- External network data collection.
- Broker or exchange connections.
- Order creation or modification.
- Demo or live trading.
- Changes to governance records.
- Changes to candidate verdicts.
- Merging, pushing or deleting branches.

Do not create an implementation branch or modify repository files under this
audit mission.

## 6. Required deliverables

Produce an audit report containing:

1. Repository baseline and commit SHA.
2. Maker/Checker identity and audit scope.
3. BTC strategy source inventory and exact rule status.
4. Existing BTC candidate verdict and lineage.
5. Historical data inventory and provenance findings.
6. Bybit and Binance adapter contract comparison.
7. Crypto data authority gap assessment.
8. Funding and execution-cost authority assessment.
9. Existing three-funnel analyzer capability matrix.
10. Missing implementation contracts.
11. Data partition and contamination assessment.
12. Blockers ranked by severity.
13. Recommended implementation sequence.
14. Proposed acceptance tests.
15. Proposed future backtest mission and separate authorization requirements.

Every finding must include a file path, source reference, commit or hash where
available.

## 7. Future backtest design requirements

The audit must prepare, but not execute, the following experiment contracts.

### Funnel 1 — Trigger
Requested target: at least 80% target reach.

Define:

- Trigger event population.
- Trigger event timestamp.
- Price anchor.
- Risk-unit calculation.
- Target-R.
- Stop/invalidation boundary.
- Observation horizon.
- Simultaneous target/stop handling.
- MFE and MAE.
- Confidence interval and minimum sample.

### Funnel 2 — Confirmation
Requested target: at least 60% target reach.

Define:

- Confirmed-event population.
- Confirmation event timestamp.
- Entry anchor.
- Confirmation delay.
- Target and invalidation conventions.
- Entry deterioration.
- Target reach before invalidation.
- Comparable baseline and uplift methodology.

### Funnel 3 — Management
Requested targets:

- At least 60% management activation.
- At least 50% final net win rate.

Define and compare:

- Initial SL.
- Break-even activation.
- Partial TP rules.
- Trailing stop.
- Final TP.
- Time-based exit.
- Stop gaps and intrabar ordering.
- Fees, spread, slippage and funding.
- Net realized R and drawdown.

The audit must identify any missing thresholds and ask the Owner to approve them
before a future backtest.

### Required final measurements

Report:

- Candidate input/pass/fail counts.
- Target reach rate and confidence interval.
- Funnel conversion rate.
- MFE/MAE.
- Final net win rate.
- Expectancy in R.
- Profit factor.
- Maximum drawdown.
- Average win/loss.
- Sample size and temporal/regime stability.
- Cost sensitivity.
- All rejected candidates and failure reasons.

## 8. Acceptance criteria

Audit passes only if:

- Repository baseline is identified and reproducible.
- Existing candidate status is reconciled with the authoritative ledger.
- Existing BTC data sources and adapter failures are documented.
- No synthetic data is misrepresented as edge evidence.
- Existing analyzer capabilities and missing functionality are demonstrated from source/tests.
- Data and OOS authority restrictions are preserved.
- All missing strategy semantics are listed.
- A separate, executable backtest contract is proposed.
- Independent Checker agrees with the findings or documents disagreements.

## 9. Required completion record

Report:

```
STATUS = PASS | BLOCKED | FAIL
BASE_SHA = ...
FINAL_SHA = UNCHANGED
WORKTREE_CHANGED = NO
BACKTEST_EXECUTED = NO
STRATEGY_TESTER_EXECUTED = NO
DATA_DOWNLOADED = NO
OOS_ACCESSED = NO
SEALED_HOLDOUT_ACCESSED = NO
TRADING_ACTIONS = NONE
EXECUTION_CAPABILITY_ADDED = NO
MAKER = ...
CHECKER = ...
CHECKER_INDEPENDENT = YES/NO
```

## 10. Authorization boundary

This mission authorizes no backtest.

After audit completion, a new mission must be prepared for the implementation and
DEVELOPMENT backtest phase. That new mission must specify:

- Owner-approved strategy identity.
- Approved dataset and data hashes.
- DEVELOPMENT partition.
- Frozen trigger, confirmation and management contracts.
- Approved 80% / 60% / 60% / 50% measurement definitions.
- Friction methodology.
- Experiment/search budget.
- Sample and stopping rules.
- Maker and independent Checker.
- Explicit owner authorization and separate run instruction.

No backtest may begin until that separate authorization is recorded.

---

## Recommended implementation order (after audit)

| Order | Work package | Completion condition |
|---|---|---|
| 1 | WP-F13-AUDIT | Strategy, data and code audit independently checked |
| 2 | WP-F13-DATA | Real BTC dataset passes crypto data authority |
| 3 | WP-F13-CONTRACT | Trigger, confirmation and management contracts frozen |
| 4 | WP-F13-ENGINE | Canonical funnel analyzer integrated with real strategy runner |
| 5 | WP-F13-DEV | Explicitly authorized DEVELOPMENT backtest |
| 6 | WP-F13-VERIFY | Frozen survivor considered for separately authorized verification |

Do not let the strategy implementation begin before the data and rule contracts
are resolved.