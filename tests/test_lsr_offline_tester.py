import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "stage_lsr_offline", ROOT / "scripts/stage_lsr_offline_tester.py")
off = importlib.util.module_from_spec(spec)
spec.loader.exec_module(off)


def test_refuses_to_stage_inside_the_repository():
    with pytest.raises(off.StageError, match="outside the research repository"):
        off.stage(ROOT / "artifacts" / "staged-offline", admit=False)


def test_refuses_to_overwrite(tmp_path):
    target = tmp_path / "pkg"
    target.mkdir()
    with pytest.raises(off.StageError, match="overwrite"):
        off.stage(target, admit=False)


def test_admitting_with_unresolved_pins_is_refused(tmp_path):
    """The live header holds sentinels, so a real admission must be rejected."""
    with pytest.raises(off.StageError, match="Pins are unresolved"):
        off.stage(tmp_path / "pkg", admit=True)


def test_inert_mode_refuses_when_pins_become_admissible(tmp_path, monkeypatch):
    monkeypatch.setattr(off, "verify_pins", lambda: {
        "all_three_ready": True,
        "flags": {k: True for k in ("LSR_SPEC_PIN_READY", "LSR_COST_PIN_READY",
                                    "LSR_HISTORY_PIN_READY")},
        "sentinel_count": 0, "admissible": True})
    with pytest.raises(off.StageError, match="wrong mode"):
        off.stage(tmp_path / "pkg", admit=False)


def test_smoke_ini_uses_real_ticks_and_is_inside_inspected_window():
    text = off.smoke_ini()
    assert "Model=4" in text
    assert "Symbol=BTCUSD_PINNED" in text
    assert "Period=M5" in text
    assert "Deposit=10000" in text and "Leverage=1:100" in text
    assert "UseRemote=0" in text and "UseCloud=0" in text
    assert "Optimization=0" in text and "ForwardMode=0" in text
    assert off.SMOKE_START == "2025.01.05" and off.SMOKE_END == "2025.01.07"
    from datetime import datetime
    assert datetime(2025, 1, 1) <= datetime.strptime(off.SMOKE_START, "%Y.%m.%d")
    assert datetime.strptime(off.SMOKE_END, "%Y.%m.%d") < datetime(2025, 8, 13)


def test_fixture_ini_is_not_the_candidate_and_is_bounded():
    text = off.fixture_ini()
    assert "LSR_LossHaltFixture.ex5" in text
    assert "LiquiditySweepReclaim" not in text
    assert "Model=4" in text


def test_live_pin_header_is_currently_unadmissible():
    state = off.verify_pins()
    assert state["admissible"] is False
    assert state["sentinel_count"] > 0


def test_cli_refusal_returns_nonzero_exit_code(tmp_path):
    """A refusal must be visible to callers; exit 0 would hide it."""
    import subprocess
    import sys
    target = tmp_path / "pkg"
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/stage_lsr_offline_tester.py"),
         "--output", str(target)],
        capture_output=True, text=True)
    assert result.returncode == 1, result.stderr
    assert "REFUSED" in result.stderr
    assert not target.exists()