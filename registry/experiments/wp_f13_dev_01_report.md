# WP-F13-DEV-01 — BTCUSD Sweep-Retest DEVELOPMENT Backtest Report

**Status:** COMPLETE — INSUFFICIENT EVIDENCE (1 trade, below 300-event minimum)
**Date:** 2026-12-26 · **Tester:** VT Markets Demo build 6410
**EA:** `P1144985_SweepRetest.ex5` (ST_LIQUIDITY_SWEEP_RETEST_V1 implementation)
**Symbol/TF:** BTCUSD M5 · **Model:** Every tick based on real ticks
**Window:** 2025-01-02 → 2025-10-01 (DEVELOPMENT)
**Deposit:** $10,000 · **Leverage:** 1:100
**Authorization:** Owner-approved tester run (tester only, no live orders)

---

## 1. Result

| Metric | Value |
|---|---|
| Total Net Profit | **−$16.50** |
| Profit Factor | 0.00 (no wins) |
| Total Trades | **1** |
| Gross Profit / Loss | 0.00 / −16.50 |
| Max Balance DD | 16.50 (0.17%) |
| Max Equity DD | 18.93 (0.19%) |
| Sharpe | −1.93 |
| Recovery Factor | −0.87 |
| Expected Payoff | −16.50 |
| Bars / Ticks | 76,181 / 41,730,076 |

## 2. Interpretation

- **1 trade in 9 months** — the sweep-retest signal is extremely selective.
- **Below the 300-event minimum** (frozen contract §6) → **INSUFFICIENT EVIDENCE**.
  This is NOT a pass/fail on the strategy; it is a sample-size failure.
- The single trade was a sweep BEAR setup that hit its stop.
- **No funnel conversion rates computable** (denominators too small).

## 3. What this means

- The strategy as implemented produces too few signals for the 9-month window.
- Options (require separate authorization, not done here):
  1. **Extend window** to the full ~2.8y tester history (2024-02 → 2026-12) for more events.
  2. **Relax signal selectivity** (contract change → new version identity).
  3. **Accept low-frequency** and use a longer observation horizon.

## 4. Registry

- Run registered: `RUN_DEV_20250102_20251001` → `ST_LIQUIDITY_SWEEP_RETEST_CONTRACT_v1.0.0`
- Dataset: `DS_BTCUSD_M5_VTMARKETS_20250102_20251001` (report SHA-256 `034291ed...`)
- Verdict unchanged: CANDIDATE / edge_verified=0

## 5. Completion record

```
STATUS = INSUFFICIENT_EVIDENCE (sample size)
BACKTEST_EXECUTED = YES (tester only)
LIVE_ORDERS = NONE
OOS_ACCESSED = NO
SEALED_HOLDOUT_ACCESSED = NO
MAKER = Aung Myat
CHECKER = PENDING (independent reviewer required)
```