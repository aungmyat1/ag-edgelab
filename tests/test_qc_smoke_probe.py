"""Offline boundary tests; fake QC objects do not establish LEAN compatibility."""
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
from types import ModuleType, SimpleNamespace as NS
import sys

import pytest


@pytest.fixture
def probe(monkeypatch):
    api = ModuleType("AlgorithmImports")
    api.QCAlgorithm = type("QCAlgorithm", (), {})
    api.OrderStatus = NS(**{name: name for name in (
        "NEW", "SUBMITTED", "PARTIALLY_FILLED", "FILLED", "CANCELED", "INVALID",
        "CANCEL_PENDING", "UPDATE_SUBMITTED")})
    monkeypatch.setitem(sys.modules, "AlgorithmImports", api)
    path = Path(__file__).parents[1] / "research/quantconnect_smoke/main.py"
    spec = importlib.util.spec_from_file_location("qc_smoke_test_only", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    obj = module.BybitEngineeringSmoke()
    obj.utc_time = "2024-06-03T00:00:00Z"
    obj.events = []
    obj.entry = obj.stop = obj.target = None
    obj.exit_seen = obj.collision = False
    obj.exit_order_ids = set()
    return obj


def test_live_mode_refused_before_any_platform_setup(probe):
    probe.live_mode = True
    with pytest.raises(RuntimeError, match="BACKTEST_ONLY"):
        probe.initialize()
    with pytest.raises(RuntimeError, match="BACKTEST_ONLY"):
        probe.on_data(None)


def test_event_overflow_is_explicit_not_truncated(probe):
    for _ in range(128):
        probe.record("TEST")
    assert [e["sequence_no"] for e in probe.events] == list(range(1, 129))
    with pytest.raises(RuntimeError, match="NO_SILENT_TRUNCATION"):
        probe.record("OVERFLOW")


def test_exit_fill_cancels_sibling_and_detects_second_fill(probe):
    cancellations = []
    def ticket(order_id):
        return NS(order_id=order_id, cancel=lambda reason:
                  (cancellations.append(order_id) or NS(is_success=True)))
    probe.entry, probe.stop, probe.target = ticket(1), ticket(2), ticket(3)
    probe.on_order_event(NS(order_id=2, status="FILLED", fill_quantity=-1))
    assert cancellations == [3]
    assert probe.exit_seen and not probe.collision
    probe.on_order_event(NS(order_id=2, status="FILLED", fill_quantity=-1))
    assert not probe.collision
    probe.on_order_event(NS(order_id=3, status="FILLED", fill_quantity=-1))
    assert probe.collision


def _import_verifier():
    path = Path(__file__).parents[1] / "research/quantconnect_smoke/verify_export.py"
    spec = importlib.util.spec_from_file_location("qc_smoke_verifier_test_only", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_downloaded_log(path, payload):
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    digest = hashlib.sha256(raw).hexdigest()
    encoded = base64.b64encode(raw).decode("ascii")
    path.write_text(
        f"2024-06-10T00:00:00Z SMOKE_EXPORT_V1 bytes={len(raw)} "
        f"sha256={digest} data={encoded}\n", encoding="utf-8")
    return digest, len(raw)


def _valid_payload():
    return {
        "schema": "QC_BYBIT_ENGINEERING_SMOKE_V1",
        "probe_id": "QC_BYBIT_STUB_V1",
        "edge_status": "UNVERIFIED",
        "mechanics_pass": False,
        "entry_filled": False,
        "protective_orders_submitted": False,
        "update_verified": False,
        "oco_collision": False,
        "events": [{"sequence_no": 1, "kind": "ENTRY_SUBMITTED"}],
    }


def test_log_export_route_produces_verifiable_derived_payload(probe, tmp_path):
    logs, errors = [], []
    probe.log, probe.error = logs.append, errors.append
    probe.project_id, probe.symbol = 40763549, "BTCUSDT"
    probe.portfolio = {"BTCUSDT": NS(quantity=0)}
    probe.interval = ["2024-06-03T00:00:00Z", "2024-06-10T00:00:00Z"]
    probe.resolution_name, probe.data_events = "minute", 0
    probe.entry_terminal = "NOT_SUBMITTED"
    probe.entry_filled = probe.protections_submitted = probe.update_verified = False
    probe.exit_seen = probe.collision = False
    probe.on_end_of_algorithm()
    assert not errors
    assert len(logs) == 2
    assert logs[0].startswith("SMOKE_EXPORT_V1 ")
    assert "BACKTEST_LOG_DOWNLOAD" in json.loads(
        base64.b64decode(logs[0].split(" data=", 1)[1]))["export_route"]
    path = tmp_path / "downloaded.log"
    path.write_text("\n".join(logs), encoding="utf-8")
    payload = json.loads(base64.b64decode(logs[0].split(" data=", 1)[1]))
    assert not payload["mechanics_pass"]
    assert not payload["export_download_verified"]
    assert payload["edge_status"] == "UNVERIFIED"
    metadata = logs[0].split("SMOKE_EXPORT_V1 ", 1)[1].split()
    digest = metadata[1].split("=", 1)[1]
    byte_count = int(metadata[0].split("=", 1)[1])
    result = _import_verifier().verify(path, digest, byte_count)
    assert result["download_integrity"] == "PASS"
    assert result["platform_authenticity"] == "NOT_PROVEN_BY_HASH"


def test_log_export_verifier_rejects_reordered_events(tmp_path):
    payload = _valid_payload()
    payload["events"] = [
        {"sequence_no": 2, "kind": "SECOND"},
        {"sequence_no": 1, "kind": "FIRST"},
    ]
    path = tmp_path / "downloaded.log"
    digest, byte_count = _write_downloaded_log(path, payload)
    with pytest.raises(ValueError, match="sequence"):
        _import_verifier().verify(path, digest, byte_count)


def test_log_export_verifier_rejects_integrity_mismatch(tmp_path):
    path = tmp_path / "downloaded.log"
    digest, byte_count = _write_downloaded_log(path, _valid_payload())
    with pytest.raises(ValueError, match="SHA-256"):
        _import_verifier().verify(path, "0" * 64, byte_count)
