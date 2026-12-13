"""Audit supplied local input files without MT5, network access or imports."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ag_edgelab.diagnostics.lsr_pinning import inspect_inputs  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, default=ROOT / "config/research/liquidity_sweep_reclaim_v010/environment_pin_template.json")
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--windows", type=Path, help="Explicit JSON array of expected UTC quote-session intervals")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.output and args.output.exists():
            raise ValueError("Output exists; overwrite refused")
        result = inspect_inputs(args.template, args.evidence_root, args.windows)
        encoded = json.dumps(result, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(encoded)
            print(json.dumps({"output": str(args.output.resolve()), "missing_fields": len(result["missing_fields"]), "status": result["status"]}))
        else:
            print(encoded, end="")
        return 2  # Diagnostic observations never authorize replay.
    except (ValueError, OSError, KeyError) as exc:
        print(json.dumps({"status": "FAILED_CLOSED", "reason": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
