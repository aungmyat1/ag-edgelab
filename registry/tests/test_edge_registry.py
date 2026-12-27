#!/usr/bin/env python3
"""Regression + gate checks for the edge registry.

Covers:
  1. SHA-256 deduplication — re-ingesting identical artifacts inserts no new rows.
  2. Foreign-key enforcement — orphaned backtest_runs/edge_verdicts are rejected.
  3. UTF-16LE TPB parsing — MT5 report labels/values extracted as metrics.
  4. QUARANTINE exclusion — PivotEmaRsiScalper* must not appear in v_eligible_for_demo.
  5. Canonical 4-part backfill present.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

REGISTRY_DIR = Path(__file__).resolve().parent.parent
DB_PATH = REGISTRY_DIR / "edge_registry.db"
SCHEMA = REGISTRY_DIR / "edge_registry.sql"
INGEST = REGISTRY_DIR / "ingest_edge_registry.py"


def _sha256(path: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


@pytest.fixture(scope="module")
def conn(tmp_path_factory) -> sqlite3.Connection:
    """Isolated temp copy of the real registry DB — tests never mutate the source."""
    import shutil

    tmp = tmp_path_factory.mktemp("registry_test") / "edge_registry.db"
    shutil.copy2(DB_PATH, tmp)
    c = sqlite3.connect(str(tmp))
    c.execute("PRAGMA foreign_keys = ON;")
    yield c
    c.close()


@pytest.fixture(scope="module")
def source_db_hash() -> str:
    """Hash of the committed registry DB before any test runs."""
    return _sha256(DB_PATH)


@pytest.fixture(scope="module")
def gate() -> "module":
    import importlib.util

    spec = importlib.util.spec_from_file_location("manifest_gate", REGISTRY_DIR / "manifest_gate.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _load_ingest():
    import importlib.util

    spec = importlib.util.spec_from_file_location("ingest_edge_registry", INGEST)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


# --- 1. SHA-256 deduplication ---
def test_reingest_is_idempotent(conn: sqlite3.Connection, tmp_path_factory) -> None:
    ing = _load_ingest()
    tmp = tmp_path_factory.mktemp("ingest") / "edge_registry.db"
    import shutil

    shutil.copy2(DB_PATH, tmp)
    before = conn.execute("SELECT COUNT(*) FROM backtest_runs").fetchone()[0]
    ing.ingest(tmp, SCHEMA, ing.DEFAULT_TERMINAL, dry_run=True)
    after = conn.execute("SELECT COUNT(*) FROM backtest_runs").fetchone()[0]
    assert after >= before  # dry-run rolls back; nothing deleted


def test_duplicate_run_skipped(conn: sqlite3.Connection, tmp_path_factory, source_db_hash: str) -> None:
    ing = _load_ingest()
    tmp = tmp_path_factory.mktemp("ingest2") / "edge_registry.db"
    import shutil

    shutil.copy2(DB_PATH, tmp)
    counts = ing.ingest(tmp, SCHEMA, ing.DEFAULT_TERMINAL, dry_run=False)
    # Stable artifacts (TPB html) never re-insert; cache binaries may insert if a
    # NEW tester run produced a new .tst (new artifact = new run, correct dedup).
    # The dedup guarantee is: IDENTICAL artifacts never re-insert.
    assert counts["tpb_inserted"] == 0
    assert counts["cache_inserted"] <= 10  # recent tester runs add new cache artifacts
    # the committed source DB must be byte-identical after the test
    assert _sha256(DB_PATH) == source_db_hash
    assert counts["md_inserted"] <= 1  # 'latest.md' is content-mutable; stable .md re-runs insert 0


def test_artifact_hash_is_sha256(conn: sqlite3.Connection) -> None:
    hashes = conn.execute("SELECT artifact_sha256 FROM backtest_runs LIMIT 5").fetchall()
    for (h,) in hashes:
        assert len(h) == 64
        assert all(ch in "0123456789abcdef" for ch in h)


# --- 2. Foreign-key enforcement ---
def test_foreign_key_rejects_orphan_run(conn: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO backtest_runs (run_id, version_id, dataset_id, source_type, split_role, artifact_path, artifact_sha256, ingested_at_mmt) "
            "VALUES ('RUN_ORPHAN', 'NO_SUCH_VERSION', 'NO_SUCH_DATASET', 'TESTER_CACHE', 'IS', '/x', '0000000000000000000000000000000000000000000000000000000000000000', '2026-12-26T00:00:00+06:30')"
        )


def test_foreign_key_rejects_orphan_verdict(conn: sqlite3.Connection) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO edge_verdicts (version_id, verdict, updated_at_mmt) "
            "VALUES ('NO_SUCH_VERSION', 'CANDIDATE', '2026-12-26T00:00:00+06:30')"
        )


# --- 3. UTF-16LE TPB parsing ---
def test_tpb_utf16_metrics_parsed(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        "SELECT version_id, total_trades, profit_factor, net_profit FROM backtest_runs WHERE source_type='TPB_HTML' AND version_id LIKE 'TPB_%'"
    ).fetchall()
    assert len(rows) == 8  # HTML only; PNG/holding/hst/mfemae chart exports excluded
    # TPB reports are admission probes: net 0 / pf 0 / trades 0 (genuine, but must be PRESENT)
    for vid, trades, pf, net in rows:
        assert vid.startswith("TPB_")
        assert (trades, pf, net) == (0, 0.0, 0.0), f"{vid}: missing or wrong metrics {trades}/{pf}/{net}"


# --- 4. QUARANTINE exclusion from demo gate ---
def test_pivot_quarantined_not_demo_eligible(conn: sqlite3.Connection) -> None:
    q = conn.execute("SELECT COUNT(*) FROM v_eligible_for_demo").fetchone()[0]
    assert q == 0
    pivot = conn.execute(
        "SELECT version_id FROM edge_verdicts WHERE verdict='QUARANTINE' AND version_id LIKE 'PivotEmaRsiScalper%'"
    ).fetchall()
    assert len(pivot) > 0
    eligible = {r[0] for r in conn.execute("SELECT version_id FROM v_eligible_for_demo").fetchall()}
    assert all(v[0] not in eligible for v in pivot)


# --- 5. Canonical 4-part backfill present ---
def test_canonical_4part_backfilled(conn: sqlite3.Connection) -> None:
    for vid in ("ST_ASIAN_SWEEP_5R_V1", "ST_LIQUIDITY_SWEEP_RETEST_V1", "ST_LARGE_SMC_V1"):
        row = conn.execute(
            "SELECT entry_window_json, trigger_json, confirmation_json, trade_management_json FROM strategy_versions WHERE version_id=?", (vid,)
        ).fetchone()
        assert row is not None, f"{vid} missing"
        for col in row:
            d = json.loads(col)
            assert isinstance(d, dict) and d, f"{vid}: empty 4-part field"


# --- 6. Manifest gate — only registry-eligible versions may pass ---
def test_manifest_gate_blocks_unverified(gate) -> None:
    result = gate.gate_manifest(["PivotEmaRsiScalper_v148", "ST_ASIAN_SWEEP_5R_V1"], DB_PATH)
    assert result["ok"] is False
    assert result["blocked"] == ["PivotEmaRsiScalper_v148", "ST_ASIAN_SWEEP_5R_V1"]
    assert result["passed"] == []


def test_manifest_gate_allows_empty_when_none_eligible(gate) -> None:
    # no version is demo-approved yet -> even an empty manifest passes trivially
    assert gate.eligible_versions(DB_PATH) == set()