"""Preparation must reject contaminated labels and incoherent source summaries."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/prepare_p143_trade_history_intake.py"
SPEC = importlib.util.spec_from_file_location("trade_history_intake", SCRIPT)
assert SPEC and SPEC.loader
intake = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(intake)


@pytest.fixture
def source(tmp_path):
    root = tmp_path / "source"
    root.mkdir()
    results = {}
    for window in ("IS", "OOS"):
        report = f"synthetic report {window}".encode()
        (root / f"recommended_1R_GENERATED_{window}.htm").write_bytes(report)
        (root / f"positions_{window}.json").write_text(json.dumps([
            {"entry_deal": "2", "entry_order": "2", "net": "-1.25", "exit_legs": 2}
        ]))
        results[window] = {
            "report_sha256": hashlib.sha256(report).hexdigest(),
            "reconstructed_positions": 1, "exit_legs": 2, "net": "-1.25",
            "trading_profit": "1.00", "swap": "-0.25", "commission": "-2.00",
            "period": "synthetic independent run",
        }
    (root / "results.json").write_text(json.dumps({
        "status": "COMPLETED", "classification": intake.CLASSIFICATION,
        "model": 0, "source_sha256": "a" * 64, "results": results,
    }))
    (root / "recommended_inputs.set").write_text("synthetic settings")
    (root / "backtest_results.md").write_text("synthetic summary")
    return root


def test_preparation_preserves_known_exposure_and_run_boundaries(source):
    before = {p.name: p.read_bytes() for p in source.iterdir()}
    result = intake.prepare(source)
    assert len(result["windows"]) == 2
    assert all(not w["fresh_validation_eligible"] for w in result["windows"])
    assert all(w["reconciled_net_usd"] == "-1.25" for w in result["windows"])
    assert result["candidate_evaluated"] is False
    assert before == {p.name: p.read_bytes() for p in source.iterdir()}


def test_tampered_html_fails_closed(source):
    (source / "recommended_1R_GENERATED_IS.htm").write_text("altered")
    with pytest.raises(ValueError, match="hash mismatch"):
        intake.prepare(source)


def test_nonreconciling_partial_position_fails_closed(source):
    path = source / "positions_OOS.json"
    positions = json.loads(path.read_text())
    positions[0]["net"] = "-1.24"
    path.write_text(json.dumps(positions))
    with pytest.raises(ValueError, match="does not reconcile"):
        intake.prepare(source)


def test_fresh_relabel_fails_closed(source):
    path = source / "results.json"
    summary = json.loads(path.read_text())
    summary["classification"] = "FRESH_OOS"
    path.write_text(json.dumps(summary))
    with pytest.raises(ValueError, match="already-inspected"):
        intake.prepare(source)


@pytest.mark.parametrize("value", ["NaN", "Infinity", "-Infinity"])
def test_nonfinite_money_fails_closed(value):
    with pytest.raises(ValueError, match="Non-finite"):
        intake.money(value)
