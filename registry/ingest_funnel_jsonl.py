"""Ingest sb_fvg_rejects.jsonl into funnel_gate_registry.

Parses the MQL5/Files JSONL funnel log (tolerating UTF-8 BOM, blank lines,
and malformed lines), tallies execution/reject codes, optionally joins
closed-trade r_net outcomes from a CSV, and feeds S0_TRIGGER -> S1_CONFIRM
-> S2_EXEC_FILL into SQLite via funnel_gate_registry.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

REGISTRY_DIR = Path(__file__).resolve().parent
if str(REGISTRY_DIR) not in sys.path:
    sys.path.insert(0, str(REGISTRY_DIR))

import funnel_gate_registry as fg  # noqa: E402

TRACKED_EVENTS = (
    "REJECT_LIMIT_SIDE_INVALID",
    "ORDER_PLACED",
    "REJECT_SPREAD_RATIO",
    "REJECT_STOPS_LEVEL",
    "REJECT_ZONE_ORIENTATION",
    "REJECT_BROKER_SEND",
    "CANDIDATE_HUMAN_GATE",
    "LIMIT_EXPIRED_TTL",
)


def parse_jsonl(jsonl_path: Path) -> tuple[Counter, list[dict], int]:
    counts: Counter = Counter()
    records: list[dict] = []
    malformed = 0

    raw_text = jsonl_path.read_text(encoding="utf-8-sig", errors="replace")
    for line_no, raw_line in enumerate(raw_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            malformed += 1
            counts["MALFORMED_JSONL"] += 1
            continue

        event = str(obj.get("event", "UNKNOWN")).strip() or "UNKNOWN"
        counts[event] += 1
        obj["_line_no"] = line_no
        records.append(obj)

    return counts, records, malformed


def load_outcomes_csv(csv_path: Path | None) -> dict[str, tuple[int, float, float]]:
    """
    Optional CSV with columns: stage,n_trades,win_rate,exp_r
    (or per-trade rows with stage,r_net).
    """
    if csv_path is None or not csv_path.exists():
        return {}

    per_stage_r: dict[str, list[float]] = {}
    summary: dict[str, tuple[int, float, float]] = {}

    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)

    if not rows:
        return {}

    if {"stage", "n_trades", "win_rate", "exp_r"}.issubset(rows[0].keys()):
        for row in rows:
            st = row["stage"].strip()
            summary[st] = (
                int(float(row["n_trades"])),
                float(row["win_rate"]),
                float(row["exp_r"]),
            )
        return summary

    if {"stage", "r_net"}.issubset(rows[0].keys()):
        for row in rows:
            st = row["stage"].strip()
            per_stage_r.setdefault(st, []).append(float(row["r_net"]))
        for st, vals in per_stage_r.items():
            n = len(vals)
            wr = sum(1 for v in vals if v > 0.0) / n if n else 0.0
            exp_r = sum(vals) / n if n else 0.0
            summary[st] = (n, wr, exp_r)

    return summary


def build_stage_metrics(
    counts: Counter,
    outcomes: dict[str, tuple[int, float, float]],
) -> dict[str, tuple[int, float, float]]:
    """
    Derives funnel stage counts from JSONL events when not overridden by CSV:
    - S0_TRIGGER: all logged funnel attempts/candidates/rejects/orders
    - S1_CONFIRM: events that survived trigger/FVG detection (excludes orientation/no-FVG)
    - S2_EXEC_FILL: ORDER_PLACED (or filled outcomes if provided in CSV)
    """
    total_logged = sum(v for k, v in counts.items() if k != "MALFORMED_JSONL")
    side_invalid = counts["REJECT_LIMIT_SIDE_INVALID"]
    spread_rej = counts["REJECT_SPREAD_RATIO"]
    stops_rej = counts["REJECT_STOPS_LEVEL"]
    orient_rej = counts["REJECT_ZONE_ORIENTATION"]
    placed = counts["ORDER_PLACED"]

    s0_n = max(total_logged, 0)
    s1_n = max(total_logged - orient_rej, 0)
    s2_n = placed if placed > 0 else max(s1_n - side_invalid - spread_rej - stops_rej, 0)

    # Corrected spread-reject rate over valid FVG candidates only
    # (never divide by REJECT_NO_FVG — that is a trigger-stage filter).
    fvg_candidates = spread_rej + placed + side_invalid + stops_rej
    spread_reject_rate = (spread_rej / fvg_candidates) if fvg_candidates > 0 else 0.0

    metrics: dict[str, tuple[int, float, float]] = {
        "S0_TRIGGER": outcomes.get("S0_TRIGGER", (s0_n, 0.0, 0.0)),
        "S1_CONFIRM": outcomes.get("S1_CONFIRM", (s1_n, 0.0, 0.0)),
        "S2_EXEC_FILL": outcomes.get("S2_EXEC_FILL", (s2_n, 0.0, 0.0)),
    }
    return metrics


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest sb_fvg_rejects.jsonl into funnel_gate_registry.")
    parser.add_argument(
        "--jsonl",
        type=Path,
        default=Path(
            r"C:\Users\aungp\AppData\Roaming\MetaQuotes\Tester\9BB124B7D418C7FB69DF2865535BA9BF"
            r"\Agent-127.0.0.1-3000\MQL5\Files\sb_fvg_rejects.jsonl"
        ),
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=REGISTRY_DIR / "edge_registry.db",
    )
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--version-id", default="ST_SILVER_BULLET_SWEEP_FVG_V1.0.0")
    parser.add_argument("--mode", choices=["DEV", "SMOKE", "DIAGNOSTIC"], default="DEV")
    parser.add_argument("--outcomes-csv", type=Path, default=None)
    parser.add_argument("--no-raise", action="store_true", help="Record BLOCKED without raising.")
    args = parser.parse_args()

    if not args.jsonl.exists():
        print(f"ERROR: JSONL not found: {args.jsonl}", file=sys.stderr)
        return 2

    counts, _, malformed = parse_jsonl(args.jsonl)
    outcomes = load_outcomes_csv(args.outcomes_csv)
    stage_metrics = build_stage_metrics(counts, outcomes)

    print("=== JSONL Event Summary ===")
    for code in TRACKED_EVENTS:
        print(f"  {code:<28} {counts[code]}")
    other_keys = [k for k in sorted(counts) if k not in TRACKED_EVENTS and k != "MALFORMED_JSONL"]
    for code in other_keys:
        print(f"  {code:<28} {counts[code]}")
    print(f"  {'MALFORMED_JSONL':<28} {malformed}")
    fvg_cands = counts["REJECT_SPREAD_RATIO"] + counts["ORDER_PLACED"] + counts["REJECT_LIMIT_SIDE_INVALID"] + counts["REJECT_STOPS_LEVEL"]
    if fvg_cands > 0:
        srr = counts["REJECT_SPREAD_RATIO"] / fvg_cands
        print(f"  {'SPREAD_REJECT_RATE (of FVG candidates)':<28} {srr:.1%}  ({counts['REJECT_SPREAD_RATIO']}/{fvg_cands})")

    conn = fg.connect_registry(str(args.db))
    print("\n=== Funnel Gate Verdicts ===")
    try:
        for stage in fg.STAGE_ORDER:
            n_trades, win_rate, exp_r = stage_metrics[stage]
            res = fg.record_funnel_gate(
                conn,
                run_id=args.run_id,
                strategy_version_id=args.version_id,
                stage=stage,
                n_trades=n_trades,
                win_rate=win_rate,
                exp_r=exp_r,
                evaluation_mode=args.mode,
                raise_on_block=not args.no_raise,
            )
            delta_str = "None" if res["delta_r"] is None else f"{res['delta_r']:+.4f}"
            reason = res["block_reason"] or "-"
            print(
                f"  {stage:<14} n={n_trades:<4} wr={win_rate:.2%} exp_r={exp_r:+.4f} "
                f"delta_r={delta_str:<8} verdict={res['verdict']:<7} reason={reason}"
            )
    except fg.FunnelGateBlockedError as exc:
        print(f"  GATE_STOP: {exc}")
        return 1
    finally:
        conn.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
