"""Read-only crypto roadmap observations. Never grants authority or retrieves data."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def git_value(*args: str) -> str:
    result = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True,
                            text=True, check=True)
    return result.stdout.strip()


def snapshot() -> dict:
    from ag_edgelab.data.authority.acquisition_registration import (
        AcquisitionContract, identity_path_sha256, registration_readiness,
    )

    fixture = json.loads((ROOT / "config/validation/bybit_wp21_fixture.json").read_text(encoding="utf-8"))
    contract = AcquisitionContract.from_fixture(fixture)
    active_path = ROOT / "config/governance/acquisition_registry.json"
    subsystems = json.loads((ROOT / "config/governance/canonical_subsystems.json").read_text(encoding="utf-8"))
    # Proposed records are intentionally never used as an operational authority.
    readiness = {"scope_authorization": "NOT_AUTHORIZED",
                 "identity_path_review": "PENDING_OR_STALE_REVIEW"}
    if active_path.exists():
        catalog = json.loads(active_path.read_text(encoding="utf-8"))
        readiness = registration_readiness(contract, catalog)
    roadmap = (ROOT / "docs/CRYPTO_BACKTEST_IMPLEMENTATION_ROADMAP.md").read_text(encoding="utf-8")
    progress = []
    for section in roadmap.split("\n## ")[1:]:
        heading, _, body = section.partition("\n")
        tasks = re.findall(r"^- \[([ x])\] ", body, flags=re.MULTILINE)
        if tasks:
            progress.append({"phase": heading, "completed": tasks.count("x"),
                             "total": len(tasks)})
    return {
        "status_kind": "READ_ONLY_OBSERVATIONS_NOT_AUTHORIZATION",
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "branch": git_value("branch", "--show-current"),
        "head": git_value("rev-parse", "HEAD"),
        "worktree_clean": not bool(git_value("status", "--porcelain")),
        "active_acquisition_catalog_present": active_path.exists(),
        "acquisition_contract_sha256": contract.sha256,
        "implementation_sha256": identity_path_sha256(),
        "scope_authorization": readiness["scope_authorization"],
        "identity_path_review": readiness["identity_path_review"],
        "crypto_adapter_authority_record": subsystems["subsystems"]["crypto_data_adapter"]["authority"],
        "operational_connectivity": "NOT_ASSESSED_BY_THIS_COMMAND",
        "test_results": "NOT_RUN_BY_THIS_COMMAND",
        "checklist_progress": progress,
        "roadmap": "docs/CRYPTO_BACKTEST_IMPLEMENTATION_ROADMAP.md",
        "checkpoint": "docs/CRYPTO_BACKTEST_PROJECT_STATUS.md",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit structured local observations")
    args = parser.parse_args()
    try:
        result = snapshot()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        print(json.dumps({"status": "STATUS_UNAVAILABLE", "reason": str(exc)}), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for key, value in result.items():
            print(f"{key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
