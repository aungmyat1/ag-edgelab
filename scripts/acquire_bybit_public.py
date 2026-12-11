"""WP2 request planner. No network or cache writes through this review CLI."""
from __future__ import annotations

import argparse
from datetime import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ag_edgelab.contracts.dataset import DatasetRole
from ag_edgelab.data.authority.sources.bybit_acquisition import AcquisitionRequest, INTERVALS, milliseconds
from ag_edgelab.data.authority.sources.bybit_public import BASE_URL, ENDPOINTS, PublicDataError
from ag_edgelab.data.fingerprint import canonical_json


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kind", choices=tuple(ENDPOINTS), required=True)
    p.add_argument("--start", required=True, help="UTC ISO timestamp; includes warmup")
    p.add_argument("--evaluation-start", required=True)
    p.add_argument("--end", required=True, help="exclusive UTC end")
    p.add_argument("--asof", required=True, help="explicit closed-bar cutoff")
    p.add_argument("--timeframe", choices=tuple(INTERVALS), default="M1")
    p.add_argument("--dataset-id", default="UNREGISTERED_PLAN")
    p.add_argument("--candidate-family", default="UNREGISTERED_PLAN")
    p.add_argument("--role", default="DEVELOPMENT")
    p.add_argument("--exposure", default="DEVELOPMENT")
    p.add_argument("--dry-run", action="store_true", help="default: validate and print request only")
    p.add_argument("--acquire", action="store_true", help="blocked at WP2 review boundary")
    args = p.parse_args(argv)
    try:
        if args.acquire:
            raise PermissionError("historical network acquisition/admission is not authorized by this checkpoint")
        r = AcquisitionRequest(args.dataset_id, args.candidate_family, args.kind,
                               *(datetime.fromisoformat(t.replace("Z", "+00:00")) for t in
                                 (args.start, args.evaluation_start, args.end, args.asof)),
                               timeframe=args.timeframe, role=DatasetRole(args.role), exposure=args.exposure)
        params = {"category": "linear", "symbol": "BTCUSDT", "limit": 200 if r.kind == "funding" else 1000}
        if r.kind == "funding":
            params.update(startTime=milliseconds(r.start), endTime=milliseconds(r.end) - 1)
        else:
            params.update(start=milliseconds(r.start), end=milliseconds(r.end) - 1, interval=INTERVALS[r.timeframe])
        print(canonical_json({"dry_run": True, "method": "GET", "url": BASE_URL + ENDPOINTS[r.kind],
                              "parameters": params, "contract": r.identity_contract(),
                              "network_performed": False, "cache_written": False,
                              "partition_authorization": "NOT_CHECKED_PLAN_ONLY",
                              "research_admitted": False, "edge_status": "UNVERIFIED",
                              "verification_stage": "DATA_ADAPTER_VALIDATION"}))
        return 0
    except (ValueError, PermissionError, PublicDataError) as exc:
        p.exit(2, f"error: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
