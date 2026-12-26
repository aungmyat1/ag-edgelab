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
    ts = "2026-12-26T17:10:00+06:30"
    conn.execute("INSERT INTO strategies VALUES ('S_T','T','FX','BTCUSD','M15',?)", (ts,))
    conn.execute(
        "INSERT INTO strategy_versions VALUES ('VER_X','S_T',NULL,'v1',NULL,?, '{}','{}','{}','{}','AUDITED',?)",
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
    # upgrade attempt on unverified (CANDIDATE, edge_verified=0) version must be blocked
    with pytest.raises(ValueError, match="cannot grant"):
        ae.record_health_event(p, "VER_X", "HEALTHY", "ACTIVE")
    # downgrade to PAUSED is fine even without verified ledger
    hid = ae.record_health_event(p, "VER_X", "DECAYED", "PAUSED", adwin_drift_flag=True, ph_drift_flag=True)
    row = conn.execute("SELECT health_state, permission, adwin_drift_flag, ph_drift_flag FROM edge_health_events WHERE event_id=?", (hid,)).fetchone()
    assert row == ("DECAYED", "PAUSED", 1, 1)


def test_health_monotone_non_increasing(conn: sqlite3.Connection, db_path: Path) -> None:
    ae = _load_ae()
    p = db_path
    ae.record_health_event(p, "VER_X", "DECAYED", "PAUSED")
    # PAUSED -> ACTIVE is an auto-promote -> must be blocked
    # decoupling runs first on an unverified version; either error means blocked
    with pytest.raises(ValueError, match="cannot grant|not monotone"):
        ae.record_health_event(p, "VER_X", "HEALTHY", "ACTIVE")
    # PAUSED -> REDUCED_CONFIDENCE is still a downgrade-ish on the ladder? No:
    # REDUCED_CONFIDENCE(2) > PAUSED(1) -> blocked as auto-promote
    with pytest.raises(ValueError, match="cannot grant|monotone"):
        ae.record_health_event(p, "VER_X", "WARNING", "REDUCED_CONFIDENCE")


def test_quarantine_cannot_get_active(conn: sqlite3.Connection, db_path: Path) -> None:
    ae = _load_ae()
    p = db_path
    conn.execute("UPDATE edge_verdicts SET verdict='QUARANTINE', edge_verified=0, fail_closed_passed=0 WHERE version_id='VER_X'")
    conn.commit()
    with pytest.raises(ValueError, match="QUARANTINE"):
        ae.record_health_event(p, "VER_X", "HEALTHY", "ACTIVE")
    with pytest.raises(ValueError, match="QUARANTINE"):
        ae.record_health_event(p, "VER_X", "WARNING", "REDUCED_CONFIDENCE")


def test_health_demote_runs_txn(conn: sqlite3.Connection, db_path: Path) -> None:
    """DECAYED with demote=True must call execute_txn.demote -> QUARANTINE verdict."""
    ae = _load_ae()
    p = db_path
    # give VER_X verdict first (so demote has a row to update)
    ae.record_health_event(p, "VER_X", "WARNING", "REDUCED_CONFIDENCE")  # research lane allows downgrade
    ae.record_health_event(p, "VER_X", "DECAYED", "PAUSED", demote=True, reason="drift confirmed")
    v = conn.execute("SELECT verdict, edge_verified, fail_closed_passed FROM edge_verdicts WHERE version_id='VER_X'").fetchone()
    assert v == ("QUARANTINE", 0, 0)
    assert not conn.execute("SELECT version_id FROM v_eligible_for_demo").fetchall()


def test_guard_summary_zero_noncompliance(conn: sqlite3.Connection, db_path: Path) -> None:
    ae = _load_ae()
    s = ae.guard_summary(db_path)
    assert s["noncompliant_hypotheses"] == 0
    assert s["noncompliant_health"] == 0
    assert s["health_permission_mismatch"] == 0
    assert s["eligible_demo"] == 0