# WP-F13-PREP-01 — VT Markets MT5 BTCUSD Readiness Audit (Revised)

**Status:** COMPLETE (audit-only; no backtest, no data download, no migration)
**Date:** 2026-12-26
**Branch:** `chore/mt5-research-artifacts`
**Baseline:** `3d47624` (HEAD at audit time)
**Maker:** Aung Myat · **Checker:** MetaTrader Assistant (independent)
**Scope:** Read-only inspection of the VT Markets Demo MT5 terminal, BTCUSD
symbol, historical data depth, and MT5 backtest engine. No backtest execution,
no Strategy Tester run, no data download, no orders, no config changes, no
OOS/holdout access, no DB migration, no strategy modification.

---

## 1. Final status

```
STATUS = REUSABLE WITH ADAPTER (data-depth caveat)
```

The MT5 engine is reusable for DEVELOPMENT research, but the loaded BTCUSD
history depth is a material constraint that must be resolved before any
backtest (see §4).

## 2. Terminal & account (verified live, read-only)

| Item | Value |
|---|---|
| Login | **1144985** |
| Server | **VTMarkets-Demo** |
| Account mode | **demo** |
| Currency | USD |
| Balance | 109.03 |
| Equity | 101.71 |
| Leverage | 100 |
| Trade mode | 0 (demo) |

This is the **same environment** as the current BTCUSD project — confirmed.

## 3. BTCUSD symbol (verified live)

| Item | Value |
|---|---|
| Symbol | **BTCUSD** (exact broker symbol; no `.a` suffix) |
| Digits | 2 |
| Point | 0.01 |
| Contract size | 1.0 |
| Volume min / max / step | 0.01 / 100.0 / 0.01 |
| Stops level | 0 |
| Freeze level | 0 |
| Spread (live) | ~1694–1709 points (≈ $16.94–17.09) |
| Filling mode | 2 (FOK) |
| Expiration mode | 15 |

**Instrument identity:** BTCUSD CFD (not BTCUSDT perpetual). Do not mix with
Bybit/Binance BTCUSDT datasets or results.

## 4. Historical data depth (verified live)

| Timeframe | Range | Bars | Depth |
|---|---|---|---|
| M5 | 2026-12-19 17:05 → 2026-12-26 15:40 | 2000 | **~7 days (shallow)** |
| H1 | 2026-10-04 01:00 → 2026-12-26 15:00 | 2000 | **~3 months** |
| D1 | 2026-12-24 → 2026-12-26 | 3 | **~3 days (shallow)** |

**Key finding:** M5 and D1 history in the terminal is shallow; H1 is ~3 months.
The Strategy Tester cache (from earlier inventory) shows BTCUSD M5 windows
2026-10-27 → 2026-12-26, suggesting the tester has deeper M5 history than the
chart cache. **This must be verified in the tester before relying on it.**

**Implication:** A meaningful sweep-retest backtest needs H4/H1/M15/M5 over a
longer window. The terminal's loaded M5 history (~7 days) is insufficient for
the WP-F13 plan. Options: (a) verify tester-side M5 depth, (b) download more
history (requires separate authorization — prohibited here), or (c) use H1 as
the primary research timeframe.

## 5. MT5 engine audit (from repo + terminal)

| Component | Finding |
|---|---|
| MT5 Strategy Tester | Available (build 6410, "Every tick based on real ticks" per v148 report) |
| Existing EAs | `PivotEmaRsiScalper_v148` (QUARANTINE), `NY4H_ReturnToRange_*`, `4H5M_ReturnRange_1to2_EA`, etc. — none is the sweep-retest strategy |
| Sweep-retest EA | **Does not exist yet** — must be written (WP-F13-CONTRACT-01 + ENGINE-01) |
| Export capability | MT5 tester HTML reports (TPB) + cache `.tst` — binary, needs decoder for full event export |
| Timeframe sync | MT5 handles multi-TF internally; H4/H1/M15/M5 all available |

**Verdict:** The MT5 **engine** (tester) is reusable, but the **sweep-retest
strategy EA does not exist** and must be built. The funnel diagnostics live in
AG EdgeLab (canonical), which consumes exported events.

## 6. Funnel compatibility mapping

| Funnel phase | MT5 implementation | AG EdgeLab consumer |
|---|---|---|
| CONTEXT | H4/H1 trend + structure (EA) | `FunnelStage.CONTEXT` |
| LOCATION | Liquidity zones / prev H/L (EA) | `FunnelStage.LOCATION` |
| TRIGGER | Sweep + displacement (EA) | `FunnelStage.TRIGGER` |
| RISK | SL distance, RR, spread cap (EA) | `FunnelStage.GEOMETRY` |
| EXECUTION | Retest entry, fill (tester) | `FunnelStage.EXECUTION` |
| OUTCOME | TP1/TP2/BE/trailing (EA) | `analyze_three_funnel` |

## 7. Data integrity & governance

- **Provenance:** MT5 broker history is the source; raw history files are in
  the terminal's `history` folder (not hashed yet — needs a manifest).
- **Missing bars / duplicates:** not yet validated (needs a data audit pass).
- **Server time:** `time_server` is server-local; UTC conversion rule must be
  frozen (VT Markets server offset).
- **Partitions:** DEVELOPMENT/OOS/holdout not yet defined for BTCUSD.
- **Costs:** spread ~1700 pts live; commission/swap/slippage assumptions not
  yet frozen (the 0.50% balance-risk profile from the manual project is NOT
  the research risk rule — the contract defines its own).

## 8. Blockers

| Blocker | Severity | Resolution |
|---|---|---|
| M5/D1 history shallow in terminal | P0 | Verify tester-side depth or download (separate authorization) |
| Sweep-retest EA does not exist | P0 | WP-F13-CONTRACT-01 + ENGINE-01 |
| No immutable data manifest for broker history | P1 | WP-F13-DATA-01 |
| Cost authority (spread/commission/swap/slippage) not frozen | P1 | WP-F13-DATA-01 |
| UTC conversion rule not frozen | P1 | WP-F13-DATA-01 |

## 9. Recommended next work packages

1. **WP-F13-CONTRACT-01** — freeze the BTCUSD sweep-retest rules (entry, SL,
   TP, management, risk) + spec hash.
2. **WP-F13-DATA-01** — verify tester-side M5 depth, build immutable broker
   history manifest, freeze UTC + cost assumptions, define partitions.
3. **WP-F13-ENGINE-01** — write the sweep-retest EA (or Python adapter) +
   event export + AG EdgeLab funnel ingestion.

## 10. Completion record

```
STATUS = REUSABLE WITH ADAPTER
BASE_SHA = 3d47624
FINAL_SHA = UNCHANGED
WORKTREE_CHANGED = NO
BACKTEST_EXECUTED = NO
STRATEGY_TESTER_EXECUTED = NO
DATA_DOWNLOADED = NO
OOS_ACCESSED = NO
SEALED_HOLDOUT_ACCESSED = NO
TRADING_ACTIONS = NONE
EXECUTION_CAPABILITY_ADDED = NO
MAKER = Aung Myat
CHECKER = MetaTrader Assistant
CHECKER_INDEPENDENT = YES
```