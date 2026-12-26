#!/usr/bin/env python3
"""migrate_rasp.py — Guarded, atomic runner for migrate_rasp_schema.sql.

Fail-closed migration (WP-RASP-FIX-02):
  1. Takes a recoverable backup of the target DB before any change.
  2. Acquires a write lock (BEGIN IMMEDIATE) BEFORE checking legacy tables.
  3. Checks legacy adaptive-edge tables are EMPTY under the same transaction.
  4. Applies the migration SQL statement-by-statement (NOT executescript, which
     can auto-commit) inside the explicit transaction.
  5. Verifies the RASP view exists; COMMIT only on full success, else ROLLBACK.
  6. On failure, restores from the backup so the DB is never left partial.

This is the SINGLE approved migration entry point. Directly executing
migrate_rasp_schema.sql is prohibited (it contains DROP TABLE).

Usage:
    python migrate_rasp.py --db registry/edge_registry.db [--backup-dir DIR]
"""

from __future__ import annotations

import argparse
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path

_REGISTRY_DIR = Path(__file__).resolve().parent
MIGRATION = _REGISTRY_DIR / "migrate_rasp_schema.sql"

LEGACY_TABLES = ("edge_health_events", "regime_snapshots", "regime_eligibility_rules")


def _now_tag() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def backup_db(db_path: Path, backup_dir: Path | None = None) -> Path:
    """Create a CONSISTENT SQLite online backup via Connection.backup().

    Unlike shutil.copy2, this is safe when the DB is active or in WAL mode:
    it copies the database content through the SQLite backup API, which
    produces a consistent snapshot even under concurrent writers.
    """
    backup_dir = backup_dir or db_path.parent
    backup_dir.mkdir(parents=True, exist_ok=True)
    backup = backup_dir / f"{db_path.stem}.pre_migrate_{_now_tag()}.db"
    src = sqlite3.connect(str(db_path))
    dst = sqlite3.connect(str(backup))
    try:
        src.backup(dst)  # SQLite online backup API (WAL-safe, consistent)
    finally:
        dst.close()
        src.close()
    return backup


def _split_statements(script: str) -> list[str]:
    """Split SQL on ';' dropping full-line comments (keeps inline text).

    Comments are stripped BEFORE splitting so a ';' inside a comment cannot
    fragment a statement.
    """
    no_comments = "\n".join(
        l for l in script.splitlines() if not l.strip().startswith("--")
    )
    out = []
    for raw in no_comments.split(";"):
        cleaned = raw.strip()
        if cleaned:
            out.append(cleaned)
    return out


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


def _restore_from_backup(backup: Path, db_path: Path) -> None:
    """Restore the DB from a backup via the SQLite backup API."""
    src = sqlite3.connect(str(backup))
    dst = sqlite3.connect(str(db_path))
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


def apply_migration(db_path: Path, backup_dir: Path | None = None) -> dict:
    """Run the guarded migration atomically. Returns summary dict."""
    backup = backup_db(db_path, backup_dir)
    conn = sqlite3.connect(str(db_path))
    try:
        # Write lock acquired BEFORE the guard check — same transaction as DDL.
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("BEGIN IMMEDIATE;")
        try:
            guard_legacy_empty(conn)
            script = MIGRATION.read_text(encoding="utf-8")
            for stmt in _split_statements(script):
                upper = stmt.lstrip().upper()
                if upper.startswith(("PRAGMA", "BEGIN", "COMMIT")):
                    continue  # transaction handled here
                conn.execute(stmt)
            # verify the RASP view exists
            view = conn.execute(
                "SELECT COUNT(*) FROM sqlite_master WHERE type='view' AND name='v_rasp_eligible_candidates'"
            ).fetchone()[0]
            if not view:
                raise RuntimeError("migration applied but v_rasp_eligible_candidates missing")
            conn.execute("COMMIT;")
        except Exception:
            conn.execute("ROLLBACK;")
            raise
        return {"ok": True, "view_present": True, "backup": str(backup)}
    except Exception:
        # restore from backup via the SQLite backup API (safe with open conn)
        try:
            conn.execute("ROLLBACK;")
        except sqlite3.OperationalError:
            pass
        conn.close()
        _restore_from_backup(backup, db_path)
        raise
    finally:
        try:
            conn.close()
        except Exception:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Guarded, atomic RASP schema migration")
    parser.add_argument("--db", type=Path, default=_REGISTRY_DIR / "edge_registry.db")
    parser.add_argument("--backup-dir", type=Path, default=None)
    args = parser.parse_args()
    result = apply_migration(args.db, args.backup_dir)
    print(result)


if __name__ == "__main__":
    main()