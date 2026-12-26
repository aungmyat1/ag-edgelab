# WP-F13-DEV-02 — Extended DEV Backtest + Scorecard Verdict

**Status:** COMPLETE — **STOP / REDESIGN** (per scorecard decision matrix)
**Date:** 2026-12-26 · **Tester:** VT Markets Demo build 6410
**EA:** `P1144985_SweepRetest.ex5` (ST_LIQUIDITY_SWEEP_RETEST_EA_v1.12, H1/M5 variant)
**Symbol/TF:** BTCUSD M5 · **Model:** Every tick based on real ticks (Model=4)
**Window:** 2024-02-20 → 2026-12-26 (~2.8 years, DEVELOPMENT)
**Deposit:** $10,000 · **Leverage:** 1:100
**Authorization:** Owner-approved tester run (tester only, no live orders)

---

## 1. Result

| Metric | Value |
|---|---|
| Total Net Profit | **−$102.54** |
| Profit Factor | **0.08** |
| Total Trades | **8** (~2.9/yr) |
| Gross Profit / Loss | 8.39 / −110.93 |
| Max Balance DD | 102.54 (1.03%) |
| Max Equity DD | 127.85 (1.28%) |
| Sharpe | −1.26 |
| Expected Payoff | −12.82 (≈ −1.28R) |
| Bars / Ticks | 290,891 / 176,687,802 |

## 2. Scorecard verdict

| Metric | Result | Band | Verdict |
|---|---|---|---|
| Sample Size | 8 trades | < 60 | **FAIL** |
| Profit Factor | 0.08 | < 1.05 | **FAIL** |
| Expectancy | −1.28R | < 0.00R | **FAIL** |
| Max Equity DD | 1.28% | ≤ 12% | PASS (meaningless at 8 trades) |
| Cost Drag | spread ~1700pts | — | Not computable (no wins) |

**Decision matrix → STOP / REDESIGN:**
- < 60 trades AND PF < 1.05 → "Adding H4/M15 filters will only reduce trade
  count further on a setup that already lacks density or gets eaten by spread."

## 3. Interpretation

- The H1/M5 EA variant produces **~3 trades/year** on BTCUSD M5 — the
  sweep-retest signal is far too selective for this instrument/timeframe.
- **Do NOT fork the 4-TF contract** (H4/M15 filters would starve an already
  sparse signal).
- The frozen `ST_LIQUIDITY_SWEEP_RETEST_CONTRACT_v1.0.0` (H4/H1/M15/M5) remains
  unimplemented and unvalidated — this result does NOT apply to it.

## 4. Options (each needs separate authorization)

1. **REDESIGN the signal** — relax selectivity (e.g. wider sweep tolerance,
   lower RR floor) as a new child version; the current density is unusable.
2. **Different instrument/timeframe** — the strategy may suit a different
   symbol or TF with more setups.
3. **Retire the sweep-retest family** on BTCUSD M5 — the evidence says the
   setup density is structurally insufficient here.

## 5. Registry

- Run: `RUN_DEV_20240220_20261226` → `ST_LIQUIDITY_SWEEP_RETEST_EA_v1.12`
- Dataset: `DS_BTCUSD_M5_VTMARKETS_20240220_20261226` (report hash `43fc07ff...`)
- Verdict unchanged: CANDIDATE / edge_verified=0

## 6. Completion record

```
STATUS = STOP / REDESIGN (scorecard)
BACKTEST_EXECUTED = YES (tester only)
LIVE_ORDERS = NONE
OOS_ACCESSED = NO
SEALED_HOLDOUT_ACCESSED = NO
MAKER = Aung Myat
CHECKER = PENDING (independent reviewer required)
```