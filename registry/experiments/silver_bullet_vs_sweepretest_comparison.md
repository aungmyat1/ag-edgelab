# ST_SILVER_BULLET_SWEEP_FVG_V1 vs P1144985_SweepRetest — Comparison

**Date:** 2026-12-26 · **Branch:** chore/mt5-research-artifacts
**Purpose:** Compare the proposed Silver Bullet blueprint against the current
H1/M5 EA (which scored STOP/REDESIGN on the extended DEV backtest).

---

## 1. Feature comparison

| Feature | Silver Bullet blueprint | Current EA (P1144985_SweepRetest) | Gap |
|---|---|---|---|
| Closed-bar only | ✅ bars 1..N | ✅ `iTime(sym, TF, 1)` gate | None |
| Session window | ✅ MMT UTC+6:30 explicit | ⚠️ server-GMT offset (`TimeTradeServer()-TimeGMT()`) | Silver Bullet more explicit |
| Liquidity pool | ✅ PDH/PDL (D1 shift 1) | ⚠️ H1 fractal swings | Different (H1 vs D1) |
| Sweep + reclaim | ✅ + `InpMaxReclaimBars` | ✅ sweep + close-back | Similar |
| MSS | ✅ explicit swing break | ✅ `PHASE_MSS_CONFIRMED` + broken swing level | Similar |
| **FVG entry** | ✅ **3-candle FVG + limit at edge** | ❌ **No FVG** — retest of broken swing | **KEY DIFFERENCE** |
| Spread/SL ratio | ✅ ≤15% | ✅ `InpMaxSpreadRiskPct=15` | Same |
| Entry type | ✅ Limit at FVG edge + TTL | ⚠️ Market/limit retest + TTL | Similar |
| TP1 partial + BE | ✅ 50% at 1R | ✅ `PositionClosePartial` + BE | Same |
| ATR trail runner | ✅ `InpTrailATRMult` | ⚠️ TP2 fixed R-multiple | Silver Bullet has trail |
| Human-confirm gate | ✅ `InpRequireHumanConfirm` | ⚠️ `InpEnableTrading` | Similar intent |
| **Structured reject log** | ✅ **JSONL/CSV export** | ❌ **Print-only** | **KEY GAP** |
| Timeframes | M5 exec + D1 pool | H1 + M5 | Different |

## 2. Why this matters (post STOP/REDESIGN)

The extended DEV backtest (8 trades/2.8y, PF 0.08) showed the current EA's
signal is **too sparse and unprofitable**. The Silver Bullet blueprint differs
in two material ways:

1. **FVG-based entry** — enters at a 3-candle imbalance edge (limit), not a
   broken-swing retest. This is a **different entry model** that could produce
   more (and better) setups.
2. **Structured reject logging** — JSONL/CSV export enables the funnel audit
   the scorecard requires (reject balance, denominator counts).

## 3. Recommendation

The Silver Bullet blueprint is a **viable REDESIGN candidate** for the
STOP/REDESIGN verdict — but it is a **new strategy identity** (new contract,
new EA, new spec hash), NOT a modification of the frozen contract or the
H1/M5 EA. It should be registered as `ST_SILVER_BULLET_SWEEP_FVG_V1` with its
own lifecycle.

**Before any tester run:**
1. Register the new contract + spec hash (owner approval).
2. Implement the EA per the blueprint (closed-bar, MMT window, PDH/PDL, MSS,
   FVG, spread gate, limit+TTL, TP1/BE/trail, human-confirm).
3. Add the structured JSONL reject export (the blueprint's §3.3).
4. Run the same ~2.8y DEV window; apply the same scorecard.

## 4. Status

```
STATUS = COMPARISON COMPLETE (no code written, no tester run)
NEW_STRATEGY_PROPOSED = ST_SILVER_BULLET_SWEEP_FVG_V1 (REDESIGN candidate)
OWNER_APPROVAL_REQUIRED = YES (before implementation)
BACKTEST_EXECUTED = NO
```