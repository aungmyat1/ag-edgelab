#!/usr/bin/env python3
"""Tests for the Adaptive Edge Discovery & Decay Detection extension.

Isolated temp DB per test (edge_registry.sql + migration). Verifies the
two-key permission rule:
  1. Discovery != Verification — ML hypotheses need untouched holdout + OOS to
     be anything > DISCOVERY_ONLY; noncompliant ones surface in guard views.
  2. Health != Auto-Unpause — health events may only downgrade (monotone
     non-increasing permission); QUARANTINE can never get ACTIVE/REDUCED.
"""

from __future__ import annotations

import importlib.util
import sqlite3
from pathlib import Path

import pytest

REGISTRY_DIR = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REGISTRY_DIR / "edge_registry.sql"
MIGRATION_PATH = REGISTRY_DIR / "registry_migration_001_adaptive_edge.sql"
RASP_MIGRATION_PATH = REGISTRY_DIR / "migrate_rasp_schema.sql"
ADAPTIVE = REGISTRY_DIR / "adaptive_edge.py"


def _load_ae():
    spec = importlib.util.spec_from_file_location("adaptive_edge", ADAPTIVE)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _seed(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.executescript(MIGRATION_PATH.read_text(encoding="utf-8"))
    conn.executescript(RASP_MIGRATION_PATH.read_text(encoding="utf-8"))
    ts = "2026-12-26T17:10:00+06:30"
    conn.execute("INSERT INTO strategies VALUES ('S_T','T','FX','BTCUSD','M15',?)", (ts,))
    conn.execute(
        "INSERT INTO strategy_versions VALUES ('VER_X','S_T',NULL,'v1',NULL,?,NULL, '{}','{}','{}','{}','AUDITED',?)",
        ("a" * 64, ts),
    )
    conn.execute(
        "INSERT INTO datasets VALUES ('DS_X','MT5_VTMARKETS','BTCUSD','M15','REAL_TICK','2025-01-01','2026-09-30',?,1.2)",
        ("b" * 64,),
    )
    conn.execute(
        "INSERT INTO edge_verdicts (version_id,edge_verified,verdict,fail_closed_passed,reviewed_by,evidence_run_ids_json,updated_at_mmt) "
        "VALUES ('VER_X',0,'CANDIDATE',0,'reviewer','[]',?)",
        (ts,),
    )
    conn.commit()
    return conn


@pytest.fixture()
def conn(tmp_path: Path) -> sqlite3.Connection:
    c = _seed(tmp_path / "t.db")
    yield c
    c.close()


@pytest.fixture()
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "t.db"


COND = {"H1_EMA50_ALIGNED": True, "M5_SWEEP": True, "SPREAD_SL_LE_0.15": True}


# --- 1. Discovery != Verification ---
def test_hypothesis_starts_discovery_only(conn: sqlite3.Connection, db_path: Path) -> None:
    ae = _load_ae()
    p = db_path
    hid = ae.record_hypothesis(p, "VER_X", COND, "LIGHTGBM_SHAP", is_expectancy_r=0.22)
    row = conn.execute("SELECT gate_status, condition_spec_json FROM edge_discovery_hypotheses WHERE hypothesis_id=?", (hid,)).fetchone()
    assert row[0] == "DISCOVERY_ONLY"
    assert "H1_EMA50_ALIGNED" in row[1]



def test_hypothesis_hold_pass_requires_holdout_and_oos(conn: sqlite3.Connection, db_path: Path) -> None:
    ae = _load_ae()
    p = db_path
    # HOLD_PASS without holdout hash must raise
    with pytest.raises(ValueError, match="holdout_sha256"):
        ae.record_hypothesis(p, "VER_X", COND, "XGBOOST", gate_status="HOLD_PASS", wf_oos_expectancy_r=0.3)
    # HOLD_PASS without wf_oos must raise
    with pytest.raises(ValueError, match="wf_oos_expectancy_r"):
        ae.record_hypothesis(p, "VER_X", COND, "XGBOOST", gate_status="HOLD_PASS", holdout_sha256="c" * 64)
    # full HOLD_PASS inserts cleanly
    hid = ae.record_hypothesis(p, "VER_X", COND, "XGBOOST", wf_oos_expectancy_r=0.3, holdout_sha256="c" * 64, gate_status="HOLD_PASS")
    row = conn.execute("SELECT gate_status, holdout_sha256 FROM edge_discovery_hypotheses WHERE hypothesis_id=?", (hid,)).fetchone()
    assert row == ("HOLD_PASS", "c" * 64)
    # no noncompliance surfaced
    assert conn.execute("SELECT COUNT(*) FROM v_noncompliant_hypotheses").fetchone()[0] == 0


def test_hold_pass_without_holdout_hash_is_flagged(conn: sqlite3.Connection) -> None:
    """Directly insert a noncompliant HOLD_PASS row; guard view must surface it."""
    conn.execute(
        "INSERT INTO edge_discovery_hypotheses (hypothesis_id, version_id, condition_spec_json, discovery_source, is_expectancy_r, wf_oos_expectancy_r, holdout_sha256, gate_status, created_at_mmt) "
        "VALUES ('HY_BAD','VER_X','{}','LIGHTGBM_SHAP',0.1,0.2,NULL,'HOLD_PASS',?)",
        ("2026-12-26T17:10:00+06:30",),
    )
    conn.commit()
    n = conn.execute("SELECT COUNT(*) FROM v_noncompliant_hypotheses").fetchone()[0]
    assert n == 1


# --- 2. Health != Auto-Unpause ---
def test_health_downgrade_only(conn: sqlite3.Connection, db_path: Path) -> None:
    ae = _load_ae()
    p = db_path
    # unverified (CANDIDATE) allows HEALTHY telemetry; the SELECTOR never surfaces it.
    # But a HEALTHY record on an unverified version is a guard-view violation.
    hid = ae.record_health_event(p, "VER_X", "HEALTHY")
    row = conn.execute("SELECT health_state, adwin_drift_flag, ph_drift_flag FROM edge_health_events WHERE health_event_id=?", (hid,)).fetchone()
    assert row == ("HEALTHY", 0, 0)
    # guard flags HEALTHY on unverified (edge_verified=0)
    assert conn.execute("SELECT COUNT(*) FROM v_rasp_health_violations").fetchone()[0] == 1
    # downgrade to DECAYED is monotone-legal (same direction)
    hid2 = ae.record_health_event(p, "VER_X", "DECAYED", adwin_drift_flag=True, ph_drift_flag=True)
    row2 = conn.execute("SELECT health_state, adwin_drift_flag, ph_drift_flag FROM edge_health_events WHERE health_event_id=?", (hid2,)).fetchone()
    assert row2 == ("DECAYED", 1, 1)


def test_health_monotone_non_increasing(conn: sqlite3.Connection, db_path: Path) -> None:
    ae = _load_ae()
    p = db_path
    ae.record_health_event(p, "VER_X", "DECAYED")
    # DECAYED -> HEALTHY is an auto-recovery -> must be blocked
    with pytest.raises(ValueError, match="not monotone non-increasing"):
        ae.record_health_event(p, "VER_X", "HEALTHY")
    # DECAYED -> WARNING also blocked (still an upgrade on the ladder)
    with pytest.raises(ValueError, match="not monotone non-increasing"):
        ae.record_health_event(p, "VER_X", "WARNING")
    # second DECAYED is allowed (same level, not an upgrade)
    ae.record_health_event(p, "VER_X", "DECAYED")


def test_quarantine_cannot_get_active(conn: sqlite3.Connection, db_path: Path) -> None:
    ae = _load_ae()
    p = db_path
    conn.execute("UPDATE edge_verdicts SET verdict='QUARANTINE', edge_verified=0, fail_closed_passed=0 WHERE version_id='VER_X'")
    conn.commit()
    with pytest.raises(ValueError, match="QUARANTINE"):
        ae.record_health_event(p, "VER_X", "HEALTHY")
    with pytest.raises(ValueError, match="QUARANTINE"):
        ae.record_health_event(p, "VER_X", "WARNING")
    # DECAYED/UNKNOWN still allowed while quarantined (it is the terminal state)
    ae.record_health_event(p, "VER_X", "DECAYED")


def test_health_demote_runs_txn(conn: sqlite3.Connection, db_path: Path) -> None:
    """DECAYED with demote=True must call execute_txn.demote -> QUARANTINE verdict."""
    ae = _load_ae()
    p = db_path
    ae.record_health_event(p, "VER_X", "WARNING")
    ae.record_health_event(p, "VER_X", "DECAYED", demote=True, reason="drift confirmed")
    v = conn.execute("SELECT verdict, edge_verified, fail_closed_passed FROM edge_verdicts WHERE version_id='VER_X'").fetchone()
    assert v == ("QUARANTINE", 0, 0)
    assert not conn.execute("SELECT version_id FROM v_eligible_for_demo").fetchall()


def test_guard_summary_zero_noncompliance(conn: sqlite3.Connection, db_path: Path) -> None:
    ae = _load_ae()
    s = ae.guard_summary(db_path)
    assert s["noncompliant_hypotheses"] == 0
    assert s["rasp_health_violations"] == 0
    assert s["rasp_candidates"] == 0
    assert s["eligible_demo"] == 0


def test_rasp_health_violations_guard(conn: sqlite3.Connection, db_path: Path) -> None:
    """Directly insert a HEALTHY/WARNING event for an unverified version; guard view must flag it."""
    ae = _load_ae()
    p = db_path
    # VER_X is CANDIDATE/edge_verified=0 - force a violating health row directly
    conn.execute(
        "INSERT INTO edge_health_events (health_event_id, version_id, evaluated_at_utc, evaluated_at_mmt, window_trades, rolling_expectancy_r, rolling_pf, win_rate_z, regime_similarity, adwin_drift_flag, ph_drift_flag, exec_cost_ok, health_state, last_switch_utc, evidence_sha256) "
        "VALUES ('HE_BAD','VER_X','2026-12-26T10:00:00Z','2026-12-26T16:30:00+06:30',10,0.5,1.2,1.0,0.9,0,0,1,'HEALTHY',NULL,'%s')" % ("0" * 64),
    )
    conn.commit()
    assert conn.execute("SELECT COUNT(*) FROM v_rasp_health_violations").fetchone()[0] == 1
    # guard summary surfaces it
    s = ae.guard_summary(p)
    assert s["rasp_health_violations"] == 1