"""Opt-in WP2.1 smoke runner. A network flag never grants data-role authority."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ag_edgelab.data.authority.sources.bybit_validation import (
    FixtureAuthorizationBlocked, blocked_manifest, run_validation)
from ag_edgelab.data.fingerprint import canonical_json


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--public-network", action="store_true", help="explicit opt-in; registration still required")
    p.add_argument("--cache-root", type=Path, required=True, help="CAS outside any Git worktree")
    p.add_argument("--report", type=Path, required=True, help="small manifest; raw bytes remain in external CAS")
    args = p.parse_args(argv)
    fixture = json.loads((ROOT / "config/validation/bybit_wp21_fixture.json").read_text(encoding="utf-8"))
    authority = json.loads((ROOT / "config/governance/oos_access_log.json").read_text(encoding="utf-8"))
    try:
        result = run_validation(fixture, authority, args.cache_root, network_opt_in=args.public_network)
        exit_code = 0 if result["status"] == "VALIDATED_NOT_ADMITTED" else 1
    except FixtureAuthorizationBlocked as exc:
        result = blocked_manifest(fixture, str(exc), opt_in=args.public_network)
        exit_code = 3
    except Exception as exc:
        # A failed real run must never be represented as empty successful data.
        result = blocked_manifest(fixture, f"{type(exc).__name__}: {exc}", opt_in=args.public_network)
        result.update(status="FAILED", http_attempts=None, observations_retrieved=None,
                      reason="acquisition validation failed; partial raw captures may exist in external CAS; " + result["reason"])
        exit_code = 1
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(canonical_json(result) + "\n", encoding="utf-8", newline="\n")
    print(canonical_json(result))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
