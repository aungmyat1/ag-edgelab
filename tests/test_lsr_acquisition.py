import json
from datetime import datetime
from pathlib import Path

import pytest

from ag_edgelab.data.fingerprint import sha256_file
from ag_edgelab.diagnostics.lsr_acquisition import (
    BAR_HEADER, TICK_HEADER, REQUEST_HEADER, AcquisitionError, audit_export, load_window_map,
)

ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ROOT / "config/research/liquidity_sweep_reclaim_v010/authorized_acquisition_windows.json"


def _csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8") as stream:
        import csv
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def _sec(text):
    return int(datetime.fromisoformat(text).timestamp())


def _bar(t):
    return [_sec(t), "100", "101", "99", "100", "5", "0", "10"]


def _tick(t, msc_extra=0, bid="100", ask="100.1", flags="6"):
    base = _sec(t) * 1000 + msc_extra
    return [base // 1000, base, bid, ask, "0", "0", "0", flags]


def _ledger(path, segment, start, end, role, status="REQUESTED_ROWS_RETURNED_UNVERIFIED"):
    return _csv(path, REQUEST_HEADER, [
        [segment, start, end, role, "1", "0", "1", "0", status],
        ["FINAL", "", "", "", "1", "0", "1", "0", "EXPORT_ENDED_REQUIRES_EXTERNAL_AUDIT"],
    ])


def _minimal_export(tmp_path, *, bars=None, ticks=None, ledger=None):
    root = tmp_path / "export"
    root.mkdir()
    _ledger(root / "requests.csv", "Y2025", "2025.01.01 00:00:00", "2025.01.02 00:00:00",
            "DEVELOPMENT_ALREADY_INSPECTED")
    _csv(root / "2025-01-01_m1_raw.csv", BAR_HEADER, bars if bars is not None else [_bar("2025-01-01T00:00:00")])
    _csv(root / "2025-01-01_ticks_raw.csv", TICK_HEADER,
         ticks if ticks is not None else [_tick("2025-01-01T00:00:00", 1)])
    if ledger:
        for name, segment, start, end, role, status in ledger:
            _ledger(root / name, segment, start, end, role, status)
    return root


def test_window_map_is_end_exclusive_and_naive():
    segments, raw = load_window_map(WINDOWS)
    assert raw["end_semantics"] == "END_EXCLUSIVE"
    assert raw["clock_mapping_verified"] is False
    assert [s.segment_id for s in segments] == ["Y2025", "Y2026"]
    assert segments[0].finish == datetime(2025, 8, 13)
    assert segments[1].start == datetime(2025, 11, 1)


def test_clean_export_is_structural_pass_but_not_admitted(tmp_path):
    result = audit_export(_minimal_export(tmp_path), WINDOWS)
    assert result["totals"]["m1_rows"] == 1 and result["totals"]["tick_rows"] == 1
    assert result["status"] == "STRUCTURALLY_VALID_STILL_NOT_ADMITTED"
    assert result["evidence_admitted"] is False
    assert result["pin_generation_allowed"] is False and result["smoke_allowed"] is False
    assert result["coverage_claim"] is None and result["utc_label_permitted"] is False


def test_record_at_end_exclusive_boundary_is_rejected(tmp_path):
    root = _minimal_export(tmp_path, bars=[_bar("2025-08-13T00:00:00")])
    with pytest.raises(AcquisitionError, match="Out-of-scope M1 record"):
        audit_export(root, WINDOWS)


def test_record_one_minute_before_end_is_accepted(tmp_path):
    result = audit_export(_minimal_export(tmp_path, bars=[_bar("2025-08-12T23:59:00")]), WINDOWS)
    assert result["totals"]["m1_rows"] == 1


def test_warmup_record_is_classified_not_rejected(tmp_path):
    result = audit_export(_minimal_export(tmp_path, bars=[_bar("2024-11-01T00:00:00")]), WINDOWS)
    assert result["bar_files"][0]["role_rows"]["WARMUP_ONLY"] == 1


def test_unauthorized_gap_date_is_rejected(tmp_path):
    root = _minimal_export(tmp_path, bars=[_bar("2025-09-01T00:00:00")])
    with pytest.raises(AcquisitionError, match="Out-of-scope"):
        audit_export(root, WINDOWS)


def test_tick_beyond_segment_end_is_rejected(tmp_path):
    root = _minimal_export(tmp_path, ticks=[_tick("2026-12-03T00:00:00", 5)])
    with pytest.raises(AcquisitionError, match="Out-of-scope tick"):
        audit_export(root, WINDOWS)


def test_duplicate_minutes_and_repeated_ticks_are_counted_not_removed(tmp_path):
    ticks = [_tick("2025-01-01T00:00:00", 1), _tick("2025-01-01T00:00:00", 1)]
    root = _minimal_export(tmp_path, bars=[_bar("2025-01-01T00:00:00"), _bar("2025-01-01T00:00:00")],
                           ticks=ticks)
    result = audit_export(root, WINDOWS)
    assert result["totals"]["duplicate_minute_timestamps"] == 1
    assert result["totals"]["ticks_sharing_millisecond"] == 1
    assert result["totals"]["identical_payloads_at_same_ms"] == 1
    assert result["bar_files"][0]["minute_uniqueness_pass"] is False


def test_identical_payload_distinct_from_same_ms_different_quote(tmp_path):
    ticks = [_tick("2025-01-01T00:00:00", 1), _tick("2025-01-01T00:00:00", 1, ask="100.2")]
    result = audit_export(_minimal_export(tmp_path, ticks=ticks), WINDOWS)
    assert result["totals"]["ticks_sharing_millisecond"] == 1
    assert result["totals"]["identical_payloads_at_same_ms"] == 0


def test_crossed_quote_fails(tmp_path):
    root = _minimal_export(tmp_path, ticks=[_tick("2025-01-01T00:00:00", 1, bid="101", ask="100")])
    with pytest.raises(AcquisitionError, match="Crossed bid/ask"):
        audit_export(root, WINDOWS)


def test_out_of_order_ticks_fail(tmp_path):
    ticks = [_tick("2025-01-01T00:00:10", 1), _tick("2025-01-01T00:00:05", 1)]
    with pytest.raises(AcquisitionError, match="out of order"):
        audit_export(_minimal_export(tmp_path, ticks=ticks), WINDOWS)


def test_ohlc_containment_fails(tmp_path):
    root = _minimal_export(tmp_path, bars=[[_sec("2025-01-01T00:00:00"), "100", "99", "98", "99", "5", "0", "10"]])
    with pytest.raises(AcquisitionError, match="OHLC containment"):
        audit_export(root, WINDOWS)


def test_utc_label_in_bar_file_is_rejected(tmp_path):
    header = ("timestamp_utc",) + BAR_HEADER[1:]
    root = tmp_path / "export"
    root.mkdir()
    _ledger(root / "requests.csv", "Y2025", "2025.01.01 00:00:00", "2025.01.02 00:00:00",
            "DEVELOPMENT_ALREADY_INSPECTED")
    _csv(root / "2025-01-01_m1_raw.csv", header,
             [["2025-01-01T00:00:00Z", *_bar("2025-01-01T00:00:00")[1:]]])
    with pytest.raises(AcquisitionError, match="Unsupported header"):
        audit_export(root, WINDOWS)


def test_request_ledger_outside_bounds_fails(tmp_path):
    root = tmp_path / "export"
    root.mkdir()
    _ledger(root / "requests.csv", "Y2025", "2025.08-13 00:00:00".replace("-", "."),
            "2025.08.14 00:00:00", "DEVELOPMENT_ALREADY_INSPECTED")
    _csv(root / "2025-08-13_m1_raw.csv", BAR_HEADER, [_bar("2025-08-13T00:00:00")])
    with pytest.raises(AcquisitionError):
        audit_export(root, WINDOWS)


def test_missing_requests_ledger_fails(tmp_path):
    root = tmp_path / "export"
    root.mkdir()
    _csv(root / "2025-01-01_m1_raw.csv", BAR_HEADER, [_bar("2025-01-01T00:00:00")])
    with pytest.raises(AcquisitionError, match="Missing requests.csv"):
        audit_export(root, WINDOWS)


def test_empty_feed_days_are_reported_not_certified(tmp_path):
    root = tmp_path / "export"
    root.mkdir()
    _ledger(root / "requests.csv", "Y2025", "2025.01.01 00:00:00", "2025.01.02 00:00:00",
            "DEVELOPMENT_ALREADY_INSPECTED", status="EMPTY_FEED_NO_DATA_REPORTED")
    _csv(root / "2025-01-01_m1_raw.csv", BAR_HEADER, [])
    _csv(root / "2025-01-01_ticks_raw.csv", TICK_HEADER, [])
    result = audit_export(root, WINDOWS)
    assert result["requests"]["empty_days_reported"] == 1
    assert result["totals"]["m1_rows"] == 0
    assert result["coverage_claim"] is None


def test_audit_is_read_only(tmp_path):
    root = _minimal_export(tmp_path)
    before = {p.name: sha256_file(p) for p in root.glob("*.csv")}
    audit_export(root, WINDOWS)
    assert before == {p.name: sha256_file(p) for p in root.glob("*.csv")}