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

REGIMES = ("TRENDING", "RANGING", "HIGH_VOL", "LOW_VOL", "NEWS_SENSITIVE", "LIQUIDITY_TRANSITION")
DISCOVERY_SOURCES = ("LIGHTGBM_SHAP", "XGBOOST")
GATE_STATUSES = ("DISCOVERY_ONLY", "REJECTED", "HOLD_PASS")
HEALTH_STATES = ("HEALTHY", "WARNING", "DECAYED")
PERMISSIONS = ("ACTIVE", "REDUCED_CONFIDENCE", "PAUSED", "RESEARCH_REQUIRED")

# Permission ladder — monotone DOWN only. A new event may never be more
# permissive than the previous one for the same version.
_PERMISSION_LEVEL = {"RESEARCH_REQUIRED": 0, "PAUSED": 1, "REDUCED_CONFIDENCE": 2, "ACTIVE": 3}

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
    bar_time_utc: str,
    regime_label: str,
    regime_model: str,
    spread_to_sl_ratio: float | None = None,
    funding_or_session_tag: str | None = None,
) -> str:
    if regime_label not in REGIMES:
        raise ValueError(f"unknown regime_label {regime_label!r}")
    snapshot_id = f"RS_{dataset_id}_{bar_time_utc}_{regime_model}"
    conn = _conn(db_path)
    try:
        conn.execute(
            "INSERT OR IGNORE INTO regime_snapshots (snapshot_id, dataset_id, bar_time_utc, regime_label, regime_model, spread_to_sl_ratio, funding_or_session_tag, created_at_mmt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (snapshot_id, dataset_id, bar_time_utc, regime_label, regime_model, spread_to_sl_ratio, funding_or_session_tag, _now()),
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
def record_health_event(
    db_path: Path,
    version_id: str,
    health_state: str,
    permission: str,
    rolling_r_n50: float | None = None,
    rolling_pf: float | None = None,
    win_rate_z: float | None = None,
    regime_similarity: float | None = None,
    adwin_drift_flag: bool = False,
    ph_drift_flag: bool = False,
    demote: bool = False,
    reason: str = "",
    reviewer: str = "edge_health_monitor",
) -> str:
    """Health monitor may DOWNGRADE (incl. demote_to_quarantine), never auto-promote.

    - permission must not exceed the version's verified state
    - monotone non-increasing across events for the same version
    - if demote=True, also run execute_txn.demote (DECAYED -> QUARANTINE).
    """
    if health_state not in HEALTH_STATES:
        raise ValueError(f"unknown health_state {health_state!r}")
    if permission not in PERMISSIONS:
        raise ValueError(f"unknown permission {permission!r}")
    if health_state == "HEALTHY" and permission == "ACTIVE" and demote:
        raise ValueError("HEALTHY cannot demote")

    conn = _conn(db_path)
    try:
        # Decoupling check: permission must reflect the verdict ledger.
        verdict = conn.execute(
            "SELECT verdict, edge_verified FROM edge_verdicts WHERE version_id=?", (version_id,)
        ).fetchone()
        if verdict is None:
            # not yet in ledger -> research lane only
            if permission in ("ACTIVE", "REDUCED_CONFIDENCE"):
                raise ValueError(f"{version_id} has no verdict ledger row; cannot grant {permission}")
        else:
            v_verdict, v_verified = verdict
            # Fail-closed: QUARANTINE OR not edge_verified cannot hold an active posture
            if (v_verdict == "QUARANTINE" or (v_verified == 0 and v_verdict != "CANDIDATE")) and permission in ("ACTIVE", "REDUCED_CONFIDENCE"):
                raise ValueError(f"{version_id} is not edge-verified ({v_verdict}); cannot grant {permission}")
            if v_verified == 0 and permission == "ACTIVE":
                raise ValueError(f"{version_id} is not edge-verified ({v_verdict}); cannot grant ACTIVE")

        # Monotone non-increasing permission across prior events.
        last = conn.execute(
            "SELECT permission FROM edge_health_events WHERE version_id=? ORDER BY evaluated_at_mmt DESC LIMIT 1",
            (version_id,),
        ).fetchone()
        if last and _PERMISSION_LEVEL[permission] > _PERMISSION_LEVEL[last[0]]:
            raise ValueError(
                f"health auto-promote blocked: {last[0]} -> {permission} is not monotone non-increasing"
            )

        event_id = f"HE_{version_id}_{datetime.now(MMT).strftime('%Y%m%d%H%M%S%f')}"
        conn.execute(
            "INSERT INTO edge_health_events (event_id, version_id, evaluated_at_mmt, rolling_r_n50, rolling_pf, win_rate_z, regime_similarity, adwin_drift_flag, ph_drift_flag, health_state, permission, created_at_mmt) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                event_id,
                version_id,
                _now(),
                rolling_r_n50,
                rolling_pf,
                win_rate_z,
                regime_similarity,
                int(adwin_drift_flag),
                int(ph_drift_flag),
                health_state,
                permission,
                _now(),
            ),
        )

        # Optional hard demotion: DECAYED -> QUARANTINE via the human-gated txn runner.
        if demote:
            conn.rollback()  # health event must commit only if demotion succeeds
            import importlib.util

            spec = importlib.util.spec_from_file_location("execute_txn", _REGISTRY_DIR / "execute_txn.py")
            txn = importlib.util.module_from_spec(spec)
            assert spec.loader is not None
            spec.loader.exec_module(txn)
            txn.demote(conn, version_id, reviewer, reason or f"DECAYED: {health_state}", _now())
            # re-insert event after demotion
            conn.execute(
                "INSERT INTO edge_health_events (event_id, version_id, evaluated_at_mmt, rolling_r_n50, rolling_pf, win_rate_z, regime_similarity, adwin_drift_flag, ph_drift_flag, health_state, permission, created_at_mmt) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    event_id,
                    version_id,
                    _now(),
                    rolling_r_n50,
                    rolling_pf,
                    win_rate_z,
                    regime_similarity,
                    int(adwin_drift_flag),
                    int(ph_drift_flag),
                    health_state,
                    "PAUSED",
                    _now(),
                ),
            )
            permission = "PAUSED"

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    return event_id if "event_id" in locals() else ""


# ---------------- Guard summary ----------------
def guard_summary(db_path: Path) -> dict:
    conn = _conn(db_path)
    try:
        return {
            "noncompliant_hypotheses": conn.execute("SELECT COUNT(*) FROM v_noncompliant_hypotheses").fetchone()[0],
            "noncompliant_health": conn.execute("SELECT COUNT(*) FROM v_noncompliant_health").fetchone()[0],
            "health_permission_mismatch": conn.execute("SELECT COUNT(*) FROM v_health_permission_mismatch").fetchone()[0],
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
        bad = summary["noncompliant_hypotheses"] + summary["noncompliant_health"] + summary["health_permission_mismatch"]
        if bad:
            raise SystemExit(f"BLOCKED: {bad} noncompliant adaptive-edge rows")
        if summary["eligible_demo"] != 0:
            # research tables must never surface demo-eligible versions by themselves
            raise SystemExit("BLOCKED: adaptive-edge tables produced demo-eligible rows")


if __name__ == "__main__":
    main()