#!/usr/bin/env python3
"""execute_txn.py — Fail-closed runner for registry promotion/demotion SQL.

SQLite has no general `RAISE(ABORT)` outside trigger programs, so the
pre/post-flight assertions in the .sql templates are enforced here:
  1. Strip leading `--` comments, split statements on `;`.
  2. Execute each statement with the bound parameters.
  3. After execution, run the Python-side assertions (fail-closed).
  4. COMMIT only if every assertion passes, otherwise ROLLBACK and raise.

Usage:
    python execute_txn.py --sql promote_demo_approved.sql --db edge_registry.db \
        --version ST_ASIAN_SWEEP_5R_V1 --reviewer "Aung Myat"
    python execute_txn.py --sql demote_to_quarantine.sql --db edge_registry.db \
        --version ST_ASIAN_SWEEP_5R_V1 --reviewer "Aung Myat" --reason "spread drift"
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


def strip_comments_and_split(script: str) -> list[str]:
    """Split SQL on ';' and drop full-line -- comments (keeps inline text)."""
    out = []
    for raw in script.split(";"):
        cleaned = "\n".join(l for l in raw.splitlines() if not l.strip().startswith("--")).strip()
        if cleaned:
            out.append(cleaned)
    return out


def run_sql_script(
    conn: sqlite3.Connection,
    script: str,
    params: dict,
) -> list[dict]:
    """Execute statements, returning per-statement first-row results."""
    results = []
    for stmt in strip_comments_and_split(script):
        upper = stmt.lstrip().upper()
        if upper.startswith(("PRAGMA", "BEGIN", "COMMIT")):
            conn.execute(stmt)
            continue
        cur = conn.execute(stmt, params)
        cols = [d[0] for d in cur.description or []]
        row = cur.fetchone()
        results.append(dict(zip(cols, row)) if cols and row else {})
    return results


def assertion_fail(conn: sqlite3.Connection, msg: str) -> None:
    conn.rollback()
    raise RuntimeError(msg)


def promote(
    conn: sqlite3.Connection,
    version_id: str,
    reviewer: str,
    updated_at_mmt: str,
) -> None:
    """promote_demo_approved.sql fail-closed runner.

    Pre-flight (step 1) and post-flight (step 4) RAISE(ABORT) checks are
    re-implemented in Python and ROLLBACK on failure.
    """
    script_path = _REGISTRY_DIR / "promote_demo_approved.sql"
    script = script_path.read_text(encoding="utf-8")
    params = {"version_id": version_id, "reviewer": reviewer, "updated_at_mmt": updated_at_mmt}

    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("BEGIN IMMEDIATE;")
    try:
        # pre-flight: version exists
        exists = conn.execute(
            "SELECT COUNT(*) FROM strategy_versions WHERE version_id=?", (version_id,)
        ).fetchone()[0]
        if not exists:
            assertion_fail(conn, f"Promotion blocked: version {version_id} not found")

        # pre-flight: at least one OOS run PF>1.0 and one FULL_YEAR run PF>=1.0
        oos = conn.execute(
            "SELECT COUNT(*) FROM backtest_runs WHERE version_id=? AND split_role='OOS' AND profit_factor > 1.0",
            (version_id,),
        ).fetchone()[0]
        fy = conn.execute(
            "SELECT COUNT(*) FROM backtest_runs WHERE version_id=? AND split_role='FULL_YEAR' AND profit_factor >= 1.0",
            (version_id,),
        ).fetchone()[0]
        if oos < 1 or fy < 1:
            assertion_fail(
                conn,
                f"Promotion blocked: missing OOS PF>1.0 ({oos}) or FULL_YEAR PF>=1.0 ({fy}) evidence for {version_id}",
            )

        # execute remaining SQL statements (steps 2-3) with params
        for stmt in strip_comments_and_split(script):
            upper = stmt.lstrip().upper()
            if upper.startswith(("PRAGMA", "BEGIN", "COMMIT", "SELECT", "WITH")):
                continue  # pre/post-flight SELECT/WITH handled in Python
            conn.execute(stmt, params)

        # post-flight: must surface in v_eligible_for_demo
        eligible = conn.execute(
            "SELECT COUNT(*) FROM v_eligible_for_demo WHERE version_id=?", (version_id,)
        ).fetchone()[0]
        if not eligible:
            assertion_fail(conn, f"Promotion failed: {version_id} not in v_eligible_for_demo")

        conn.execute("COMMIT;")
    except Exception:
        conn.rollback()
        raise


def demote(
    conn: sqlite3.Connection,
    version_id: str,
    reviewer: str,
    reason: str,
    updated_at_mmt: str,
) -> None:
    """demote_to_quarantine.sql fail-closed runner."""
    script_path = _REGISTRY_DIR / "demote_to_quarantine.sql"
    script = script_path.read_text(encoding="utf-8")
    params = {
        "version_id": version_id,
        "reviewer": reviewer,
        "reason": reason,
        "updated_at_mmt": updated_at_mmt,
    }

    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("BEGIN IMMEDIATE;")
    try:
        exists = conn.execute(
            "SELECT COUNT(*) FROM strategy_versions WHERE version_id=?", (version_id,)
        ).fetchone()[0]
        if not exists:
            assertion_fail(conn, f"Demotion aborted: version {version_id} not found")

        for stmt in strip_comments_and_split(script):
            upper = stmt.lstrip().upper()
            if upper.startswith(("PRAGMA", "BEGIN", "COMMIT", "SELECT", "WITH")):
                continue
            conn.execute(stmt, params)

        # post-flight: must NOT be eligible anymore
        eligible = conn.execute(
            "SELECT COUNT(*) FROM v_eligible_for_demo WHERE version_id=?", (version_id,)
        ).fetchone()[0]
        if eligible:
            assertion_fail(conn, f"Demotion failed: {version_id} still present in v_eligible_for_demo")

        conn.execute("COMMIT;")
    except Exception:
        conn.rollback()
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Fail-closed runner for registry promotion/demotion transactions")
    parser.add_argument("--sql", choices=("promote_demo_approved.sql", "demote_to_quarantine.sql"), required=True)
    parser.add_argument("--db", type=Path, default=_REGISTRY_DIR / "edge_registry.db")
    parser.add_argument("--version", required=True)
    parser.add_argument("--reviewer", default="system")
    parser.add_argument("--reason", default="")
    parser.add_argument("--dry-run", action="store_true", help="run in a throwaway copy; no write to real DB")
    args = parser.parse_args()

    db = args.db
    if args.dry_run:
        import tempfile

        tmp = Path(tempfile.gettempdir()) / f"txn_dryrun_{datetime.now(MMT).strftime('%H%M%S')}.db"
        shutil_copy(db, tmp)
        db = tmp

    conn = sqlite3.connect(str(db))
    ts = datetime.now(MMT).isoformat(timespec="seconds")
    try:
        if args.sql == "promote_demo_approved.sql":
            promote(conn, args.version, args.reviewer, ts)
        else:
            demote(conn, args.version, args.reviewer, args.reason, ts)
        print(json.dumps({"ok": True, "sql": args.sql, "version": args.version, "ts": ts}))
    except RuntimeError as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        raise SystemExit(1)
    finally:
        conn.close()


def shutil_copy(src: Path, dst: Path) -> None:
    import shutil

    shutil.copy2(src, dst)


if __name__ == "__main__":
    main()