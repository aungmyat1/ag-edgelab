# WP-F13 — Sequential Three-Funnel Target-Capability Backtest (Mission)

**Status:** DRAFT — requires owner approval before any execution
**Date:** 2026-12-26 · **Branch:** chore/mt5-research-artifacts
**Scope:** Research/backtest only. No live trading, demo orders, exchange orders,
or MT5 order execution. No modification of sealed holdouts, historical verdicts,
or quarantined records. No automatic promotion.

---

## 1. Objective

Establish the first **evidence-gated** strategy candidate inside ag-edgelab by
measuring a single strategy through the canonical three-funnel analyzer
(`TRIGGER` → `CONFIRMATION` → `OUTCOME`) with four sequential acceptance targets,
computed on **out-of-sample data after realistic trading costs**.

The percentages below are **research acceptance targets**, not assumed results
or guaranteed probabilities. Each is a measured rate on a declared population
with recorded denominators; rejected candidates never disappear from the ledger.

| Funnel | Target | Definition (measured, OOS, after costs) |
|---|---|---|
| Trigger | ≥ 80% | Eligible trigger events that reach the predefined price objective before invalidation or horizon |
| Confirmation | ≥ 60% | Confirmed setups that reach the predefined target before invalidation |
| Management (OUTCOME) | ≥ 60% | Filled trades that reach the management activation level (e.g. +1R) |
| Final TP | ≥ 50% | Filled trades that finish as net-positive TP wins under the exit policy |

> Reaching +1R ≠ closing profitable. The 60% management rate and the 50% final
> win rate are separate measurements with separate denominators.

## 2. Governance

- Read `AGENTS.md` and all applicable repository governance first.
- Establish the exact base commit and working-tree state before starting.
- Assign a named **Maker** and independent **Checker**.
- Obtain **owner approval** before execution (this document is the approval gate).
- Research/backtest only — no order execution anywhere.
- Do not modify existing sealed holdouts, historical verdicts, or quarantined records.
- Do not automatically promote candidates.

## 3. First strategy decision (from the Phase B review)

**Recommendation: FX-first for the engineering prototype.**

Rationale (from the repository audit):
- FX multi-year historical data authority is **established** in ag-edgelab
  (`data/raw/fx_histdata`, pinned HISTDATA M1 2017).
- Real crypto data authority is **insufficient** — `ST_LIQUIDITY_SWEEP_RETEST_V1`
  is `INSUFFICIENT_EVIDENCE`; the synthetic BTCUSDT fixture is explicitly
  non-authoritative (constant volume). Crypto data qualification is a **separate
  work package** (WP-CRYPTO-DATA) and must not block the first prototype.
- The 2017 OOS windows are already consumed for other candidates; the 2017
  sealed holdout remains closed. The prototype must use **unconsumed** data.

**First strategy candidate (FX):** a clearly specified trigger → confirmation →
management strategy on an FX pair with established data authority. The exact
strategy is chosen by the owner from the candidate ledger's FX lanes
(e.g. FX Asian sweep / FX cycle2 breakout / FX trend pullback), frozen before
any measurement.

## 4. Work packages

### WP-A — Audit existing funnel implementation
- Verify `src/ag_edgelab/analytics/funnel.py` + `diagnostic.py` +
  `contracts/diagnostic.py` (canonical per `config/governance/canonical_subsystems.json`).
- Confirm Wilson statistics single implementation, StageExcursionObservation
  policy, and the no-EDGE_VERIFIED authority bound.
- Identify reusable components; do not build a second analyzer.

### WP-B — One complete strategy vertical slice
- Implement trigger → confirmation → management on ONE explicitly specified strategy.
- Freeze the strategy specification (entry, confirmation, invalidation, SL, TP,
  exit, risk) and record the specification SHA-256 before any measurement.
- No tuning using holdout results.

### WP-C — DEVELOPMENT backtests
- Measure the four targets and economic results (trade count, net expectancy R,
  PF, win rate, max DD, avg holding time, consecutive losses, cost impact).
- Keep all variants and rejected candidates in the ledger.
- Record denominators separately per funnel.

### WP-D — Independent review (Checker)
- Verify calculations, lookahead protection, closed-candle evaluation only,
  outcome accounting, transaction-cost assumptions, and sample sufficiency.
- Reproduce results independently.

### WP-E — Freeze survivors
- Only then consider authorized unseen verification.
- No demo or live trading authority is added by this mission.

## 5. Acceptance outputs

1. Backtest report (per funnel + combined)
2. Regime-performance report (TRENDING / RANGING / COMPRESSION / EXPANSION / TRANSITION)
3. Dataset manifest (SHA-256, provenance, gaps, fees/spread/slippage assumptions)
4. Frozen strategy specification (hash)
5. Reproduction evidence (Checker)
6. Verdict: PASS / REWORK_REQUIRED / BLOCKED / FAIL

A passing research result does **not** automatically grant RASP eligibility,
demo authorization, or live trading permission.

## 6. Anti-overfit controls

- Percentages are versioned configuration, not automatic optimization objectives.
- Every experiment declares a search budget; immutable parent/child identity;
  complete experiment history.
- A management change creates a new strategy/funnel identity — it never
  overwrites the original strategy.
- No post-hoc rule edits after OOS/holdout opens.

## 7. Open decision for owner

1. **First FX strategy** (from candidate ledger FX lanes) — owner picks.
2. **First FX pair + timeframe** — owner picks (data authority must cover it).
3. **Maker / Checker names** — owner assigns.
4. **Crypto data qualification** (WP-CRYPTO-DATA) — separate mission, not blocked here.