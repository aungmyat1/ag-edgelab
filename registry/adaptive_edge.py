#!/usr/bin/env python3
"""adaptive_edge.py — Adaptive Edge Discovery & Decay Detection.

Wires Stages 1-6 as a research-only EXTENSION of the edge registry + verification
firewall. Two-key permission rule, enforced here and by guard views:

  1. Discovery != Verification: ML (LIGHTGBM_SHAP / XGBOOST) may propose
     condition_spec_json hypotheses at DISCOVERY_ONLY. Their wf_oos_expectancy_r
     is research evidence ONLY; promotion still requires an untouched holdout
     (holdout_sha256, 64 hex) plus promote_demo_approved.sql.
  2. Health != Auto-Unpause: the monitor may downgrade (WARNING ->
     REDUCED_CONFIDENCE, DECAYED -> PAUSED/QUARANTINE via execute_txn.demote),
     but NEVER raises permission back to ACTIVE/DEMO_APPROVED.

These tables feed ZERO orders. Nothing here authorises trading.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MMT = ZoneInfo("Asia/Rangoon")
_REGISTRY_DIR = Path(__file__).resolve().parent

REGIMES = ("TRENDING", "RANGING", "COMPRESSION", "EXPANSION", "TRANSITION", "NEWS_SENSITIVE", "UNKNOWN")
DISCOVERY_SOURCES = ("LIGHTGBM_SHAP", "XGBOOST")
GATE_STATUSES = ("DISCOVERY_ONLY", "REJECTED", "HOLD_PASS")
HEALTH_STATES = ("HEALTHY", "WARNING", "DECAYED", "UNKNOWN")

QUARANTINED_PREFIXES = ("PivotEmaRsiScalper", "PivotEmaRsiGuard", "PivotDailyScalper")


def _now() -> str:
    return datetime.now(MMT).isoformat(timespec="seconds")


def _conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# ---------------- Stage 1-2: regime snapshots ----------------
def record_regime_snapshot(
    db_path: Path,
    dataset_id: str,
    symbol: str,
    timeframe: str,
    bar_time_utc: str,
    regime_label: str,
    regime_source: str = "RULE_BASELINE",
    confidence_score: float | None = None,
    spread_to_sl_ratio: float | None = None,
    features_sha256: str | None = None,
) -> str:
    if regime_label not in REGIMES:
        raise ValueError(f"unknown regime_label {regime_label!r}")
    if confidence_score is not None and not (0.0 <= confidence_score <= 1.0):
        raise ValueError(f"confidence_score must be in [0,1]: {confidence_score}")
    snapshot_id = f"RS_{dataset_id}_{bar_time_utc}_{regime_source}"
    conn = _conn(db_path)
    try:
        conn.execute(
            "INSERT OR IGNORE INTO regime_snapshots (snapshot_id, dataset_id, symbol, timeframe, bar_time_utc, regime_label, regime_source, confidence_score, spread_to_sl_ratio, features_sha256, created_at_mmt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (snapshot_id, dataset_id, symbol, timeframe, bar_time_utc, regime_label, regime_source, confidence_score, spread_to_sl_ratio, features_sha256 or "0" * 64, _now()),
        )
        conn.commit()
    finally:
        conn.close()
    return snapshot_id


# ---------------- Stage 3-4: discovery hypotheses ----------------
def record_hypothesis(
    db_path: Path,
    version_id: str,
    condition_spec: dict,
    discovery_source: str,
    is_expectancy_r: float | None = None,
    wf_oos_expectancy_r: float | None = None,
    holdout_sha256: str | None = None,
    gate_status: str = "DISCOVERY_ONLY",
) -> str:
    """ML discovery may PROPOSE hypotheses only. gate_status starts DISCOVERY_ONLY."""
    if discovery_source not in DISCOVERY_SOURCES:
        raise ValueError(f"unknown discovery_source {discovery_source!r}")
    if gate_status not in GATE_STATUSES:
        raise ValueError(f"unknown gate_status {gate_status!r}")
    if gate_status == "HOLD_PASS":
        if not holdout_sha256 or len(holdout_sha256) != 64:
            raise ValueError("HOLD_PASS requires holdout_sha256 (64 hex)")
        if wf_oos_expectancy_r is None:
            raise ValueError("HOLD_PASS requires wf_oos_expectancy_r")

    hypothesis_id = f"HY_{version_id}_{datetime.now(MMT).strftime('%Y%m%d%H%M%S')}"
    conn = _conn(db_path)
    try:
        conn.execute(
            "INSERT INTO edge_discovery_hypotheses (hypothesis_id, version_id, condition_spec_json, discovery_source, is_expectancy_r, wf_oos_expectancy_r, holdout_sha256, gate_status, created_at_mmt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (hypothesis_id, version_id, json.dumps(condition_spec), discovery_source, is_expectancy_r, wf_oos_expectancy_r, holdout_sha256, gate_status, _now()),
        )
        conn.commit()
    finally:
        conn.close()
    return hypothesis_id


# ---------------- Stage 5-6: health events (downgrade-only) ----------------
_HEALTH_LEVEL = {"UNKNOWN": 0, "DECAYED": 1, "WARNING": 2, "HEALTHY": 3}
RASP_HEALTH_STATES = ("HEALTHY", "WARNING", "DECAYED", "UNKNOWN")


def record_health_event(
    db_path: Path,
    version_id: str,
    health_state: str,
    rolling_expectancy_r: float | None = None,
    rolling_pf: float | None = None,
    win_rate_z: float | None = None,
    regime_similarity: float | None = None,
    adwin_drift_flag: bool = False,
    ph_drift_flag: bool = False,
    exec_cost_ok: bool = True,
    window_trades: int = 0,
    last_switch_utc: str | None = None,
    evidence_sha256: str | None = None,
    demote: bool = False,
    reason: str = "",
    reviewer: str = "edge_health_monitor",
) -> str:
    """Record a RASP health event. Health may only DOWNGRADE across events for a
    version (HEALTHY -> WARNING -> DECAYED), never auto-upgrade; the guard views
    v_noncompliant_health / v_health_permission_mismatch enforce this at the
    data level. If demote=True, also run execute_txn.demote (DECAYED -> QUARANTINE)."""
    if health_state not in RASP_HEALTH_STATES:
        raise ValueError(f"unknown health_state {health_state!r}")
    if health_state == "HEALTHY" and demote:
        raise ValueError("HEALTHY cannot demote")

    conn = _conn(db_path)
    try:
        # Decoupling: health cannot grant verified posture for unverified/QUARANTINE.
        verdict = conn.execute(
            "SELECT verdict, edge_verified FROM edge_verdicts WHERE version_id=?", (version_id,)
        ).fetchone()
        if verdict is not None:
            v_verdict, v_verified = verdict
            if v_verdict == "QUARANTINE" and health_state not in ("DECAYED", "UNKNOWN"):
                raise ValueError(f"{version_id} is QUARANTINE; health cannot be {health_state}")

        # Monotone non-increasing health across prior events (no auto-recovery).
        last = conn.execute(
            "SELECT health_state FROM edge_health_events WHERE version_id=? ORDER BY evaluated_at_utc DESC LIMIT 1",
            (version_id,),
        ).fetchone()
        if last and _HEALTH_LEVEL[health_state] > _HEALTH_LEVEL[last[0]]:
            raise ValueError(
                f"health auto-upgrade blocked: {last[0]} -> {health_state} is not monotone non-increasing"
            )

        now_utc = datetime.now(ZoneInfo("UTC")).isoformat(timespec="seconds")
        event_id = f"HE_{version_id}_{datetime.now(MMT).strftime('%Y%m%d%H%M%S%f')}"
        evidence = evidence_sha256 or "0" * 64
        conn.execute(
            "INSERT INTO edge_health_events (health_event_id, version_id, evaluated_at_utc, evaluated_at_mmt, window_trades, rolling_expectancy_r, rolling_pf, win_rate_z, regime_similarity, adwin_drift_flag, ph_drift_flag, exec_cost_ok, health_state, last_switch_utc, evidence_sha256) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                event_id,
                version_id,
                now_utc,
                _now(),
                window_trades,
                rolling_expectancy_r,
                rolling_pf,
                win_rate_z,
                regime_similarity,
                int(adwin_drift_flag),
                int(ph_drift_flag),
                int(exec_cost_ok),
                health_state,
                last_switch_utc,
                evidence,
            ),
        )

        if demote:
            conn.rollback()  # commit only if demotion succeeds
            import importlib.util

            spec = importlib.util.spec_from_file_location("execute_txn", _REGISTRY_DIR / "execute_txn.py")
            txn = importlib.util.module_from_spec(spec)
            assert spec.loader is not None
            spec.loader.exec_module(txn)
            txn.demote(conn, version_id, reviewer, reason or f"DECAYED: {health_state}", _now())
            # re-insert DECAYED event after demotion
            conn.execute(
                "INSERT INTO edge_health_events (health_event_id, version_id, evaluated_at_utc, evaluated_at_mmt, window_trades, rolling_expectancy_r, rolling_pf, win_rate_z, regime_similarity, adwin_drift_flag, ph_drift_flag, exec_cost_ok, health_state, last_switch_utc, evidence_sha256) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    event_id,
                    version_id,
                    now_utc,
                    _now(),
                    window_trades,
                    rolling_expectancy_r,
                    rolling_pf,
                    win_rate_z,
                    regime_similarity,
                    int(adwin_drift_flag),
                    int(ph_drift_flag),
                    int(exec_cost_ok),
                    "DECAYED",
                    last_switch_utc,
                    evidence,
                ),
            )

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return event_id

# ---------------- Guard summary ----------------
def guard_summary(db_path: Path) -> dict:
    conn = _conn(db_path)
    try:
        return {
            "noncompliant_hypotheses": conn.execute("SELECT COUNT(*) FROM v_noncompliant_hypotheses").fetchone()[0],
            "rasp_health_violations": conn.execute("SELECT COUNT(*) FROM v_rasp_health_violations").fetchone()[0],
            "rasp_candidates": conn.execute("SELECT COUNT(*) FROM v_rasp_eligible_candidates").fetchone()[0],
            "eligible_demo": conn.execute("SELECT COUNT(*) FROM v_eligible_for_demo").fetchone()[0],
        }
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Adaptive Edge Discovery & Decay Detection (research-only)")
    parser.add_argument("--db", type=Path, default=_REGISTRY_DIR / "edge_registry.db")
    parser.add_argument("--guard", action="store_true", help="print guard summary and exit non-zero if any noncompliance")
    args = parser.parse_args()

    summary = guard_summary(args.db)
    print(json.dumps(summary, indent=2))
    if args.guard:
        bad = summary["noncompliant_hypotheses"] + summary["rasp_health_violations"]
        if bad:
            raise SystemExit(f"BLOCKED: {bad} noncompliant adaptive-edge rows")
        if summary["eligible_demo"] != 0:
            # research tables must never surface demo-eligible versions by themselves
            raise SystemExit("BLOCKED: adaptive-edge tables produced demo-eligible rows")


if __name__ == "__main__":
    main()