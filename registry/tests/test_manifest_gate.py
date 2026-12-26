#!/usr/bin/env python3
"""Unit + CLI gate tests for registry/manifest_gate.py.

Each test builds an ISOLATED temporary SQLite database from edge_registry.sql
so the real edge_registry.db is never mutated.
"""

from __future__ import annotations

import importlib.util
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

REGISTRY_DIR = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REGISTRY_DIR / "edge_registry.sql"
GATE_PATH = REGISTRY_DIR / "manifest_gate.py"


def _load_gate_module():
    spec = importlib.util.spec_from_file_location("manifest_gate", GATE_PATH)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _seed_registry(db_path: Path) -> None:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    ts = "2026-12-26T16:51:00+06:30"
    conn.execute(
        "INSERT INTO strategies VALUES ('STRAT_TEST', 'Test Strategy', 'FX', 'EURUSD', 'M15', ?)",
        (ts,),
    )
    conn.executemany(
        """
        INSERT INTO strategy_versions (
            version_id, strategy_id, parent_version_id, semver_or_tag, mq5_path, mq5_sha256,
            entry_window_json, trigger_json, confirmation_json, trade_management_json,
            status, created_at_mmt
        ) VALUES (?, 'STRAT_TEST', NULL, 'v1', NULL, ?, '{}', '{}', '{}', '{}', 'AUDITED', ?)
        """,
        [
            ("VER_APPROVED", "a" * 64, ts),
            ("PivotEmaRsiScalper_v148", "b" * 64, ts),
            ("VER_NO_1Y", "c" * 64, ts),
            ("VER_LOW_OOS", "d" * 64, ts),
        ],
    )
    conn.execute(
        """
        INSERT INTO datasets VALUES
        ('DS_EURUSD_M15', 'MT5_VTMARKETS', 'EURUSD', 'M15', 'REAL_TICK', '2025-01-01', '2026-09-30', ?, 1.2)
        """,
        ("e" * 64,),
    )

    # Approved version: OOS PF > 1.0 and FULL_YEAR PF >= 1.0, edge_verified = 1
    conn.executemany(
        """
        INSERT INTO backtest_runs (
            run_id, version_id, dataset_id, source_type, split_role,
            artifact_path, artifact_sha256, total_trades, profit_factor,
            net_profit, max_dd_pct, expectancy_r, spread_sl_ratio,
            edge_verified, notes, ingested_at_mmt
        ) VALUES (?, ?, 'DS_EURUSD_M15', 'VBT', ?, '/tmp/art', ?, 120, ?, 500.0, 4.5, 0.35, 0.08, ?, 'seed', ?)
        """,
        [
            ("RUN_APP_OOS", "VER_APPROVED", "OOS", "1" * 64, 1.42, 1, ts),
            ("RUN_APP_1Y", "VER_APPROVED", "FULL_YEAR", "2" * 64, 1.18, 1, ts),
            ("RUN_PIV_OOS", "PivotEmaRsiScalper_v148", "OOS", "3" * 64, 1.30, 0, ts),
            ("RUN_PIV_1Y", "PivotEmaRsiScalper_v148", "FULL_YEAR", "4" * 64, 1.10, 0, ts),
            ("RUN_NO1Y_OOS", "VER_NO_1Y", "OOS", "5" * 64, 1.50, 1, ts),
            ("RUN_LOW_OOS", "VER_LOW_OOS", "OOS", "6" * 64, 0.85, 1, ts),
            ("RUN_LOW_1Y", "VER_LOW_OOS", "FULL_YEAR", "7" * 64, 1.20, 1, ts),
        ],
    )

    conn.executemany(
        """
        INSERT INTO edge_verdicts (
            version_id, edge_verified, verdict, fail_closed_passed,
            reviewed_by, evidence_run_ids_json, updated_at_mmt
        ) VALUES (?, ?, ?, ?, 'reviewer', '[]', ?)
        """,
        [
            ("VER_APPROVED", 1, "DEMO_APPROVED", 1, ts),
            ("PivotEmaRsiScalper_v148", 0, "QUARANTINE", 0, ts),
            ("VER_NO_1Y", 1, "DEMO_APPROVED", 1, ts),
            ("VER_LOW_OOS", 1, "DEMO_APPROVED", 1, ts),
        ],
    )
    conn.commit()
    conn.close()


def _run_gate_cli(db_path: Path, *versions: str) -> int:
    """Run the gate's main() in-process, returning its exit code (0 = pass)."""
    mod = _load_gate_module()
    return mod.main(["--db", str(db_path), "--versions", *versions])


def test_gate_allows_demo_approved_version(tmp_path: Path) -> None:
    db_path = tmp_path / "registry.db"
    _seed_registry(db_path)

    rc = _run_gate_cli(db_path, "VER_APPROVED")
    assert rc == 0, f"Expected pass, got rc={rc}"


def test_gate_blocks_quarantined_version(tmp_path: Path) -> None:
    db_path = tmp_path / "registry.db"
    _seed_registry(db_path)

    rc = _run_gate_cli(db_path, "PivotEmaRsiScalper_v148")
    assert rc != 0, "Quarantined PivotEmaRsiScalper_v148 must be blocked"


def test_gate_blocks_missing_version(tmp_path: Path) -> None:
    db_path = tmp_path / "registry.db"
    _seed_registry(db_path)

    rc = _run_gate_cli(db_path, "DOES_NOT_EXIST_V99")
    assert rc != 0, "Unknown version must fail closed"


def test_gate_blocks_batch_if_any_version_ineligible(tmp_path: Path) -> None:
    db_path = tmp_path / "registry.db"
    _seed_registry(db_path)

    rc = _run_gate_cli(db_path, "VER_APPROVED", "VER_NO_1Y")
    assert rc != 0, "Mixed batch containing missing 1Y evidence must fail closed"

    rc_low = _run_gate_cli(db_path, "VER_APPROVED", "VER_LOW_OOS")
    assert rc_low != 0, "Mixed batch containing OOS PF <= 1.0 must fail closed"


def test_gate_module_exposes_entrypoint() -> None:
    mod = _load_gate_module()
    assert hasattr(mod, "main")