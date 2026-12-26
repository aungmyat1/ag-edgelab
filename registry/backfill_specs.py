#!/usr/bin/env python3
"""Backfill real 4-part strategy specs for canonical contracts into edge_registry.db.

Sources (authoritative):
  - MQL5\\Files\\Strategies\\ObjectiveB\\cards\\C4-ASW5R-v1.md   -> ST_ASIAN_SWEEP_5R_V1
  - MQL5\\Files\\Strategies\\ObjectiveB\\cards\\C3-S020-v3.md / C5-CSR-v1.md
                                       -> ST_LIQUIDITY_SWEEP_RETEST_V1 family
  - MQL5\\Files\\Strategies\\ObjectiveB\\cards\\C6-LSMC-v1.md   -> ST_LARGE_SMC_V1
  - MQL5\\Files\\PivotEmaRsiScalper_Strategy_Report_v1.42.md    -> PivotEmaRsiScalper family
  - audit docs for Scalp_AutoEntry_100USD_EA / NY4H_ReturnToRange_HF_EA

Canonical status from config/governance/candidate_ledger.json:
  ST_LIQUIDITY_SWEEP_RETEST_V1 -> VERIFICATION_RECORD_ONLY / INSUFFICIENT_EVIDENCE
  1Y research proxies (FX_SweepRetest_Research, Crypto_SweepRetest_Research,
  LSMC_SignalProxy_Research) -> NO_EDGE confirmed.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

MMT = "Asia/Rangoon"
TS = "2026-12-26T16:45:00+06:30"

SPECS: dict[str, dict] = {
    # ---- Canonical contract 1: ASW 5R session sweep (C4) ----
    "ST_ASIAN_SWEEP_5R_V1": {
        "strategy_id": "ST_ASIAN_SWEEP_5R_V1",
        "name": "ASW 5R session sweep (AG main strategy 1)",
        "asset_class": "MULTI",
        "primary_symbol": "EURUSD-VIP",
        "primary_tf": "M15",
        "semver": "v1",
        "entry_window": {
            "session": "ASIAN_LONDON 00:00-06:00 UTC / LONDON_NEWYORK 06:00-11:00 UTC (ref), trade 07:00-11:00 / 12:00-15:00 UTC",
            "markets": ["EURUSD-VIP", "GBPUSD-VIP", "USDJPY-VIP", "XAUUSD-VIP"],
            "range": "fixed at reference close from closed M15 bars",
            "blackout": "VOLATILE/TRANSITION = no ticket; max 1 entry per symbol per session pair",
        },
        "trigger": {
            "code": "ASIAN_RANGE_SWEEP",
            "rule": "first closed M15 bar in trade window low < ref low and close > ref low (long) / mirror (short)",
            "ambiguous": "bar sweeping both sides = AMBIGUOUS_DUAL_SWEEP, no trade",
        },
        "confirmation": {
            "rule": "same-bar sweep-reclaim candle close",
            "stop_clears": "stop must clear the sweep wick",
        },
        "trade_management": {
            "entry": "MARKET at M15 close, signal valid 15 min, re-check RR>=1.5 and drift<=25% of stop",
            "stop": "entry +/- 0.25 x (ref high - ref low), must be beyond sweep extreme",
            "target": "TP1 = opposite ref boundary 75%, BE, then TP2 = 5R 25%",
            "invalidation": "trade window end; one entry per symbol per session pair",
        },
    },
    # ---- Canonical contract 2: Liquidity sweep retest (C3/C5 family) ----
    "ST_LIQUIDITY_SWEEP_RETEST_V1": {
        "strategy_id": "ST_LIQUIDITY_SWEEP_RETEST_V1",
        "name": "S020 sweep + CHOCH (BTC sweep retest v2)",
        "asset_class": "MULTI",
        "primary_symbol": "BTCUSD",
        "primary_tf": "M5",
        "semver": "v1",
        "entry_window": {
            "session": "session/day high-low or equal highs/lows pool; prev-UTC-day 288 closed M5 bars",
            "markets": ["EURUSD-VIP", "GBPUSD-VIP", "USDJPY-VIP", "XAUUSD-VIP", "EURJPY-VIP", "BTCUSD", "ETHUSD"],
            "range": "level and source fixed before the sweep (thesis records level, source, time)",
            "blackout": "VOLATILE/TRANSITION = no ticket; incomplete prev UTC day = no trade",
        },
        "trigger": {
            "code": "SWEEP_CHOCH / ASIAN_RANGE_SWEEP",
            "rule": "M5/M15 (crypto M15-H1) wick beyond pool, close back inside; sweep is an alert not entry",
        },
        "confirmation": {
            "rule": "CHOCH = body close on trigger TF beyond most recent opposite internal swing at sweep close (pivot frozen at that close)",
            "displacement": "required",
            "window": "within 12 M5 bars of sweep (tie 5 pts)",
        },
        "trade_management": {
            "entry": "MARKET on CHOCH close, or LIMIT at retest (broken internal swing / FVG midpoint), expiry <= 3 h / 3 bars",
            "stop": "beyond sweep extreme + spread; long: sweep low - max(1.5 pip, 0.35*ATR14 M5)",
            "target": "next opposing pool / nearest unswept external liquidity; RR >= 1.5-2.0",
            "invalidation": "new extreme beyond sweep; missed-retest rule; one sequence per symbol per UTC day",
        },
    },
    # ---- Canonical contract 3: LSMC (C6) ----
    "ST_LARGE_SMC_V1": {
        "strategy_id": "ST_LARGE_SMC_V1",
        "name": "LSMC H1 POI + M5 sweep -> CHOCH (AG main strategy 3)",
        "asset_class": "MULTI",
        "primary_symbol": "EURUSD-VIP",
        "primary_tf": "M5",
        "semver": "v1.1.3",
        "entry_window": {
            "session": "H1 order block or FVG (strict fractal k=2), age <= 5 NY-17:00 trading days, price within 0.5*ATR14 H1 of POI",
            "markets": ["EURUSD-VIP", "GBPUSD-VIP", "USDJPY-VIP", "XAUUSD-VIP", "BTCUSD", "ETHUSD"],
            "blackout": "VOLATILE/TRANSITION = no ticket; no symbol with open LSMC EA position/order",
        },
        "trigger": {
            "code": "SWEEP_CHOCH",
            "rule": "M5 wick beyond known swing, close back inside (sweep model A)",
            "bias": "direction from H1 POI side (demand=long, supply=short); D1 context recorded",
        },
        "confirmation": {
            "rule": "M5 CHOCH by close within 12 M5 bars of sweep (tie 5 pts), with displacement",
        },
        "trade_management": {
            "entry": "MARKET at CHOCH bar close (LIMIT at that price if moved, expiry <= 3 h)",
            "stop": "long: sweep low - max(1.5 pip, 0.35*ATR14 M5); short: sweep high + same + spread",
            "target": "nearest unswept external M5 liquidity beyond entry, else nearest opposing H1 swing; RR >= 2.0",
            "invalidation": "session end / window end; stale 15 min; new extreme beyond sweep",
        },
    },
    # ---- Scalp_AutoEntry_100USD_EA (from audit docs) ----
    "Scalp_AutoEntry_100USD_EA": {
        "strategy_id": "Scalp_AutoEntry_100USD_EA",
        "name": "Auto-entry scalper sized for $100 account",
        "asset_class": "MULTI",
        "primary_symbol": "BTCUSD",
        "primary_tf": "M5",
        "semver": "v1.00",
        "entry_window": {
            "session": "continuous, auto-trading enabled via preset; logged live manifest.csv",
            "blackout": "fixed stop/TP per manifest; cash-constrained sizing",
        },
        "trigger": {"rule": "auto-entry on configured signal (EMA/candle trigger per manifest.csv)"},
        "confirmation": {"rule": "live manifest.csv confirms executed entries (no discretionary confirm gate)"},
        "trade_management": {
            "entry": "MARKET on signal",
            "stop": "fixed per preset",
            "target": "fixed per preset",
            "invalidation": "EA shutdown / preset change (logs present: .log + manifest.csv)",
        },
    },
    # ---- NY4H_ReturnToRange_HF_EA (from audit docs) ----
    "NY4H_ReturnToRange_HF_EA": {
        "strategy_id": "NY4H_ReturnToRange_HF_EA",
        "name": "NY 4H range return-to-range (HF iteration)",
        "asset_class": "MULTI",
        "primary_symbol": "BTCUSD",
        "primary_tf": "M5",
        "semver": "v1.10",
        "entry_window": {
            "session": "NY session 4H range mapped; re-entry on 5M after first touch",
            "markets": ["BTCUSD", "ETHUSD", "EURUSD-VIP", "GBPUSD-VIP", "USDCHF-VIP", "USDJPY-VIP", "XAUUSD-VIP"],
            "blackout": "range must span the NY open window",
        },
        "trigger": {
            "rule": "breakout beyond NY 4H range boundary, sell the break back to range (return-to-range)",
        },
        "confirmation": {
            "rule": "5M close back inside the 4H range after the breakout touches",
        },
        "trade_management": {
            "entry": "MARKET at the 5M reclaim close",
            "stop": "beyond the breakout extreme / 4H range far side",
            "target": "opposite 4H range boundary (return-to-range)",
            "invalidation": "range expiry / new extreme beyond the break",
        },
    },
}

# 1Y research proxies — no edge confirmed (audits, 2026-12-07).
NO_EDGE_RESEARCH_VERSIONS = [
    "FX_SweepRetest_Research",
    "Crypto_SweepRetest_Research",
    "LSMC_SignalProxy_Research",
]


def main() -> None:
    parser = argparse.ArgumentParser(description="Backfill 4-part specs + edge_verified=0 for canonical versions")
    parser.add_argument("--db", type=Path, default=Path("edge_registry.db"))
    args = parser.parse_args()

    conn = sqlite3.connect(str(args.db))
    conn.execute("PRAGMA foreign_keys = ON;")
    cur = conn.cursor()

    for vid, spec in SPECS.items():
        entry = json.dumps(spec["entry_window"])
        trigger = json.dumps(spec["trigger"])
        confirm = json.dumps(spec["confirmation"])
        mgmt = json.dumps(spec["trade_management"])

        # strategy row (INSERT OR IGNORE keeps path)
        cur.execute(
            "INSERT OR IGNORE INTO strategies (strategy_id, name, asset_class, primary_symbol, primary_tf, created_at_mmt) VALUES (?,?,?,?,?,?)",
            (spec["strategy_id"], spec["name"], spec["asset_class"], spec["primary_symbol"], spec["primary_tf"], TS),
        )
        # version row
        cur.execute(
            "INSERT OR IGNORE INTO strategy_versions (version_id, strategy_id, parent_version_id, semver_or_tag, mq5_path, mq5_sha256, entry_window_json, trigger_json, confirmation_json, trade_management_json, status, created_at_mmt) VALUES (?,?,NULL,?,NULL,'BACKFILLED_SPEC',?,?,?,?,?,?)",
            (vid, spec["strategy_id"], spec["semver"], entry, trigger, confirm, mgmt, "CANONICAL", TS),
        )
        # seal verdict
        cur.execute(
            "INSERT OR IGNORE INTO edge_verdicts (version_id, edge_verified, verdict, fail_closed_passed, reviewed_by, updated_at_mmt) VALUES (?,0,'CANDIDATE',0,'MetaTrader Assistant',?)",
            (vid, TS),
        )
        print(f"backfilled {vid}")

    # edge_verified=0 on 1Y research proxies (no edge)
    for vid in NO_EDGE_RESEARCH_VERSIONS:
        row = cur.execute("SELECT version_id FROM strategy_versions WHERE version_id=?", (vid,)).fetchone()
        if row:
            cur.execute(
                "UPDATE edge_verdicts SET edge_verified=0, fail_closed_passed=0, updated_at_mmt=? WHERE version_id=?",
                (TS, vid),
            )
            print(f"sealed NO_EDGE {vid}")
        else:
            print(f"warning: {vid} not present, skipped")

    conn.commit()
    conn.close()
    print("done")


if __name__ == "__main__":
    main()