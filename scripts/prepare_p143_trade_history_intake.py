"""Read-only preparation of the already-inspected P143 generated-tick exports.

No candidate evaluation, market-data access, broker connection, or OOS authority.
Run with --help. Outputs only metadata and checks, never raw account records.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path


CLASSIFICATION = "DEVELOPMENT_ALREADY_INSPECTED; historical OOS label is not fresh validation"


def money(value: object) -> Decimal:
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Invalid monetary value") from exc
    if not result.is_finite():
        raise ValueError("Non-finite monetary value")
    return result


def prepare(source: Path) -> dict:
    """Validate a fixed allowlist; never crawl directories or execute source scripts."""
    source = source.resolve(strict=True)
    names = ["results.json", "recommended_inputs.set", "backtest_results.md"]
    for window in ("IS", "OOS"):
        names.extend([f"positions_{window}.json", f"recommended_1R_GENERATED_{window}.htm"])
    payloads = {}
    for name in names:
        path = source / name
        if path.is_symlink() or path.resolve().parent != source:
            raise ValueError(f"Source must remain inside the selected directory: {name}")
        payloads[name] = path.read_bytes()
    summary = json.loads(payloads["results.json"])
    if summary.get("classification") != CLASSIFICATION or summary.get("model") != 0:
        raise ValueError("Only the known already-inspected generated-tick export is supported")
    if summary.get("status") != "COMPLETED":
        raise ValueError("Source export is incomplete")
    sha = summary.get("source_sha256", "")
    if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("Invalid claimed strategy source hash")
    windows = []
    for window in ("IS", "OOS"):
        positions = json.loads(payloads[f"positions_{window}.json"])
        reference = summary["results"][window]
        report_name = f"recommended_1R_GENERATED_{window}.htm"
        if hashlib.sha256(payloads[report_name]).hexdigest() != reference["report_sha256"]:
            raise ValueError(f"{window}: report hash mismatch")
        if not isinstance(positions, list) or not positions:
            raise ValueError(f"{window}: empty or invalid position list")
        ids = set()
        total = Decimal(0)
        legs = 0
        for position in positions:
            identity = (position["entry_deal"], position["entry_order"])
            if not all(isinstance(x, str) and x for x in identity) or identity in ids:
                raise ValueError(f"{window}: invalid or duplicate reconstructed identity")
            ids.add(identity)
            n = position["exit_legs"]
            if type(n) is not int or n < 1:
                raise ValueError(f"{window}: invalid exit-leg count")
            total += money(position["net"])
            legs += n
        if len(positions) != reference["reconstructed_positions"] or legs != reference["exit_legs"]:
            raise ValueError(f"{window}: population mismatch")
        if total != money(reference["net"]):
            raise ValueError(f"{window}: position net does not reconcile")
        components = sum((money(reference[k]) for k in ("trading_profit", "swap", "commission")), Decimal(0))
        if total != components:
            raise ValueError(f"{window}: monetary components do not reconcile")
        windows.append({
            "source_window_label": window,
            "effective_role": "DEVELOPMENT_ALREADY_INSPECTED",
            "source_period_text": reference["period"],
            "positions": len(positions), "exit_legs": legs,
            "reconciled_net_usd": str(total),
            "position_identity_method": "EXTERNAL_SINGLE_OPEN_POSITION_VOLUME_RECONSTRUCTION",
            "native_position_id_available": False,
            "reconstruction_independently_replayed_by_this_tool": False,
            "fresh_validation_eligible": False,
        })
    return {
        "schema_version": "P143_TRADE_HISTORY_PREPARATION_V1",
        "status": "PREPARED_WITH_DATA_GAPS",
        "edge_status": "UNVERIFIED",
        "verification_stage": "TRADE_HISTORY_INTAKE_PREPARATION",
        "candidate_evaluated": False,
        "source_directory": str(source),
        "claimed_strategy_source_sha256": sha,
        "strategy_source_bytes_verified_by_this_tool": False,
        "tick_model": "GENERATED_EVERY_TICK_NOT_BROKER_REAL_TICKS",
        "source_files": [
            {"name": name, "bytes": len(payloads[name]),
             "sha256": hashlib.sha256(payloads[name]).hexdigest()}
            for name in sorted(payloads)
        ],
        "windows": windows,
        "readiness": {
            "source_file_pins": "COMPLETE",
            "existing_position_summary_reconciliation": "PASS",
            "html_deal_and_order_normalization": "NOT_IMPLEMENTED_BY_THIS_TOOL",
            "native_position_identity": "MISSING_RECONSTRUCTION_REQUIRES_REPLAY",
            "broker_server_to_utc_contract": "MISSING",
            "initial_risk_money_and_symbol_contract": "MISSING",
            "entry_time_features_and_available_at_times": "MISSING",
            "bid_ask_path_and_excursion_precision": "MISSING",
            "rejected_candidate_population": "MISSING",
            "venue_friction_authority": "MISSING_ZERO_REPORTED_COMMISSION_IS_NOT_PROOF",
            "candidate_contract_and_search_preregistration": "NOT_CREATED",
            "fresh_oos_authorization": "NOT_REQUESTED",
        },
        "limitations": [
            "Reconciliation checks existing summaries; it is not an independent HTML audit.",
            "Runs reset deposits; do not pool their equity curves or equity drawdowns.",
            "No R metrics, MAE/MFE, filters, new candidate scores, or edge verdict computed.",
            "BTCUSD venue contract must not be substituted with Bybit BTCUSDT semantics.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="New JSON path; refuses overwrite")
    args = parser.parse_args()
    try:
        result = prepare(args.source_dir)
        output = args.output.resolve()
        if output.is_relative_to(args.source_dir.resolve()):
            raise ValueError("Output must be outside the protected source directory")
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(result, handle, indent=2, allow_nan=False)
            handle.write("\n")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.exit(2, f"INTAKE_BLOCKED: {exc}\n")
    print(f"PREPARED_WITH_DATA_GAPS: {output}")


if __name__ == "__main__":
    main()
