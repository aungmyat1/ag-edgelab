import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "stage_lsr_acq", ROOT / "scripts/stage_lsr_acquisition_terminal.py")
acq = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acq)


def test_refuses_to_stage_inside_the_research_repository(tmp_path):
    with pytest.raises(acq.StagingError, match="outside the research repository"):
        acq.stage(ROOT / "artifacts" / "staged-acq")


def test_refuses_to_overwrite_an_existing_package(tmp_path):
    target = tmp_path / "pkg"
    target.mkdir()
    with pytest.raises(acq.StagingError, match="overwrite"):
        acq.stage(target)


def test_set_declares_both_segments_and_offline_guard_off():
    window_map = json.loads(acq.WINDOW_MAP.read_text(encoding="utf-8"))
    text = acq.set_text(window_map)
    assert "InpRequireOffline=0" in text
    assert "InpSegment=0" in text
    assert "WARMUP" not in text.upper() or "INITIALIZATION ONLY" in text
    assert "2024-11-01" in text and "2025-08-13" in text
    assert "2025-11-01" in text and "2026-12-03" in text
    assert "Never load into the offline BTCUSD_PINNED tester" in text


def test_ini_declares_no_tester_job_and_end_exclusive():
    window_map = json.loads(acq.WINDOW_MAP.read_text(encoding="utf-8"))
    text = acq.ini_text(window_map)
    assert "Enabled=0" in text
    assert "AllowLiveTrading=0" in text
    assert "END_EXCLUSIVE" in text
    assert "[Tester]" in text
    assert "Expert=" not in text  # no expert may be scheduled


def test_expected_build_pin_is_the_observed_build():
    assert acq.EXPECTED_BUILD_SHA == (
        "b647454e42cdb56fb750738f2f1497577e71cf9dd9593ac37f500048b688e67f")