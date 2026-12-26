#!/usr/bin/env python3
"""Gate MT5 demo/live manifests against the edge registry promotion view.

A version may only reach a demo/live manifest after:
  1. A human set edge_verdicts.edge_verified = 1 and verdict = 'DEMO_APPROVED'
     and fail_closed_passed = 1 for that version;
  2. The registry view v_eligible_for_demo returns the version
     (positive OOS PF, FULL_YEAR PF >= 1.0, fail-closed passed).

This is the ONLY bridge between the registry and manifest generation:
agents must call gate_manifest(versions) before writing a manifest.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

REGISTRY_DB = Path(__file__).resolve().parent / "edge_registry.db"


def eligible_versions(db_path: Path | None = None) -> set[str]:
    """Return the set of version_ids currently eligible for demo/live manifests."""
    db = Path(db_path or REGISTRY_DB)
    if not db.exists():
        return set()
    conn = sqlite3.connect(str(db))
    try:
        rows = conn.execute("SELECT version_id FROM v_eligible_for_demo").fetchall()
        return {r[0] for r in rows}
    finally:
        conn.close()


def gate_manifest(versions: list[str], db_path: Path | None = None) -> dict:
    """Given a proposed manifest's version list, return what passes / is blocked."""
    allowed = eligible_versions(db_path)
    passed = [v for v in versions if v in allowed]
    blocked = [v for v in versions if v not in allowed]
    return {
        "passed": passed,
        "blocked": blocked,
        "allowed_set": sorted(allowed),
        "ok": not blocked,
    }


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Gate manifest versions against edge registry")
    parser.add_argument("--db", type=Path, default=REGISTRY_DB)
    parser.add_argument("--versions", nargs="+", required=True, help="proposed manifest version_ids")
    args = parser.parse_args(argv)

    result = gate_manifest(args.versions, args.db)
    if not result["ok"]:
        for v in result["blocked"]:
            print(f"BLOCKED {v} (not demo-eligible)")
        print(json.dumps(result, indent=2))
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())