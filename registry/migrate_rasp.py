#!/usr/bin/env python3
"""migrate_rasp.py — Guarded runner for migrate_rasp_schema.sql.

Fail-closed migration:
  1. Opens the target DB read-write.
  2. Checks that the legacy adaptive-edge tables (edge_health_events,
     regime_snapshots) are EMPTY before allowing the DROP+recreate.
  3. If either is non-empty, ABORTS without touching the DB.
  4. Applies the migration script and verifies the RASP view exists.

Usage:
    python migrate_rasp.py --db registry/edge_registry.db
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

_REGISTRY_DIR = Path(__file__).resolve().parent
MIGRATION = _REGISTRY_DIR / "migrate_rasp_schema.sql"

LEGACY_TABLES = ("edge_health_events", "regime_snapshots")


def guard_legacy_empty(conn: sqlite3.Connection) -> None:
    """Abort if any legacy table exists with rows (would be destroyed by DROP)."""
    for table in LEGACY_TABLES:
        exists = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name=?", (table,)
        ).fetchone()[0]
        if not exists:
            continue
        n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        if n > 0:
            raise RuntimeError(
                f"RASP migration aborted: {table} has {n} rows; migrate/preserve them first"
            )


def apply_migration(db_path: Path) -> dict:
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        guard_legacy_empty(conn)
        script = MIGRATION.read_text(encoding="utf-8")
        conn.executescript(script)
        conn.commit()
        # verify the RASP view exists
        view = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='view' AND name='v_rasp_eligible_candidates'"
        ).fetchone()[0]
        if not view:
            raise RuntimeError("migration applied but v_rasp_eligible_candidates missing")
        return {"ok": True, "view_present": True}
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Guarded RASP schema migration")
    parser.add_argument("--db", type=Path, default=_REGISTRY_DIR / "edge_registry.db")
    args = parser.parse_args()
    result = apply_migration(args.db)
    print(result)


if __name__ == "__main__":
    main()