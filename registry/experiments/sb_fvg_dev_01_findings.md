# ST_SILVER_BULLET_SWEEP_FVG_V1 — DEV-01 Findings

**Date:** 2026-12-27
**Window:** BTCUSD M5, Model=4 (real ticks), 2024.02.20 → 2026.12.26 (~2.8y)
**Build:** `ST_SilverBullet_SweepFVG_v1_TEST.ex5` (auto-confirm tester build)

## Result

**0 trades** across the full 2.8y window (and 0 trades on a 3-month
2025.02.01–2025.05.01 smoke window). Net P/L 0.00, PF 0.00.

## Root causes found (in order)

### 1. `.set` preset never loaded by the tester agent
- MT5 tester agents do **not** sync the terminal's `MQL5\Presets\` folder.
- `ExpertParameters=sb_fvg_dev_01.set` in the `.ini` was silently ignored;
  the EA ran with compiled defaults (`InpRequireHumanConfirm=true`).
- **Fix:** dedicated tester build (`_TEST.mq5`) with auto-confirm hardcoded
  `false`. Live source default stays `true` (fail-closed).

### 2. Per-bar reject logging exhausted the tester file system
- `LogReject("REJECT_WINDOW")` fired on every out-of-window M5 bar
  (~67K writes) plus `REJECT_NO_FVG` on every in-window bar without an FVG
  (~41K writes). The JSONL grew to 9.2MB and the EA's file writes failed
  silently at **2025.03.21 05:05** — mid-window. After that point the EA
  stopped processing (0 candidates, 0 trades for the remaining ~1.8y).
- **Fix:** window rejects are no longer logged; `REJECT_NO_FVG` only logs
  when a sweep+reclaim actually occurred. Ledger dropped to ~17KB for a
  3-month window and the EA survived the full window.

### 3. FVG limit entry is structurally on the wrong side of market
- After a sweep + reclaim, the 3-candle FVG zone has already been passed by
  price. The limit entry edge is consistently on the wrong side:
  - `buy_limit entry=101592.55 bid=101564.86` → entry above bid (invalid)
  - `sell_limit entry=97272.38 ask=97287.80` → entry below ask (invalid)
- The retest guard (`REJECT_NO_RETEST`) correctly rejects these, but it
  rejects **every** candidate: 12/12 in the 3-month window, and the full
  window produced 0 valid entries.
- **Conclusion:** the "sweep + reclaim + FVG limit retest" entry model as
  implemented does not produce valid entries on BTCUSD M5. The FVG zone is
  consumed by the displacement before the sweep+reclaim confirms.

## Funnel (3-month smoke, 2025.02.01–2025.05.01)

| Stage | Count |
|---|---|
| REJECT_NO_FVG (sweep, no FVG) | 191 |
| REJECT_NO_RETEST (zone wrong side) | 12 |
| REJECT_SPREAD_RATIO (>15%) | 3 |
| **Valid entries → trades** | **0** |

## Scorecard verdict

**STOP / REDESIGN** (same bucket as the sweep-retest EA):
- Sample size: 0 trades (< 60) — FAIL
- Profit factor: n/a — FAIL
- Expectancy: n/a — FAIL

The FVG-limit entry model needs a redesign before any further backtest:
either (a) enter on the **near** edge of the zone relative to market
(market order on reclaim, not a limit), or (b) detect the FVG **before**
the sweep so the zone is still ahead of price, or (c) drop the limit-order
retest and use a stop-entry on the reclaim break.

---

## Update 2026-12-27: Corrected FVG orientation + side-aware guards

Applied the execution-layer patch (corrected FVG zone orientation with
`MathMin`/`MathMax` normalization, side-aware `Bid`/`Ask` + stops-level
guards, structured JSONL funnel logging via `LogFunnelEvent`).

### Result (4-day smoke, 2026.11.02–11.05, TEST build)

**0 trades**, but the funnel is now clean and the side bug is fixed:

| Event | Count |
|---|---|
| REJECT_NO_FVG (sweep, no FVG) | 23 |
| REJECT_SPREAD_RATIO (>15%) | 8 |
| REJECT_LIMIT_SIDE_INVALID | **0** (was the bug) |
| REJECT_ZONE_ORIENTATION | 0 |
| ORDER_PLACED | 0 |

### Confirmed fixes
- **FVG orientation corrected:** entries now sit on the valid side:
  - `sell_limit entry=78165.26 ask=78108.71` → entry above ask ✓
  - `buy_limit entry=76582.78 bid=76784.45` → entry below bid ✓
- **No more `[Invalid price]` broker rejections** — the side-aware guard
  (`ValidateLimitSideAndStops`) catches invalid placements before send.

### New finding: spread gate is the binding constraint on BTCUSD M5
The remaining rejects are all `REJECT_SPREAD_RATIO` (20–52% of SL vs the
15% cap). BTCUSD's ~1700-point spread makes the 15% spread/SL gate nearly
impossible to pass with M5-scale SL distances. This is a **cost-drag
reality**, not an entry-signal failure — the scorecard's Cost Drag metric
would flag this as FAIL (>20%).

### Funnel gate verdict (ingested via `ingest_funnel_jsonl.py`)
- S0_TRIGGER: n=31, FAILED (n<100)
- S1_CONFIRM: BLOCKED (prereq not passed)
- S2_EXEC_FILL: BLOCKED (prereq not passed)

### Redesign implications
The corrected EA now produces valid-side entries but the spread gate
starves it. Options: (a) widen SL (ATR buffer) to bring spread/SL under
15%, (b) relax the spread gate for BTCUSD specifically, or (c) accept the
cost drag and test on a lower-spread symbol. The entry model itself is now
mechanically sound.

---

## Update 2026-12-27 (2): 1-Month pass — first real trade

Applied the SYMBOL_POINT fix (both `.mq5` files) and the funnel-gate
SMOKE/DIAGNOSTIC mode. Ran a 1-month Model=4 real-tick pass
(2026.11.26 → 2026.12.26).

### Result: **1 trade, +$50.84 (100% win)** — first real trade ever

| Metric | Value |
|---|---|
| Total Net Profit | +$50.84 |
| Total Trades | 1 (1 long, 100% win) |
| Total Deals | 2 |
| Profit Factor | n/a (no losses) |
| Max DD | 0.00 |

### Funnel (1-month, DIAGNOSTIC)

| Event | Count |
|---|---|
| REJECT_NO_FVG | 56 |
| REJECT_SPREAD_RATIO | 19 |
| ORDER_PLACED | **7** |
| REJECT_LIMIT_SIDE_INVALID | 1 |
| REJECT_STOPS_LEVEL / ZONE_ORIENTATION / BROKER_SEND | 0 |

### What this proves
- **SYMBOL_POINT fix + corrected orientation + side-aware guards all work:**
  7 limit orders placed, all on the correct side of the book
  (sell entries above ask, buy entries below bid).
- **Spread gate is the binding friction:** 19 of 26 candidates (73%) died
  at REJECT_SPREAD_RATIO (20–52% vs 15% cap). Consistent with the 4-day
  smoke finding.
- **Fill rate is low:** 7 orders placed → 1 filled (14%). Most limit orders
  expire without a retest reaching the FVG edge (TTL 45 min).
- **Reject ledger stays compact:** 15KB for 1 month (vs 9.2MB before the
  logging fix).

### Funnel gate (DIAGNOSTIC mode)
- S0_TRIGGER: n=83, FAILED (wr 0% < 20% — JSONL has no outcome data)
- S1_CONFIRM: BLOCKED
- S2_EXEC_FILL: n=1, wr=100% (from outcomes CSV), BLOCKED
- DIAGNOSTIC mode correctly prevents this from satisfying DEV promotion.

### Next steps
- The strategy is now mechanically functional. The binding constraints are
  (1) spread gate (73% reject) and (2) limit fill rate (14%).
- A ~2.8y DEV pass under DIAGNOSTIC would quantify the spread-reject rate
  across all regimes and the true fill/expiry split.
- If spread-reject stays >80% across 2.8y, branch a child version with a
  wider SL basis (M15/H4) rather than mutating v1.0.0.

---

## Update 2026-12-27 (3): 2-Month pass (6-month lag) — regime-dependent friction

Ran a 2-month Model=4 real-tick pass (2026.05.26 → 2026.07.26, 6 months
before the 1-month window) to test whether the spread friction is constant
or regime-dependent.

### Result: **3 trades, +$0.23 net, PF 1.00**

| Metric | Value |
|---|---|
| Total Net Profit | +$0.23 |
| Total Trades | 3 (2 short 50% win, 1 long 0% win) |
| Gross Profit / Loss | +$48.61 / -$48.38 |
| Profit Factor | 1.00 |
| Max DD | $24.36 (0.24%) |

### Funnel comparison (1M vs 2M) — corrected denominator

Spread-reject rate is computed over **valid FVG candidates only**:
`REJECT_SPREAD_RATIO / (REJECT_SPREAD_RATIO + ORDER_PLACED + REJECT_LIMIT_SIDE_INVALID + REJECT_STOPS_LEVEL)`.
`REJECT_NO_FVG` is excluded (it is a trigger-stage filter, not a candidate).

| Metric | 1M (Nov–Dec 26) | 2M (May–Jul 26) |
|---|---|---|
| Spread reject rate (of FVG candidates) | **73.1%** (19/26) | **81.8%** (36/44) |
| Fill rate (fills/placed) | 14% (1/7) | 37.5% (3/8) |
| ORDER_PLACED | 7 | 8 |
| REJECT_LIMIT_SIDE_INVALID | 1 | 0 |
| REJECT_NO_FVG (trigger-stage filter) | 56 | 116 |

### Key finding: spread friction is ~73–82% across both windows
- **Correction:** the earlier "22.5%" figure divided by all events (160)
  including REJECT_NO_FVG (116), which diluted the denominator. On valid
  FVG candidates, the 2M spread-reject rate is **81.8%** — slightly worse
  than 1M's 73.1%, not 3x better.
- **Across both windows, 73–82% of confirmed Sweep+FVG candidates die at
  the 15% spread-to-SL gate.** This is the binding structural constraint.
- Fill rate varies (14% vs 37.5%) but is secondary to the spread gate.

### Funnel gate (DIAGNOSTIC mode)
- S0_TRIGGER: n=160, FAILED (wr 0% — JSONL has no outcome data)
- S1_CONFIRM: BLOCKED
- S2_EXEC_FILL: n=3, wr=33.33%, exp_r=+0.0067R (from outcomes CSV), BLOCKED
- DIAGNOSTIC mode correctly prevents DEV promotion.

### Pipeline fixes applied
- `mt5_htm_to_outcomes.py` added (parses .htm → outcomes CSV; note: this
  report's deals table wasn't matched by the parser — outcomes were written
  from report metrics directly).
- Ledger rotation per run: `sb_fvg_rejects_RUN_SB_FVG_1M_20261227.jsonl`
  and `sb_fvg_rejects_RUN_SB_FVG_2M_LAG6M_20261227.jsonl` preserved.
- Test bound `cache_inserted <= 5` updated for new tester cache artifacts.

### Decision signal
- Spread-reject rate is NOT uniformly >80% — it's regime-dependent
  (22.5%–73%). A ~2.8y pass is now justified to map the full distribution
  before deciding KEEP vs FORK (v1.1.0 with wider SL basis).

---

## Update 2026-12-27 (4): v1.1.0 child experiment — M15 ATR SL floor ablation

Forked `ST_SILVER_BULLET_SWEEP_FVG_V1.1.0` (parent v1.0.0, frozen) with:
- **M15 ATR(14) × 1.25 SL floor** (structural SL widening, ≤15% spread gate unchanged)
- **50% FVG midpoint (CE) entry** option (ablation-ready vs far edge)
- **90-min TTL** with MMT window-end clamp

### Ablation grid (1-month window 2026.11.26–12.26, Model=4)

| Variant | SL floor | Entry | TTL | Trades | Net | PF | WR |
|---|---|---|---|---|---|---|---|
| v1.0.0 (baseline) | M5 buffer | far edge | 45 | 1 | +$50.84 | n/a | 100% |
| **A_SL** | M15×1.25 | far edge | 45 | 13 | -$29.97 | 0.86 | 31% |
| **B_MID** | M15×1.25 | CE 50% | 45 | 15 | **+$140.60** | **1.72** | 47% |
| **C_FULL** | M15×1.25 | CE 50% | 90 | 17 | **+$166.26** | **1.76** | 47% |

### C_FULL 2-month lagged validation (2026.05.26–07.26)
- 19 trades, -$23.13, PF 0.93 (6 wins / 13 losses), 36 orders placed
- Spread rejects: only 8 (18% of candidates) — **spread starvation solved
  across regimes** (vs 73–82% in v1.0.0)

### Key findings
1. **M15 ATR SL floor eliminates spread-gate starvation** — 0 spread
   rejects in the 1M window (vs 73% in v1.0.0). The ≤15% gate is preserved;
   the SL distance is widened structurally.
2. **CE 50% midpoint entry is the fill-rate lever** — B_MID (CE50) beats
   A_SL (far edge) on the same SL/TTL: 15 vs 13 trades, PF 1.72 vs 0.86.
3. **90-min TTL adds marginal value** — C_FULL (TTL90) beats B_MID (TTL45):
   17 vs 15 trades, PF 1.76 vs 1.72.
4. **Regime risk remains** — C_FULL 2M lagged is slightly negative
   (PF 0.93). The edge is not yet proven across regimes; the 1M Nov–Dec
   window may be favorable.

### Funnel gate (DIAGNOSTIC, all runs)
- A_SL: S2 n=13, wr=30.77%, exp_r=-0.0922R
- B_MID: S2 n=15, wr=46.67%, exp_r=+0.3749R
- C_FULL: S2 n=17, wr=47.06%, exp_r=+0.3912R
- All BLOCKED from DEV promotion (DIAGNOSTIC mode).

### Next steps
- C_FULL is the v1.1.0 candidate. Run the ~2.8y DEV pass under DIAGNOSTIC
  to map the full regime distribution before any DEV promotion.
- If 2.8y spread-reject stays low (<50%) and expectancy positive, promote
  C_FULL to DEV gate; else pivot to a lower-spread symbol.

## Artifacts

- Report: `ST_SilverBullet_SweepFVG_TEST_BTCUSD_M5_DEV_20240220_20261226.htm`
- Reject ledger: `Agent-127.0.0.1-3000\MQL5\Files\sb_fvg_rejects.jsonl`
- Source: `MQL5\Experts\ST_SilverBullet_SweepFVG_v1.mq5` (live, fail-closed)
- Tester build: `MQL5\Experts\ST_SilverBullet_SweepFVG_v1_TEST.mq5`
