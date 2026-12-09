"""Read-only external evidence bridge. No strategy runs, uploads or MT5 changes."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ag_edgelab.diagnostics.backtestloop import (  # noqa: E402
    BacktestLoopReader, IntakeError, candidate_preflight, inspect_export, strict_json,
)

DEFAULT_CANDIDATE = ROOT / "config/research/liquidity_sweep_reclaim_v010/manifest.json"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New local JSON file; overwrite refused")
    commands = parser.add_subparsers(dest="command", required=True)
    preflight = commands.add_parser("preflight", help="Offline candidate hash/readiness checks")
    preflight.add_argument("--candidate", type=Path, default=DEFAULT_CANDIDATE)
    commands.add_parser("health", help="GET public health only; no authentication or data")
    commands.add_parser("catalog", help="GET reference metadata; API key from environment")
    export = commands.add_parser("export", help="Read an existing, explicitly selected completed result")
    export.add_argument("--job-id", type=int, required=True)
    export.add_argument("--result-id", type=int, required=True)
    inspect = commands.add_parser("inspect", help="Offline observation checks; never net/edge authority")
    inspect.add_argument("--export-file", type=Path, required=True)
    inspect.add_argument("--candidate", type=Path, default=DEFAULT_CANDIDATE)
    args = parser.parse_args()
    try:
        if args.output and args.output.exists():
            raise IntakeError("Output already exists; choose a new evidence filename")
        if args.command == "preflight":
            result = candidate_preflight(args.candidate)
        elif args.command == "inspect":
            candidate_preflight(args.candidate)  # hash checks; blocked readiness is retained
            result = inspect_export(strict_json(args.export_file.read_text(encoding="utf-8")),
                                    strict_json(args.candidate.read_text(encoding="utf-8")))
        else:
            reader = BacktestLoopReader(os.environ.get("BACKTESTLOOP_API_KEY", ""))
            if args.command == "health":
                response = reader.get("/health")
                result = {"status": "HEALTH_GET_SUCCEEDED", "response": response,
                          "authenticated_access_verified": False, "strategy_runs": 0}
            elif args.command == "catalog":
                result = {"schema": "BACKTESTLOOP_REFERENCE_CATALOG_V1", "catalog": reader.catalog(),
                          "data_or_cost_authority": False}
            else:
                result = reader.export_result(args.job_id, args.result_id)
        encoded = json.dumps(result, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
            print(json.dumps({"output": str(args.output.resolve()),
                              "status": result.get("status", "READ_ONLY_OBSERVATION_WRITTEN")}))
        else:
            print(encoded, end="")
        return 2 if result.get("status") == "BLOCKED" else 0
    except (IntakeError, OSError, ValueError) as exc:
        print(json.dumps({"status": "FAILED_CLOSED", "reason": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
