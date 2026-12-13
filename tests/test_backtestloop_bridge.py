import json

import pytest

from ag_edgelab.data.fingerprint import sha256_file
from ag_edgelab.diagnostics.backtestloop import (
    BacktestLoopReader, IntakeError, _NoRedirect, candidate_preflight,
    inspect_export, strict_json,
)


@pytest.mark.parametrize("path", ["/v1/jobs/1/run", "/v1/jobs/1/stop", "/v1/jobs/",
    "/v1/jobs/1/files/content", "https://evil.example/health", "/health?token=x", "/../health"])
def test_non_allowlisted_routes_never_reach_transport(path):
    calls = []
    client = BacktestLoopReader("SECRET", transport=lambda request: calls.append(request))
    with pytest.raises(IntakeError, match="allowlist"):
        client.get(path)
    assert not calls


def test_get_only_and_secret_not_in_url_or_repr():
    calls = []
    reader = BacktestLoopReader("SECRET", transport=lambda req: calls.append(req) or [])
    reader.get("/v1/market-data/providers")
    assert calls[0].get_method() == "GET"
    assert calls[0].get_header("Authorization") == "Bearer SECRET"
    assert "SECRET" not in calls[0].full_url and "SECRET" not in repr(reader)


def test_transport_exception_cannot_echo_key():
    def broken(_):
        raise RuntimeError("SECRET")
    with pytest.raises(IntakeError) as error:
        BacktestLoopReader("SECRET", transport=broken).get("/v1/market-data/providers")
    assert "SECRET" not in str(error.value)


def test_health_does_not_send_credentials():
    calls = []
    BacktestLoopReader("SECRET", transport=lambda r: calls.append(r) or {}).get("/health")
    assert calls[0].get_header("Authorization") is None


def test_authenticated_read_requires_key_before_network():
    with pytest.raises(IntakeError, match="API_KEY"):
        BacktestLoopReader(transport=lambda _: pytest.fail("network reached")).catalog()


def test_redirect_refused():
    with pytest.raises(IntakeError, match="Redirect"):
        _NoRedirect().redirect_request(None, None, 302, "", {}, "https://evil.example")


def pagination_page(number, total=501):
    return {"trades": [{"row": n} for n in range((number-1)*500, min(total, number*500))],
            "total": total, "page": number, "limit": 500, "total_pages": max(1, (total+499)//500)}


def test_pagination_collects_every_row():
    from urllib.parse import parse_qs, urlparse
    def transport(req):
        return pagination_page(int(parse_qs(urlparse(req.full_url).query)["page"][0]))
    rows = BacktestLoopReader("key", transport=transport).pages(1, 2, "trades")
    assert len(rows) == 501 and rows[-1] == {"row": 500}


@pytest.mark.parametrize("change", ["population", "page_number", "rows", "boolean", "budget"])
def test_pagination_fails_instead_of_returning_partial_population(change):
    calls = 0
    def transport(_):
        nonlocal calls
        calls += 1
        page = pagination_page(calls)
        if change == "population" and calls == 2:
            page["total"] = 502
        if change == "page_number":
            page["page"] = 5
        if change == "rows":
            page["trades"].pop()
        if change == "boolean":
            page["total"] = True
        return page
    with pytest.raises(IntakeError):
        BacktestLoopReader("key", transport=transport).pages(1, 2, "trades", max_pages=1 if change == "budget" else 100)


def exported():
    return {"schema": "BACKTESTLOOP_READ_ONLY_EXPORT_V1", "job_id": 1, "result_id": 2,
            "job": {"id": 1, "params": {"symbol": "EDITED_LATER"}, "metrics": {"profit_factor": 999}},
            "result": {"id": 2, "job_id": 1, "status": "complete", "params": {"symbol": "BTCUSD_PINNED", "timeframe": "5m"}},
            "trades": [{"entry_time": "2025-01-01T00:00:00Z", "exit_time": "2025-01-01T00:05:00Z",
                        "symbol": "BTCUSD_PINNED", "side": "long", "size": 1,
                        "entry_price": 100, "exit_price": 110, "pnl": 10, "commission": 1}],
            "orders": []}


CANDIDATE = {"strategy_id": "LSR", "pinned_evidence": {"symbol": "BTCUSD_PINNED"}}


def test_vendor_metrics_and_ambiguous_costs_never_become_net_authority():
    result = inspect_export(exported(), CANDIDATE)
    assert result["reported_closed_pnl_sum"] == "10"
    assert result["reported_commission_sum"] == "1"
    assert result["net_profit"] is result["net_r"] is result["profit_factor"] is None
    assert not result["verification_admissible"] and not result["promotion_allowed"]
    assert "INSTRUMENT_MISMATCH" not in result["blockers"]  # selected result, not edited job


def test_missing_commission_is_not_zero():
    data = exported()
    del data["trades"][0]["commission"]
    result = inspect_export(data, CANDIDATE)
    assert result["reported_commission_sum"] is None and "COMMISSION_MISSING" in result["blockers"]


def test_open_position_stays_visible():
    data = exported()
    data["trades"][0]["exit_time"] = None
    result = inspect_export(data, CANDIDATE)
    assert result["open_trades"] == 1 and "OPEN_TRADES_PRESENT" in result["blockers"]


def test_instrument_alias_does_not_establish_venue_parity():
    data = exported()
    data["result"]["params"]["symbol"] = "BTCUSDT"
    data["trades"][0]["symbol"] = "BTCUSDT"
    result = inspect_export(data, CANDIDATE)
    assert "INSTRUMENT_MISMATCH" in result["blockers"]


@pytest.mark.parametrize("change", ["job_id", "result_id", "naive_time", "negative_size", "nan_pnl", "wrong_symbol"])
def test_bad_result_rejected(change):
    data = exported()
    if change == "job_id": data["result"]["job_id"] = 9
    if change == "result_id": data["result"]["id"] = 9
    if change == "naive_time": data["trades"][0]["entry_time"] = "2025-01-01T00:00:00"
    if change == "negative_size": data["trades"][0]["size"] = -1
    if change == "nan_pnl": data["trades"][0]["pnl"] = "NaN"
    if change == "wrong_symbol": data["trades"][0]["symbol"] = "TSLA"
    with pytest.raises(IntakeError):
        inspect_export(data, CANDIDATE)


@pytest.mark.parametrize("payload", ['{"x":1,"x":2}', '{"x":NaN}'])
def test_json_ambiguity_rejected(payload):
    with pytest.raises(IntakeError): strict_json(payload)


def candidate_file(tmp_path):
    artifact = tmp_path / "source.mq5"
    artifact.write_text("source")
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"artifacts": {"source": {"path": str(artifact), "sha256": sha256_file(artifact)}},
                                "execution_state": {"initialization_eligible": True}}))
    path.with_suffix(".sha256").write_text(sha256_file(path))
    return path, artifact


def test_caller_ready_flag_cannot_clear_admission_blockers(tmp_path):
    path, _ = candidate_file(tmp_path)
    result = candidate_preflight(path)
    assert result["status"] == "BLOCKED" and not result["mt5_pin_generation_allowed"]


def test_candidate_tamper_is_not_reported_as_readiness(tmp_path):
    path, artifact = candidate_file(tmp_path)
    artifact.write_text("changed")
    with pytest.raises(IntakeError, match="hash-mismatched"):
        candidate_preflight(path)


def test_export_result_does_not_accept_foreign_result():
    def transport(request):
        return [{"id": 2, "job_id": 99}] if request.full_url.endswith("/results") else {"id": 1}
    with pytest.raises(IntakeError, match="belong"):
        BacktestLoopReader("key", transport=transport).export_result(1, 2)


def test_boolean_id_is_not_integer_identity():
    data = exported()
    data["job"]["id"] = True
    with pytest.raises(IntakeError, match="identities"):
        inspect_export(data, CANDIDATE)


def test_export_result_success_reads_only_selected_result():
    def transport(request):
        url = request.full_url
        if "/trades?" in url:
            return {"trades": [], "total": 0, "page": 1, "limit": 500, "total_pages": 0}
        if "/orders?" in url:
            return {"orders": [], "total": 0, "page": 1, "limit": 500, "total_pages": 1}
        if url.endswith("/results"):
            return [{"id": 2, "job_id": 1, "status": "complete"}]
        return {"id": 1}
    result = BacktestLoopReader("key", transport=transport).export_result(1, 2)
    assert result["result_id"] == 2 and result["trades"] == []
