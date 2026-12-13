import json
from pathlib import Path

import pytest

from ag_edgelab.data.fingerprint import sha256_file

import importlib.util

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "generate_lsr_pins", ROOT / "scripts/generate_lsr_pins.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


SPEC = {
    "digits": 2, "point": 0.01, "contract_size": 1.0, "tick_size": 0.01,
    "tick_value_profit": 0.01, "tick_value_loss": 0.01,
    "volume_min": 0.01, "volume_max": 10.0, "volume_step": 0.01, "volume_limit": 20.0,
    "stops_level": 0, "freeze_level": 0, "calc_mode": 2, "trade_mode": 4,
    "filling_mode": 2, "order_mode": 127, "expiration_mode": 15,
    "spread_float": 1, "spread_points": 0, "swap_mode": 1, "swap_3day": 3,
    "margin_initial": 0.0, "margin_maintenance": 0.0, "margin_hedged": 0.0,
    "swap_long": -0.5, "swap_short": 0.1,
    "currency_base": "BTC", "currency_profit": "USD", "currency_margin": "BTC",
    "raw_evidence": "spec.json", "sha256": None, "effective_from": "2026-12-10",
}


def _evidence(tmp_path, *, admit=True, spec_overrides=None, history_overrides=None,
              cost_overrides=None, drop=None):
    root = tmp_path / "evidence"
    root.mkdir(exist_ok=True)
    spec_file = root / "spec.json"
    spec_file.write_text('{"synthetic": true}\n', encoding="utf-8")
    spec_block = dict(SPEC)
    spec_block["raw_evidence"] = "spec.json"
    spec_block["sha256"] = sha256_file(spec_file)
    if spec_overrides:
        spec_block.update(spec_overrides)
    cost_file = root / "cost.json"
    cost_file.write_text('{"synthetic": true}\n', encoding="utf-8")
    cost_block = {
        "raw_evidence": "cost.json", "sha256": sha256_file(cost_file),
        "effective_from": "2026-12-10",
        "commission_rates_resolved": True, "swap_resolved": True,
        "spread_policy_resolved": True,
    }
    if cost_overrides:
        cost_block.update(cost_overrides)
    hist_file = root / "history.bin"
    hist_file.write_text("x", encoding="utf-8")
    history_block = {
        "raw_evidence": "history.bin", "sha256": sha256_file(hist_file),
        "effective_from": "2026-12-10",
        "clock_contract_sha256": "a" * 64, "quality_audit_sha256": "b" * 64,
        "coverage_start": "2024-11-01T00:00:00", "coverage_end": "2026-12-03T00:00:00",
    }
    if history_overrides:
        history_block.update(history_overrides)
    doc = {
        "schema": gen.SCHEMA, "admitted": admit,
        "specification": spec_block, "cost_model": cost_block, "history": history_block,
    }
    if drop:
        doc.pop(drop)
    path = tmp_path / "evidence.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    return doc, root, path


def test_trivial_template_cannot_generate_pins(tmp_path):
    doc, root, _ = _evidence(tmp_path, admit=False)
    with pytest.raises(gen.PinGenerationError, match="not admitted"):
        gen.build_header(doc, root)


def test_unresolved_numeric_field_is_refused(tmp_path):
    doc, root, _ = _evidence(tmp_path, spec_overrides={"tick_value_loss": None})
    with pytest.raises(gen.PinGenerationError, match="tick_value_loss"):
        gen.build_header(doc, root)


def test_wrong_schema_is_refused(tmp_path):
    doc, root, _ = _evidence(tmp_path)
    doc["schema"] = "LSR_ENVIRONMENT_PIN_TEMPLATE_V1"
    with pytest.raises(gen.PinGenerationError, match="unknown evidence schema"):
        gen.build_header(doc, root)


def test_stale_raw_evidence_hash_is_refused(tmp_path):
    doc, root, _ = _evidence(tmp_path)
    (root / "spec.json").write_text('{"synthetic": false}\n', encoding="utf-8")
    with pytest.raises(gen.PinGenerationError, match="hash mismatch"):
        gen.build_header(doc, root)


def test_missing_raw_evidence_file_is_refused(tmp_path):
    doc, root, _ = _evidence(tmp_path)
    (root / "spec.json").unlink()
    with pytest.raises(gen.PinGenerationError, match="not found"):
        gen.build_header(doc, root)


def test_unaudited_history_is_refused(tmp_path):
    doc, root, _ = _evidence(tmp_path, history_overrides={"quality_audit_sha256": None})
    with pytest.raises(gen.PinGenerationError, match="quality_audit_sha256"):
        gen.build_header(doc, root)


def test_unproven_clock_is_refused(tmp_path):
    doc, root, _ = _evidence(tmp_path, history_overrides={"clock_contract_sha256": ""})
    with pytest.raises(gen.PinGenerationError, match="clock_contract_sha256"):
        gen.build_header(doc, root)


def test_unresolved_cost_schedule_is_refused(tmp_path):
    doc, root, _ = _evidence(tmp_path, cost_overrides={"swap_resolved": False})
    with pytest.raises(gen.PinGenerationError, match="swap schedule"):
        gen.build_header(doc, root)


def test_undated_evidence_is_refused(tmp_path):
    doc, root, _ = _evidence(tmp_path, spec_overrides={"effective_from": None})
    with pytest.raises(gen.PinGenerationError, match="effective_from"):
        gen.build_header(doc, root)


def test_nonpositive_guarded_field_is_refused(tmp_path):
    doc, root, _ = _evidence(tmp_path, spec_overrides={"tick_size": 0})
    with pytest.raises(gen.PinGenerationError, match="tick_size"):
        gen.build_header(doc, root)


def test_complete_evidence_generates_all_three_flags_true(tmp_path):
    doc, root, _ = _evidence(tmp_path)
    header, refs = gen.build_header(doc, root)
    assert "const bool LSR_SPEC_PIN_READY=true;" in header
    assert "const bool LSR_COST_PIN_READY=true;" in header
    assert "const bool LSR_HISTORY_PIN_READY=true;" in header
    assert "-1;" not in header  # no sentinel survives into a generated header
    assert refs["clock_contract_sha256"] == "a" * 64


def test_generated_header_defines_every_guard_referenced_constant(tmp_path):
    doc, root, _ = _evidence(tmp_path)
    header, _ = gen.build_header(doc, root)
    guards = (ROOT / "config/research/liquidity_sweep_reclaim_v010/LSR_V010_Guards.mqh"
              ).read_text(encoding="utf-8")
    for _, name in gen.LONG_FIELDS + gen.DOUBLE_FIELDS + gen.STRING_FIELDS:
        assert f"const long {name}=" in header or \
               f"const double {name}=" in header or \
               f"const string {name}=" in header
        assert name in guards


def test_cli_refuses_to_overwrite_existing_header(tmp_path):
    doc, root, path = _evidence(tmp_path)
    out = tmp_path / "LSR_V010_Pins.mqh"
    out.write_text("existing", encoding="utf-8")
    import subprocess
    result = subprocess.run(
        [__import__("sys").executable, str(ROOT / "scripts/generate_lsr_pins.py"),
         "--evidence", str(path), "--evidence-root", str(root), "--output", str(out)],
        capture_output=True, text=True)
    assert result.returncode == 1
    assert "regeneration refused" in result.stderr.lower()
    assert out.read_text(encoding="utf-8") == "existing"