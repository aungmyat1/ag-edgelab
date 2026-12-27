# ST_SILVER_BULLET_SWEEP_FVG_V1 — Strategy Contract (Draft)

**Status:** DRAFT — requires owner approval to freeze
**Date:** 2026-12-26
**Market authority:** VT Markets Demo (login 1144985) · **Instrument:** BTCUSD CFD
**Timeframes:** M5 execution · D1 liquidity pool (PDH/PDL)
**Lineage:** REDESIGN candidate after WP-F13-DEV-02 STOP/REDESIGN verdict
(8 trades, PF 0.08 on the H1/M5 EA variant). Separate identity — NOT a
modification of `ST_LIQUIDITY_SWEEP_RETEST_CONTRACT_v1.0.0` or EA v1.12.

---

## 1. Strategy identity

- **ID:** `ST_SILVER_BULLET_SWEEP_FVG_V1`
- **Version:** `v1.0.0`
- **Spec hash:** [TO BE COMPUTED ON FREEZE]

## 2. Rules (deterministic, closed-candle only)

### CONTEXT / WINDOW
- London/NY liquidity windows converted to MMT (UTC+6:30): `InpStartHourMMT=14`,
  `InpEndHourMMT=23`.
- Closed-bar only: signal detection reads bars 1..N, never bar 0.

### LOCATION (liquidity pool)
- PDH/PDL = prior completed day's high/low (`iHigh/iLow(PERIOD_D1, 1)`).
- Pool fixed before the sweep.

### TRIGGER (sweep + reclaim)
- Bar k pierces the pool (`high > PDH` or `low < PDL`) and closes back inside
  within `InpMaxReclaimBars`.

### CONFIRMATION (MSS + FVG)
- Closed-bar MSS: break of the opposing local swing (`InpSwingLookback=5`).
- 3-candle displacement FVG: `bar[3].high < bar[1].low` (bearish) or
  `bar[3].low > bar[1].high` (bullish), min height `InpMinFVGPoints=80`.

### RISK
- SL = structural (beyond sweep extreme) + ATR buffer (`InpSLBufferATRMult=0.35`).
- Spread/SL ratio ≤ 15% (`InpMaxSpreadRiskPct=15`) — hard reject.
- Risk per trade: `InpRiskPercent=0.25` of equity.

### EXECUTION
- LIMIT order at the FVG edge, TTL `InpOrderTTLMinutes=45`.
- `InpRequireHumanConfirm=true` by default in source; false only in tester .set.

### OUTCOME
- TP1 = 1R, close 50% (`InpTP1_ClosePct=50`), move SL to BE.
- Runner: ATR trail (`InpTrailATRMult=1.5`).
- Structured reject log: `MQL5/Files/sb_fvg_rejects.jsonl` —
  `REJECT_SPREAD_RATIO`, `REJECT_NO_FVG`, `REJECT_WINDOW`, `LIMIT_EXPIRED_TTL`.

## 3. Anti-overfit

- Rules frozen before any backtest; no tuning on results.
- Same ~2.8y DEV scorecard as WP-F13-DEV-02 (≥120 trades, PF ≥ 1.25, ≤12% DD).
- No OOS/holdout until DEV passes.

## 4. Governance

- Owner approval required to freeze + implement.
- No live/demo orders; tester only.
- Independent Checker required before any verdict.

---

**This contract is DRAFT. It does not authorize implementation or backtest
until the owner approves the freeze.**