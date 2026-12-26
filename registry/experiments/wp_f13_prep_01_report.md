# WP-F13-PREP-01 — Funnel Backtest Readiness Audit

**Status:** COMPLETE (audit-only; no backtest, no data download, no migration)
**Date:** 2026-12-26
**Branch:** `chore/mt5-research-artifacts`
**Baseline:** `3aea47f` (HEAD at audit time)
**Maker:** Aung Myat · **Checker:** MetaTrader Assistant (independent)
**Scope:** Read-only inspection of funnel engine, contracts, tests, data
authority, and RASP/registry dependencies. No DB migration, downloads,
backtests, optimization, OOS or holdout access. No promotion/merge/push
without separate authorization.

---

## 1. Final status

```
STATUS = READY_FOR_CONTRACT (with blockers documented)
```

The funnel engine foundation is real and tested; the blockers are data
authority (WP-F13-DATA-01) and the frozen strategy contract (WP-F13-CONTRACT-01),
not engine capability.

## 2. What exists and works

### Funnel engine (canonical, per `config/governance/canonical_subsystems.json`)
| Component | File | Status |
|---|---|---|
| Funnel runner | `src/ag_edgelab/funnels/runner.py` | ✅ `FunnelRunner.evaluate_stage` (ALL/ANY/SEQUENCE modes) |
| Funnel rules | `src/ag_edgelab/funnels/base.py` | ✅ `FunnelRule` protocol |
| Engine protocol | `src/ag_edgelab/engines/base.py` | ✅ `BacktestEngine` (simulates fills, never qualifies) |
| Three-funnel analyzer | `src/ag_edgelab/analytics/diagnostic.py` | ✅ `analyze_three_funnel`, `TargetReachability`, `ExitPolicyDiagnostic` |
| Wilson stats | `src/ag_edgelab/analytics/funnel.py` | ✅ `wilson_interval` (single impl) |
| Strategy manifest | `src/ag_edgelab/contracts/strategy.py` | ✅ `StrategyManifest` (source_sha256, funnel_stages) |
| Trade/exit contracts | `src/ag_edgelab/contracts/trade.py` | ✅ `ExecutionResult`, `ExitReason` (STOP/TARGETS_COMPLETE/DATA_END) |
| Funnel stage contracts | `src/ag_edgelab/contracts/funnel.py` | ✅ `FunnelStage` (CONTEXT/LOCATION/TRIGGER/GEOMETRY/EXECUTION) |

### Tests (verified this audit)
| Suite | Result |
|---|---|
| `test_three_funnel_diagnostic.py` | ✅ 7/7 (flow, TP reachability, stage diagnostics, fail-closed) |
| `test_funnel_runner.py` | ✅ 1/1 |
| `test_funnel_analytics.py` | ✅ 1/1 |
| `registry/tests` (RASP + registry) | ✅ 46/46 |
| **Total verified** | **55/55** |

> Note: `test_stv2_funnel_stages.py` and `test_funnel_optimizer_v1.py` fail to
> COLLECT due to `tests` not being importable as a package (`No module named
> 'tests.stv2_funnel_fixtures'`) — an environment/packaging issue, not a code
> defect. Requires `tests/__init__.py` or PYTHONPATH setup.

## 3. What's missing (gaps to close in WP-F13-ENGINE-01)

1. **Real-strategy candidate generator** — `FunnelRunner` evaluates rules but
   there is no BTC sweep-retest event generator producing candidates from bars.
2. **Deterministic multi-exit R accounting** — `ExecutionResult` exists but no
   runner computes TP1/TP2/BE/trailing net-R with intrabar ordering.
3. **No-trade event ledger** — rejected/missed/unfilled events not recorded.
4. **Chronological replay with no-lookahead** — data layer has fail-closed
   guards; the strategy runner isn't wired to them.
5. **Cached feature computation** — no feature cache for repeated experiments.

## 4. Blockers (unchanged from WP-F13-AUDIT)

| Blocker | Severity | Status |
|---|---|---|
| **BTC data authority** — no real provenance-backed BTCUSDT dataset (Bybit/Binance adapters fail missing-bar + checksum contracts) | P0 | BLOCKED → WP-F13-DATA-01 |
| **Strategy contract not frozen** — `ST_LIQUIDITY_SWEEP_RETEST_V1` hash not frozen, rules not fully specified | P0 | BLOCKED → WP-F13-CONTRACT-01 |
| **Friction authority** — no repo-level BTC perp cost authority (fees/funding/spread/slippage) | P1 | BLOCKED → WP-F13-DATA-01 |
| **RASP dependency** — WP-RASP-FIX-02A rework pushed (`3aea47f`); 46/46 tests pass; independent review pending | P1 | NOT a blocker for engine prep (engine doesn't depend on RASP) |

## 5. Dependencies

```
WP-F13-CONTRACT-01 (freeze rules)
        ↓
WP-F13-DATA-01 (data authority + partitions)
        ↓
WP-F13-ENGINE-01 (candidate gen + multi-exit + no-lookahead)
        ↓
WP-F13-DEV-01 (authorized DEVELOPMENT run)
        ↓
WP-F13-VERIFY-01 (independent verification)
```

RASP/registry eligibility is a **consumer** of verification output, not a
prerequisite for engine preparation.

## 6. Recommended next action

Proceed to **WP-F13-CONTRACT-01** (freeze the BTC sweep-retest strategy rules)
and **WP-F13-DATA-01** (build real BTC data authority) in parallel — both are
prerequisites for the engine's candidate generator and cost model. The engine
itself (WP-F13-ENGINE-01) can be scaffolded against the existing contracts
without waiting for data.

## 7. Completion record

```
STATUS = READY_FOR_CONTRACT
BASE_SHA = 3aea47f
FINAL_SHA = UNCHANGED
WORKTREE_CHANGED = NO
BACKTEST_EXECUTED = NO
DATA_DOWNLOADED = NO
OOS_ACCESSED = NO
SEALED_HOLDOUT_ACCESSED = NO
TRADING_ACTIONS = NONE
EXECUTION_CAPABILITY_ADDED = NO
MAKER = Aung Myat
CHECKER = MetaTrader Assistant
CHECKER_INDEPENDENT = YES
```