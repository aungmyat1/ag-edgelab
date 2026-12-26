#!/usr/bin/env python3
"""Lifecycle tests for the promote/demote fail-closed transactions.

Each test builds an isolated temporary SQLite DB from edge_registry.sql and
runs execute_txn.promote / execute_txn.demote against it — the real
edge_registry.db is never touched.
"""

from __future__ import annotations

import importlib.util
import sqlite3
from pathlib import Path

import pytest

REGISTRY_DIR = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REGISTRY_DIR / "edge_registry.sql"
EXECUTE_TXN = REGISTRY_DIR / "execute_txn.py"


def _load_txn():
    spec = importlib.util.spec_from_file_location("execute_txn", EXECUTE_TXN)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _seed(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    ts = "2026-12-26T17:00:00+06:30"
    conn.execute("INSERT INTO strategies VALUES ('S','T','FX','EURUSD','M15',?)", (ts,))
    conn.execute(
        "INSERT INTO strategy_versions VALUES ('VER_X','S',NULL,'v1',NULL,?,NULL, '{}','{}','{}','{}','AUDITED',?)",
        ("a" * 64, ts),
    )
    conn.execute(
        "INSERT INTO datasets VALUES ('D','MT5_VTMARKETS','EURUSD','M15','REAL_TICK','2025-01-01','2026-09-30',?,1.2)",
        ("b" * 64,),
    )
    conn.executemany(
        """
        INSERT INTO backtest_runs (
            run_id, version_id, dataset_id, source_type, split_role,
            artifact_path, artifact_sha256, total_trades, profit_factor,
            net_profit, max_dd_pct, expectancy_r, spread_sl_ratio,
            edge_verified, notes, ingested_at_mmt
        ) VALUES (?,?, 'D','VBT',?, '/a',?,120,?,500,4.5,0.35,0.08,?, 'seed',?)
        """,
        [
            ("RUN_OOS", "VER_X", "OOS", "1" * 64, 1.42, 0, ts),
            ("RUN_1Y", "VER_X", "FULL_YEAR", "2" * 64, 1.18, 0, ts),
        ],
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


def test_promote_then_demote_lifecycle(conn: sqlite3.Connection) -> None:
    txn = _load_txn()
    ts = "2026-12-26T17:05:00+06:30"

    # promote
    txn.promote(conn, "VER_X", "Aung Myat", ts)
    assert conn.execute("SELECT version_id FROM v_eligible_for_demo").fetchall() == [("VER_X",)]
    v = conn.execute("SELECT edge_verified, verdict, fail_closed_passed FROM edge_verdicts WHERE version_id='VER_X'").fetchone()
    assert v == (1, "DEMO_APPROVED", 1)
    assert conn.execute("SELECT edge_verified FROM backtest_runs WHERE version_id='VER_X' AND edge_verified=1").fetchall() == [
        (1,),
        (1,),
    ]

    # demote
    txn.demote(conn, "VER_X", "Aung Myat", "Failed live/demo fail-closed spread or OOS drift check", ts)
    assert conn.execute("SELECT version_id FROM v_eligible_for_demo").fetchall() == []
    v = conn.execute("SELECT edge_verified, verdict, fail_closed_passed FROM edge_verdicts WHERE version_id='VER_X'").fetchone()
    assert v == (0, "QUARANTINE", 0)
    assert conn.execute("SELECT edge_verified FROM backtest_runs WHERE version_id='VER_X' AND edge_verified=0").fetchall() == [
        (0,),
        (0,),
    ]
    # provenance snapshot retained
    ev = conn.execute("SELECT evidence_run_ids_json FROM edge_verdicts WHERE version_id='VER_X'").fetchone()[0]
    assert "demoted_from" in ev and "reason" in ev and "prior_evidence_run_ids" in ev


def test_promote_blocks_without_evidence(conn: sqlite3.Connection) -> None:
    txn = _load_txn()
    conn.execute(
        "INSERT INTO strategy_versions VALUES ('VER_NOEV','S',NULL,'v1',NULL,?,NULL, '{}','{}','{}','{}','AUDITED',?)",
        ("c" * 64, "2026-12-26T17:00:00+06:30"),
    )
    conn.execute(
        "INSERT INTO edge_verdicts (version_id,edge_verified,verdict,fail_closed_passed,reviewed_by,evidence_run_ids_json,updated_at_mmt) "
        "VALUES ('VER_NOEV',0,'CANDIDATE',0,'reviewer','[]',?)",
        ("2026-12-26T17:00:00+06:30",),
    )
    conn.commit()
    with pytest.raises(RuntimeError, match="Promotion blocked"):
        txn.promote(conn, "VER_NOEV", "Aung Myat", "2026-12-26T17:05:00+06:30")
    # rollback made: still not eligible
    assert conn.execute("SELECT COUNT(*) FROM v_eligible_for_demo").fetchone()[0] == 0


def test_demote_blocks_missing_version(conn: sqlite3.Connection) -> None:
    txn = _load_txn()
    with pytest.raises(RuntimeError, match="Demotion aborted"):
        txn.demote(conn, "NOPE", "Aung Myat", "r", "2026-12-26T17:05:00+06:30")


def test_demote_preserves_runs_rows(conn: sqlite3.Connection) -> None:
    """Demotion must not delete evidence rows — it only clears edge_verified."""
    txn = _load_txn()
    before = conn.execute("SELECT COUNT(*) FROM backtest_runs WHERE version_id='VER_X'").fetchone()[0]
    txn.promote(conn, "VER_X", "Aung Myat", "2026-12-26T17:05:00+06:30")
    txn.demote(conn, "VER_X", "Aung Myat", "r", "2026-12-26T17:06:00+06:30")
    after = conn.execute("SELECT COUNT(*) FROM backtest_runs WHERE version_id='VER_X'").fetchone()[0]
    assert before == after == 2