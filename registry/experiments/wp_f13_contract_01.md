# WP-F13-CONTRACT-01 — BTCUSD Sweep-Retest Strategy Contract (Frozen)

**Status:** FROZEN — owner-approved 2026-12-26 (spec_sha256 `26daffd5...`)
**Date:** 2026-12-26
**Branch:** `chore/mt5-research-artifacts`
**Market authority:** VT Markets Demo (login 1144985) · **Instrument:** BTCUSD CFD
**Timeframes:** H4 (direction) · H1 (liquidity) · M15 (sweep confirm) · M5 (entry)
**Research only:** No live/demo orders, no automatic execution, no Strategy
Tester run until separately authorized.

---

## 1. Strategy identity

- **ID:** `ST_LIQUIDITY_SWEEP_RETEST_V1` (BTC sweep retest v2 — existing ledger identity)
- **Version:** `v1.0.0-contract`
- **Spec hash:** [TO BE COMPUTED ON FREEZE — see §9]
- **Parent:** candidate ledger `ST_LIQUIDITY_SWEEP_RETEST_V1` (INSUFFICIENT_EVIDENCE)

## 2. Timeframe roles (per owner/checker recommendation)

| Timeframe | Role |
|---|---|
| **H4** | Main trading direction (trend + market structure) |
| **H1** | Liquidity location (zones, prev H/L, supply/demand) |
| **M15** | Sweep detection + structure confirmation |
| **M5** | Entry confirmation + execution |

## 3. Six-phase rules (frozen)

### CONTEXT (H4)
- Direction = H4 last confirmed swing / EMA(50) H4 alignment.
- Long only if H4 bullish; short only if H4 bearish.
- No trade in H4 range/ambiguous structure (no clear swing).

### LOCATION (H1)
- Liquidity pool = H1 session high/low, equal highs/lows, or supply/demand zone.
- Level + source fixed BEFORE the sweep (thesis records level, source, time).
- Price must be within 0.5 × ATR14(H1) of the pool.

### TRIGGER (M15)
- Sweep: M15 wick beyond the H1 pool, close back inside (reclaim).
- A bar sweeping both sides = AMBIGUOUS_DUAL_SWEEP → no trade.
- Sweep is an ALERT, not an entry.

### RISK (M15/M5)
- Stop: beyond the sweep extreme + spread buffer.
- RR: target ≥ 1.5R (research floor); spread-to-SL ≤ 15% (hard reject).
- Max risk per trade: defined by the contract (NOT the 0.50% manual profile).

### EXECUTION (M5)
- Confirmation: M5 CHOCH (close beyond the most recent opposite internal swing
  that existed at the sweep close — pivot frozen at that close).
- Entry: MARKET at M5 CHOCH close, or LIMIT at the retest (broken swing / FVG
  midpoint), expiry ≤ 3 M5 bars.
- Missed entry (price moved beyond limit window) → recorded as MISSED, not dropped.

### OUTCOME (M5)
- TP1 = opposite pool / nearest unswept liquidity (50% close), BE, TP2 = runner.
- SL = sweep extreme + spread.
- Timeout: no retest within 3 M5 bars → invalidate.
- Record: TP1/TP2/BE/trailing/stop/timeout + MFE/MAE + net R.

## 4. Event accounting (funnel completeness — per owner/checker "yes to both")

Every setup is recorded, including non-trades:

| Event | Recorded? |
|---|---|
| Initial opportunity (sweep candidate) | ✅ |
| Trigger (sweep detected) | ✅ |
| Confirmation (M15 structure) | ✅ |
| Risk (RR accepted/rejected) | ✅ |
| Execution (M5 entry filled/missed) | ✅ |
| Management (BE/trailing activated) | ✅ |
| Outcome (TP/SL/timeout) | ✅ |
| **Rejected setups (never become trades)** | ✅ — REQUIRED |

Funnel conversion rates computed from these counts (denominators explicit).

## 5. Costs (to be frozen in WP-F13-DATA-01)

- Spread: live ~1700 pts observed; historical model TBD.
- Commission: TBD (VT Markets spec).
- Swap/financing: TBD (CFD overnight).
- Slippage: TBD (tester model).
- Stop-gap/intrabar ordering: TBD (tester "every tick" model).

## 6. Sample & statistics

- Minimum 300 target-reach events (research floor).
- Wilson 95% CI on funnel rates.
- Block-bootstrap for correlated trades (BTC signals cluster).
- Regime breakdown: TRENDING / RANGING / COMPRESSION / EXPANSION / TRANSITION.

## 7. Anti-overfit

- Rules frozen BEFORE any backtest; no tuning on results.
- Management change = new strategy identity (never overwrite).
- Search budget declared per experiment.
- No OOS/holdout access until WP-F13-VERIFY-01.

## 8. Governance

- Owner approval required to freeze this contract.
- Maker/Checker assigned before any implementation.
- No orders, no auto-execution, no live promotion.

## 9. Freeze procedure

On owner approval:
1. Compute SHA-256 of this document → record as `spec_hash`.
2. Register in `edge_registry.db` `strategy_versions` (4-part JSON).
3. Any rule change → new version + new hash (immutable).

---

**This contract is DRAFT. It does not authorize any backtest, EA
implementation, or data download until the owner approves the freeze and a
separate run instruction is issued.**