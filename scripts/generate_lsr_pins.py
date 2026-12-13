"""Generate LSR_V010_Pins.mqh from admitted, hashed environment evidence only.

This is the only supported path from evidence to pins. It exists so that
"rebuild the pins" means "re-derive them from verified bytes", never "flip the
readiness flags to true".

Refusal rules (all fail closed, none are warnings):

* the evidence document must declare the admitted schema;
* every one of the three blocks (spec / cost / history) must exist;
* each block must cite a raw evidence file that exists and whose stored sha256
  matches the bytes on disk *and* the hash recorded in the document;
* every numeric field the EA guard compares must be present and non-null;
* a history block additionally needs a clock contract and non-empty coverage;
* the output header path must not already exist (no silent regeneration).

If anything is missing the generator writes nothing and exits non-zero. It never
emits a partially-true flag set, because a header with
LSR_SPEC_PIN_READY=true and one -1 sentinel would let the EA pass a
property check against a fabricated value.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ag_edgelab.data.fingerprint import sha256_file, sha256_json  # noqa: E402

SCHEMA = "LSR_ADMITTED_ENVIRONMENT_EVIDENCE_V1"

# Field -> (C++ type, emitted const name). Mirrors LSR_V010_Guards.mqh exactly.
LONG_FIELDS = [
    ("digits", "LSR_EXPECT_DIGITS"),
    ("stops_level", "LSR_EXPECT_STOPS_LEVEL"),
    ("freeze_level", "LSR_EXPECT_FREEZE_LEVEL"),
    ("calc_mode", "LSR_EXPECT_CALC_MODE"),
    ("trade_mode", "LSR_EXPECT_TRADE_MODE"),
    ("filling_mode", "LSR_EXPECT_FILLING_MODE"),
    ("order_mode", "LSR_EXPECT_ORDER_MODE"),
    ("expiration_mode", "LSR_EXPECT_EXPIRATION_MODE"),
    ("spread_float", "LSR_EXPECT_SPREAD_FLOAT"),
    ("spread_points", "LSR_EXPECT_SPREAD_POINTS"),
    ("swap_mode", "LSR_EXPECT_SWAP_MODE"),
    ("swap_3day", "LSR_EXPECT_SWAP_3DAY"),
]
DOUBLE_FIELDS = [
    ("point", "LSR_EXPECT_POINT"),
    ("contract_size", "LSR_EXPECT_CONTRACT_SIZE"),
    ("tick_size", "LSR_EXPECT_TICK_SIZE"),
    ("tick_value_profit", "LSR_EXPECT_TICK_VALUE_PROFIT"),
    ("tick_value_loss", "LSR_EXPECT_TICK_VALUE_LOSS"),
    ("volume_min", "LSR_EXPECT_VOLUME_MIN"),
    ("volume_max", "LSR_EXPECT_VOLUME_MAX"),
    ("volume_step", "LSR_EXPECT_VOLUME_STEP"),
    ("volume_limit", "LSR_EXPECT_VOLUME_LIMIT"),
    ("margin_initial", "LSR_EXPECT_MARGIN_INITIAL"),
    ("margin_maintenance", "LSR_EXPECT_MARGIN_MAINTENANCE"),
    ("margin_hedged", "LSR_EXPECT_MARGIN_HEDGED"),
    ("swap_long", "LSR_EXPECT_SWAP_LONG"),
    ("swap_short", "LSR_EXPECT_SWAP_SHORT"),
]
STRING_FIELDS = [
    ("currency_base", "LSR_EXPECT_CURRENCY_BASE"),
    ("currency_profit", "LSR_EXPECT_CURRENCY_PROFIT"),
    ("currency_margin", "LSR_EXPECT_CURRENCY_MARGIN"),
]
# Guard sanity floor: these cannot be <= 0 or the EA rejects initialization.
MUST_BE_POSITIVE = ["point", "contract_size", "tick_size", "tick_value_profit",
                    "tick_value_loss", "volume_min", "volume_step"]


class PinGenerationError(ValueError):
    """Incomplete, stale or unverifiable evidence. Nothing is written."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise PinGenerationError(message)


def _verify_block(name: str, block: dict, evidence_root: Path) -> dict:
    _require(isinstance(block, dict) and block, f"{name}: missing block")
    _require(bool(block.get("raw_evidence")), f"{name}: raw_evidence path missing")
    _require(bool(block.get("sha256")), f"{name}: sha256 missing")
    _require(bool(block.get("effective_from")), f"{name}: effective_from must be dated")
    raw = (evidence_root / block["raw_evidence"]).resolve()
    _require(raw.is_relative_to(evidence_root.resolve()), f"{name}: path escapes evidence root")
    _require(raw.is_file(), f"{name}: raw evidence file not found ({block['raw_evidence']})")
    actual = sha256_file(raw)
    _require(actual == block["sha256"],
             f"{name}: raw evidence hash mismatch ({actual} != {block['sha256']})")
    return {"path": raw, "sha256": actual}


def _scalar(block: dict, field: str, block_name: str):
    value = block.get(field)
    _require(value is not None, f"{block_name}: unresolved field '{field}'")
    _require(not (isinstance(value, str) and value == ""),
             f"{block_name}: blank string field '{field}'")
    return value


def _cpp_literal(value, kind: str) -> str:
    if kind == "long":
        if isinstance(value, bool):
            raise PinGenerationError("long field must not be a boolean")
        return str(int(value))
    if kind == "double":
        text = repr(float(value))
        return f"{text}"
    escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def build_header(evidence: dict, evidence_root: Path) -> tuple[str, dict]:
    _require(evidence.get("schema") == SCHEMA,
             f"refusing unknown evidence schema (expected {SCHEMA})")
    _require(evidence.get("admitted") is True,
             "evidence is not admitted; a draft cannot generate pins")

    spec_block = evidence.get("specification") or {}
    cost_block = evidence.get("cost_model") or {}
    history_block = evidence.get("history") or {}

    spec_ref = _verify_block("specification", spec_block, evidence_root)
    cost_ref = _verify_block("cost_model", cost_block, evidence_root)
    history_ref = _verify_block("history", history_block, evidence_root)

    _require(bool(history_block.get("clock_contract_sha256")),
             "history: clock_contract_sha256 missing; timestamp mapping is unproven")
    _require(bool(history_block.get("coverage_start")) and bool(history_block.get("coverage_end")),
             "history: coverage_start/coverage_end missing")
    _require(bool(history_block.get("quality_audit_sha256")),
             "history: quality_audit_sha256 missing; an unaudited export cannot be pinned")
    _require(bool(cost_block.get("commission_rates_resolved")) is True,
             "cost_model: commission schedule not resolved")
    _require(bool(cost_block.get("swap_resolved")) is True,
             "cost_model: swap schedule not resolved")
    _require(bool(cost_block.get("spread_policy_resolved")) is True,
             "cost_model: spread policy not resolved")

    for field in MUST_BE_POSITIVE:
            _require(float(_scalar(spec_block, field, "specification")) > 0,
                 f"specification: '{field}' must be positive to pass the EA guard")

    lines = [
        "#ifndef LSR_V010_PINS_MQH",
        "#define LSR_V010_PINS_MQH",
        "// GENERATED — do not hand-edit. Source of truth:",
        f"//   evidence root : {evidence_root}",
        f"//   evidence sha  : {sha256_json(evidence)}",
        f"//   generated_utc : {datetime.now(timezone.utc).isoformat()}",
        "// Regeneration requires re-running scripts/generate_lsr_pins.py against",
        "// admitted evidence. Hand-editing a flag is an auditable process violation.",
        "const bool LSR_SPEC_PIN_READY=true;",
        "const bool LSR_COST_PIN_READY=true;",
        "const bool LSR_HISTORY_PIN_READY=true;",
        f'const string LSR_SPEC_SHA256="{spec_ref["sha256"]}";',
        f'const string LSR_COST_SHA256="{cost_ref["sha256"]}";',
        f'const string LSR_HISTORY_SHA256="{history_ref["sha256"]}";',
    ]
    for field, name in LONG_FIELDS:
        value = _scalar(spec_block, field, "specification")
        lines.append(f"const long {name}={_cpp_literal(value, 'long')};")
    for field, name in DOUBLE_FIELDS:
        value = _scalar(spec_block, field, "specification")
        lines.append(f"const double {name}={_cpp_literal(value, 'double')};")
    for field, name in STRING_FIELDS:
        value = _scalar(spec_block, field, "specification")
        lines.append(f"const string {name}={_cpp_literal(value, 'string')};")
    lines.append("#endif")
    refs = {
        "specification": {"path": str(spec_ref["path"]), "sha256": spec_ref["sha256"]},
        "cost_model": {"path": str(cost_ref["path"]), "sha256": cost_ref["sha256"]},
        "history": {"path": str(history_ref["path"]), "sha256": history_ref["sha256"]},
        "clock_contract_sha256": history_block["clock_contract_sha256"],
        "quality_audit_sha256": history_block["quality_audit_sha256"],
        "coverage": [history_block["coverage_start"], history_block["coverage_end"]],
    }
    return "\n".join(lines) + "\n", refs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    try:
        _require(not args.output.exists(), "Output header exists; regeneration refused")
        _require(args.evidence_root.is_dir(), "Evidence root must be an existing directory")
        evidence = json.loads(args.evidence.read_text(encoding="utf-8"))
        header, refs = build_header(evidence, args.evidence_root.resolve())
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(header)
        receipt = {
            "schema": "LSR_PIN_GENERATION_RECEIPT_V1",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "evidence_document": {"path": str(args.evidence), "sha256": sha256_file(args.evidence)},
            "evidence_content_sha256": sha256_json(evidence),
            "pinned_sources": refs,
            "output": {"path": str(args.output), "sha256": sha256_file(args.output)},
            "command": "scripts/generate_lsr_pins.py",
            "hand_edited": False,
            "note": "Rebuild and re-pin the EX5 after this header changes; MQL5 binaries "
                    "are not reproducible byte-for-byte, so the EX5 hash must be re-recorded.",
        }
        if args.receipt:
            _require(not args.receipt.exists(), "Receipt exists; overwrite refused")
            args.receipt.parent.mkdir(parents=True, exist_ok=True)
            with args.receipt.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(receipt, stream, indent=2)
                stream.write("\n")
        print(json.dumps({"status": "GENERATED", "output": str(args.output),
                          "sha256": receipt["output"]["sha256"],
                          "receipt": str(args.receipt) if args.receipt else None}))
        return 0
    except (PinGenerationError, ValueError, OSError, KeyError) as exc:
        print(json.dumps({"status": "REFUSED", "reason": str(exc)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())