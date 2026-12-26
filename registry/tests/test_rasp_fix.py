#!/usr/bin/env python3
"""WP-RASP-FIX-01 regression tests.

Covers the review findings:
  P0-1  Guarded RASP migration — refuses to drop non-empty legacy tables.
  P0-2  RASP view fail-closed — stale snapshot and NULL spread must BLOCK.
  P1-1  Authoritative verification state — v_eligible_for_demo requires
        edge_verdicts.edge_verified = 1 (run flags are evidence metadata only).
  P1-2  Tests never mutate the committed registry DB (hash unchanged).
"""

from __future__ import annotations

import importlib.util
import shutil
import sqlite3
from pathlib import Path

import pytest

REGISTRY_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REGISTRY_DIR / "edge_registry.sql"
MIGRATION_PATH = REGISTRY_DIR / "migrate_rasp_schema.sql"
MIGRATE_RASPY = REGISTRY_DIR / "migrate_rasp.py"
DB_PATH = REGISTRY_DIR / "edge_registry.db"


def _load_migrate():
    spec = importlib.util.spec_from_file_location("migrate_rasp", MIGRATE_RASPY)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sha256(path: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _seed_legacy(db_path: Path, with_rows: bool) -> sqlite3.Connection:
    """Build a DB with the LEGACY adaptive-edge schema (old columns)."""
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    # legacy adaptive-edge migration (old schema)
    legacy = REGISTRY_DIR / "registry_migration_001_adaptive_edge.sql"
    conn.executescript(legacy.read_text(encoding="utf-8"))
    if with_rows:
        # need a strategy + dataset to satisfy FKs
        ts = "2026-12-26T17:00:00+06:30"
        conn.execute("INSERT INTO strategies VALUES ('S','T','FX','EURUSD','M15',?)", (ts,))
        conn.execute(
            "INSERT INTO strategy_versions VALUES ('VER_X','S',NULL,'v1',NULL,?,NULL, '{}','{}','{}','{}','AUDITED',?)",
            ("a" * 64, ts),
        )
        conn.execute(
            "INSERT INTO datasets VALUES ('DS_X','MT5_VTMARKETS','EURUSD','M15','REAL_TICK','2025-01-01','2026-09-30',?,1.2)",
            ("b" * 64,),
        )
        conn.execute(
            "INSERT INTO edge_health_events (event_id, version_id, evaluated_at_mmt, rolling_r_n50, rolling_pf, win_rate_z, regime_similarity, adwin_drift_flag, ph_drift_flag, health_state, permission, created_at_mmt) "
            "VALUES ('HE_1','VER_X',?,0.5,1.2,1.0,0.9,0,0,'HEALTHY','ACTIVE',?)",
            (ts, ts),
        )
        conn.commit()
    return conn


# --- P0-1: guarded migration ---
def test_migration_aborts_on_nonempty_legacy(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    _seed_legacy(db, with_rows=True)
    migrate = _load_migrate()
    with pytest.raises(RuntimeError, match="migrate/preserve"):
        migrate.apply_migration(db)
    # legacy table still intact (nothing dropped)
    conn = sqlite3.connect(str(db))
    n = conn.execute("SELECT COUNT(*) FROM edge_health_events").fetchone()[0]
    conn.close()
    assert n == 1


def test_migration_succeeds_on_empty_legacy(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    _seed_legacy(db, with_rows=False)
    migrate = _load_migrate()
    result = migrate.apply_migration(db)
    assert result["ok"] is True
    conn = sqlite3.connect(str(db))
    ddl = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='edge_health_events'"
    ).fetchone()[0]
    conn.close()
    assert "health_event_id" in ddl  # RASP schema applied


def test_migration_idempotent_second_run(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    _seed_legacy(db, with_rows=False)
    migrate = _load_migrate()
    migrate.apply_migration(db)
    # second run must also succeed (guarded: tables now RASP, empty)
    result = migrate.apply_migration(db)
    assert result["ok"] is True


# --- P0-2: RASP view fail-closed ---
def _seed_rasp_full(db_path: Path) -> sqlite3.Connection:
    """Seed a fully-eligible RASP candidate (fresh regime, known spread, healthy)."""
    from datetime import datetime, timedelta, timezone

    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.executescript(MIGRATION_PATH.read_text(encoding="utf-8"))
    ts = "2026-12-26T17:00:00+06:30"
    now_utc = (datetime.now(timezone.utc) - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")  # fresh (< 900s)
    conn.execute("INSERT INTO strategies VALUES ('S','T','FX','EURUSD','M15',?)", (ts,))
    conn.execute(
        "INSERT INTO strategy_versions VALUES ('VER_X','S',NULL,'v1',NULL,?,NULL, '{}','{}','{}','{}','AUDITED',?)",
        ("a" * 64, ts),
    )
    conn.execute(
        "INSERT INTO datasets VALUES ('DS_X','MT5_VTMARKETS','EURUSD','M15','REAL_TICK','2025-01-01','2026-09-30',?,1.2)",
        ("b" * 64,),
    )
    # regime eligibility rules: TRENDING allowed, 15% spread cap, 900s freshness
    conn.execute(
            "INSERT INTO regime_eligibility_rules (version_id, allowed_regimes_json, correlation_cluster, max_spread_to_sl_ratio, switch_cooldown_sec, max_snapshot_age_sec, max_health_age_sec, allow_warning_entries, updated_at_mmt) "
            "VALUES ('VER_X','[\"TRENDING\"]','CRYPTO_BETA',0.15,3600,900,3600,0,?)",
        (ts,),
    )
    # regime snapshot: fresh, known spread
    conn.execute(
        "INSERT INTO regime_snapshots (snapshot_id, dataset_id, symbol, timeframe, bar_time_utc, regime_label, regime_source, confidence_score, spread_to_sl_ratio, features_sha256, created_at_mmt) "
        "VALUES ('RS_1','DS_X','EURUSD','M15',?,'TRENDING','RULE_BASELINE',0.9,0.10,?,?)",
        (now_utc, "c" * 64, ts),
    )
    # health: healthy, no drift
    conn.execute(
        "INSERT INTO edge_health_events (health_event_id, version_id, evaluated_at_utc, evaluated_at_mmt, window_trades, rolling_expectancy_r, rolling_pf, win_rate_z, regime_similarity, adwin_drift_flag, ph_drift_flag, exec_cost_ok, health_state, last_switch_utc, evidence_sha256) "
        "VALUES ('HE_1','VER_X',?,?,50,0.5,1.2,1.0,0.9,0,0,1,'HEALTHY',NULL,?)",
        (now_utc, ts, "d" * 64),
    )
    # verdict: DEMO_APPROVED + edge_verified=1 + fail_closed_passed=1
    conn.execute(
        "INSERT INTO edge_verdicts (version_id, edge_verified, verdict, fail_closed_passed, reviewed_by, evidence_run_ids_json, updated_at_mmt) "
        "VALUES ('VER_X',1,'DEMO_APPROVED',1,'reviewer','[]',?)",
        (ts,),
    )
    # backtest evidence: OOS PF>1.0 + FULL_YEAR PF>=1.0, edge_verified=1
    conn.executemany(
        "INSERT INTO backtest_runs (run_id, version_id, dataset_id, source_type, split_role, artifact_path, artifact_sha256, total_trades, profit_factor, net_profit, max_dd_pct, expectancy_r, spread_sl_ratio, edge_verified, notes, ingested_at_mmt) "
        "VALUES (?,?,'DS_X','VBT',?, '/a',?,120,?,500,4.5,0.35,0.08,1,'seed',?)",
        [
            ("RUN_OOS", "VER_X", "OOS", "1" * 64, 1.42, ts),
            ("RUN_1Y", "VER_X", "FULL_YEAR", "2" * 64, 1.18, ts),
        ],
    )
    conn.commit()
    return conn


def test_rasp_eligible_with_fresh_known_inputs(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    conn = _seed_rasp_full(db)
    rows = conn.execute("SELECT version_id FROM v_rasp_eligible_candidates").fetchall()
    conn.close()
    assert rows == [("VER_X",)]


def test_rasp_blocks_stale_snapshot(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    conn = _seed_rasp_full(db)
    # make the regime snapshot 2 hours old (> 900s freshness)
    conn.execute(
        "UPDATE regime_snapshots SET bar_time_utc='2026-12-26T10:00:00Z' WHERE snapshot_id='RS_1'"
    )
    conn.commit()
    rows = conn.execute("SELECT version_id FROM v_rasp_eligible_candidates").fetchall()
    conn.close()
    assert rows == []  # stale -> BLOCKED


def test_rasp_blocks_null_spread(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    conn = _seed_rasp_full(db)
    conn.execute("UPDATE regime_snapshots SET spread_to_sl_ratio=NULL WHERE snapshot_id='RS_1'")
    conn.commit()
    rows = conn.execute("SELECT version_id FROM v_rasp_eligible_candidates").fetchall()
    conn.close()
    assert rows == []  # unknown spread -> BLOCKED


def test_rasp_blocks_missing_regime(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    conn = _seed_rasp_full(db)
    conn.execute("DELETE FROM regime_snapshots WHERE snapshot_id='RS_1'")
    conn.commit()
    rows = conn.execute("SELECT version_id FROM v_rasp_eligible_candidates").fetchall()
    conn.close()
    assert rows == []  # no regime -> BLOCKED


# --- P1-1: authoritative verification state ---
def test_eligible_requires_verdict_edge_verified(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    conn = _seed_rasp_full(db)
    # flip the authoritative verdict flag off (run flags stay 1)
    conn.execute("UPDATE edge_verdicts SET edge_verified=0 WHERE version_id='VER_X'")
    conn.commit()
    rows = conn.execute("SELECT version_id FROM v_eligible_for_demo").fetchall()
    conn.close()
    assert rows == []  # run-level flags alone must not promote


# --- P1-2: tests never mutate the committed DB ---
def test_source_db_unchanged_by_suite(tmp_path: Path) -> None:
    before = _sha256(DB_PATH)
    # run the guarded migration against a COPY, not the source
    copy = tmp_path / "copy.db"
    shutil.copy2(DB_PATH, copy)
    migrate = _load_migrate()
    migrate.apply_migration(copy)
    after = _sha256(DB_PATH)
    assert before == after


# --- WP-RASP-FIX-02: temporal integrity, dataset isolation, atomic migration ---
def test_rasp_blocks_future_timestamp(tmp_path: Path) -> None:
    """A regime snapshot in the future (negative age) must be BLOCKED."""
    from datetime import datetime, timedelta, timezone

    db = tmp_path / "t.db"
    conn = _seed_rasp_full(db)
    future = (datetime.now(timezone.utc) + timedelta(minutes=15)).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute("UPDATE regime_snapshots SET bar_time_utc=? WHERE snapshot_id='RS_1'", (future,))
    conn.commit()
    rows = conn.execute("SELECT version_id FROM v_rasp_eligible_candidates").fetchall()
    conn.close()
    assert rows == []  # future -> BLOCKED


def test_rasp_blocks_stale_health(tmp_path: Path) -> None:
    """An old HEALTHY health event (monitoring stopped) must be BLOCKED."""
    from datetime import datetime, timedelta, timezone

    db = tmp_path / "t.db"
    conn = _seed_rasp_full(db)
    old = (datetime.now(timezone.utc) - timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute("UPDATE edge_health_events SET evaluated_at_utc=? WHERE health_event_id='HE_1'", (old,))
    conn.commit()
    rows = conn.execute("SELECT version_id FROM v_rasp_eligible_candidates").fetchall()
    conn.close()
    assert rows == []  # stale health -> BLOCKED


def test_rasp_blocks_cross_dataset_regime(tmp_path: Path) -> None:
    """A regime snapshot from a DIFFERENT dataset must not qualify the candidate."""
    from datetime import datetime, timedelta, timezone

    db = tmp_path / "t.db"
    conn = _seed_rasp_full(db)
    # remove the candidate's own-dataset regime; only a foreign-dataset regime remains
    conn.execute("DELETE FROM regime_snapshots WHERE snapshot_id='RS_1'")
    ts = "2026-12-26T17:00:00+06:30"
    now_utc = (datetime.now(timezone.utc) - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        "INSERT INTO datasets VALUES ('DS_OTHER','BYBIT','EURUSD','M15','REAL_TICK','2025-01-01','2026-09-30',?,1.2)",
        ("e" * 64,),
    )
    conn.execute(
        "INSERT INTO regime_snapshots (snapshot_id, dataset_id, symbol, timeframe, bar_time_utc, regime_label, regime_source, confidence_score, spread_to_sl_ratio, features_sha256, created_at_mmt) "
        "VALUES ('RS_OTHER','DS_OTHER','EURUSD','M15',?,'TRENDING','RULE_BASELINE',0.9,0.10,?,?)",
        (now_utc, "f" * 64, ts),
    )
    conn.commit()
    rows = conn.execute("SELECT version_id FROM v_rasp_eligible_candidates").fetchall()
    conn.close()
    # the candidate's verified dataset is DS_X; DS_OTHER regime must not qualify it
    assert rows == []


def test_migration_rollback_on_injected_failure(tmp_path: Path) -> None:
    """Inject a failure mid-migration; DB must be restored from backup (atomic)."""
    db = tmp_path / "t.db"
    _seed_legacy(db, with_rows=False)
    migrate = _load_migrate()
    # snapshot functional state before
    conn0 = sqlite3.connect(str(db))
    before_tables = conn0.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    conn0.close()
    # force a failure by making the migration script invalid (append garbage)
    original = migrate.MIGRATION.read_text(encoding="utf-8")
    try:
        migrate.MIGRATION.write_text(original + "\nTHIS IS NOT VALID SQL;", encoding="utf-8")
        with pytest.raises(sqlite3.OperationalError):
            migrate.apply_migration(db)
    finally:
        migrate.MIGRATION.write_text(original, encoding="utf-8")
    # DB functionally restored: same tables as before (no partial RASP schema)
    conn = sqlite3.connect(str(db))
    after_tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    conn.close()
    assert after_tables == before_tables


def test_migration_creates_backup(tmp_path: Path) -> None:
    """A successful migration must leave a recoverable backup file."""
    db = tmp_path / "t.db"
    _seed_legacy(db, with_rows=False)
    migrate = _load_migrate()
    result = migrate.apply_migration(db)
    backup = Path(result["backup"])
    assert backup.exists()
    assert backup.stat().st_size > 0


# --- WP-RASP-FIX-02A: view query, WAL backup, deterministic dataset ---
def test_committed_view_queries_after_migration(tmp_path: Path) -> None:
    """Execute the ACTUAL committed migration, then QUERY the RASP view.

    (Not merely checking sqlite_master existence — the agent's P0 concern.)
    """
    db = tmp_path / "t.db"
    _seed_legacy(db, with_rows=False)
    migrate = _load_migrate()
    migrate.apply_migration(db)
    conn = sqlite3.connect(str(db))
    try:
        rows = conn.execute("SELECT * FROM v_rasp_eligible_candidates").fetchall()
        assert isinstance(rows, list)  # query executes without error
    finally:
        conn.close()


def test_backup_consistent_in_wal_mode(tmp_path: Path) -> None:
    """Backup via Connection.backup() must be consistent even in WAL mode."""
    db = tmp_path / "t.db"
    _seed_legacy(db, with_rows=False)
    # enable WAL
    conn = sqlite3.connect(str(db))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()
    conn.close()
    migrate = _load_migrate()
    result = migrate.apply_migration(db)
    backup = Path(result["backup"])
    # backup must be a valid, readable SQLite DB
    bconn = sqlite3.connect(str(backup))
    n = bconn.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()[0]
    bconn.close()
    assert n > 0


def test_recovery_restores_after_failure_wal(tmp_path: Path) -> None:
    """Injected failure in WAL mode must restore the DB to pre-migration state."""
    db = tmp_path / "t.db"
    _seed_legacy(db, with_rows=False)
    conn = sqlite3.connect(str(db))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.commit()
    conn.close()
    conn0 = sqlite3.connect(str(db))
    before_tables = conn0.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    conn0.close()
    migrate = _load_migrate()
    original = migrate.MIGRATION.read_text(encoding="utf-8")
    try:
        migrate.MIGRATION.write_text(original + "\nINVALID SQL HERE;", encoding="utf-8")
        with pytest.raises(sqlite3.OperationalError):
            migrate.apply_migration(db)
    finally:
        migrate.MIGRATION.write_text(original, encoding="utf-8")
    conn = sqlite3.connect(str(db))
    after_tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()
    conn.close()
    assert after_tables == before_tables


def test_verified_dataset_deterministic(tmp_path: Path) -> None:
    """Multiple OOS datasets must resolve to ONE deterministic dataset (most recent)."""
    from datetime import datetime, timedelta, timezone

    db = tmp_path / "t.db"
    conn = _seed_rasp_full(db)
    # add a second OOS run on a different dataset, more recent
    ts = "2026-12-26T17:00:00+06:30"
    now_utc = (datetime.now(timezone.utc) - timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        "INSERT INTO datasets VALUES ('DS_NEW','BYBIT','EURUSD','M15','REAL_TICK','2025-01-01','2026-09-30',?,1.2)",
        ("e" * 64,),
    )
    conn.execute(
        "INSERT INTO backtest_runs (run_id, version_id, dataset_id, source_type, split_role, artifact_path, artifact_sha256, total_trades, profit_factor, net_profit, max_dd_pct, expectancy_r, spread_sl_ratio, edge_verified, notes, ingested_at_mmt) "
        "VALUES ('RUN_OOS2','VER_X','DS_NEW','VBT','OOS', '/a',?,120,1.5,500,4.5,0.35,0.08,1,'seed',?)",
            ("f" * 64, "2026-12-26T18:00:00+06:30"),  # strictly newer than seed's 17:00
    )
    # regime snapshot on DS_NEW (fresh, matching)
    conn.execute(
        "INSERT INTO regime_snapshots (snapshot_id, dataset_id, symbol, timeframe, bar_time_utc, regime_label, regime_source, confidence_score, spread_to_sl_ratio, features_sha256, created_at_mmt) "
        "VALUES ('RS_NEW','DS_NEW','EURUSD','M15',?,'TRENDING','RULE_BASELINE',0.9,0.10,?,?)",
        (now_utc, "g" * 64, ts),
    )
    conn.commit()
    # deterministic: only ONE candidate row (no duplicate from multi-dataset)
    rows = conn.execute("SELECT version_id, evidence_dataset_id FROM v_rasp_eligible_candidates").fetchall()
    conn.close()
    assert len(rows) == 1
    assert rows[0][1] == "DS_NEW"  # most recent OOS dataset wins