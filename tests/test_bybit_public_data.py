"""WP2 fixtures only: no HTTP, historical datasets or strategy evaluation."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import parse_qs, urlparse

import pytest

from ag_edgelab.contracts.dataset import DatasetRole
from ag_edgelab.data.authority.cas import CasError
from ag_edgelab.data.authority.partition import (AccessStatus, DatasetPartitionRegistry,
                                                PartitionRecord, PartitionRole)
from ag_edgelab.data.authority.schema import CanonicalBar, canonical_dataset_hash, tick_size
from ag_edgelab.data.authority.sources.bybit_acquisition import (
    AcquisitionRequest, CRYPTO_24_7_UTC, acquire, milliseconds, parse_timestamp)
from ag_edgelab.data.authority.sources.bybit_public import (
    HttpResponse, PageCache, PublicClient, PublicDataError, decode_document)

UTC = timezone.utc
T = datetime(2024, 1, 1, tzinfo=UTC)
NOW = T + timedelta(days=1)
ROOT = Path(__file__).resolve().parents[1]


def candle(i, close="100.125", *, mark=False):
    row = [str(milliseconds(T + timedelta(minutes=i))), "100.12", "101.25", "99.5", close]
    return row if mark else row + ["2.125", "200.25"]


def funding(i, rate="0.0001"):
    return {"symbol": "BTCUSDT", "fundingRateTimestamp": str(milliseconds(T + timedelta(minutes=i))),
            "fundingRate": rate}


def response(rows, *, kind="candles", status=200, code=0, now=NOW, headers=None):
    result = {"category": "linear", "list": rows}
    if kind != "funding":
        result["symbol"] = "BTCUSDT"
    return HttpResponse(status, json.dumps({"retCode": code, "result": result,
                                            "time": milliseconds(now)}).encode(), headers or {})


class Transport:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, url, timeout):
        self.calls.append((url, timeout))
        assert self.replies, "unexpected HTTP request"
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def client(tmp_path, replies, *, now=NOW, **kwargs):
    transport = Transport(replies)
    sleeps = []
    c = PublicClient(PageCache(tmp_path / "external"), transport=transport,
                     clock=lambda: now, sleep=sleeps.append, **kwargs)
    return c, transport, sleeps


def request(kind="candles", n=5, **kwargs):
    return AcquisitionRequest("FIXTURE_ONLY", "WP2_CONTRACT_TEST", kind, T, T + timedelta(minutes=min(1, n - 1)),
                               T + timedelta(minutes=n), NOW, **kwargs)


def registry(req, **kwargs):
    record = PartitionRecord(dataset_id=req.dataset_id, dataset_hash="0" * 64,
                             candidate_family=req.candidate_family, role=PartitionRole.DEVELOPMENT,
                             start=T, end=NOW, access_status=AccessStatus.AVAILABLE, **kwargs)
    return DatasetPartitionRegistry([record])


def run(c, req=None, **kwargs):
    req = req or request()
    return acquire(c, req, registry(req), **kwargs)


@pytest.mark.parametrize("kind", ["candles", "mark", "funding"])
def test_pagination_overlap_sort_duplicates_and_half_open_parameters(tmp_path, kind):
    row = funding if kind == "funding" else lambda i: candle(i, mark=kind == "mark")
    c, transport, _ = client(tmp_path, [response([row(2), row(4), row(3)], kind=kind),
                                       response([row(1), row(2), row(0)], kind=kind)])
    result = run(c, request(kind), page_limit=3)
    assert len(result.records) == 5 and result.duplicate_rows == 1
    assert len(result.warmup_records) == 1 and len(result.evaluated_records) == 4
    timestamps = [r["timestamp_utc"] for r in result.records]
    assert timestamps == sorted(set(timestamps))
    params = [parse_qs(urlparse(url).query) for url, _ in transport.calls]
    end_key = "endTime" if kind == "funding" else "end"
    start_key = "startTime" if kind == "funding" else "start"
    assert params[0][end_key] == [str(milliseconds(T + timedelta(minutes=5)) - 1)]
    assert params[1][end_key] == [str(milliseconds(T + timedelta(minutes=2)) - 1)]
    assert all(p[start_key] == [str(milliseconds(T))] for p in params)
    assert all(p["category"] == ["linear"] and p["symbol"] == ["BTCUSDT"] for p in params)
    assert all(timeout == 10 for _, timeout in transport.calls)
    if kind == "funding":
        assert result.coverage["expected"] is None
        assert not result.bars
    else:
        assert result.coverage["status"] == "COMPLETE"
        assert all(b.tick_volume is None and b.bid is None and b.ask is None for b in result.bars)
        assert all(b.real_volume is None for b in result.bars) if kind == "mark" else True


@pytest.mark.parametrize("kind", ["candles", "mark", "funding"])
def test_conflicting_duplicates_fail(tmp_path, kind):
    rows = ([funding(0), funding(0, "0.0002")] if kind == "funding" else
            [candle(0, mark=kind == "mark"), candle(0, "100.25", mark=kind == "mark")])
    c, _, _ = client(tmp_path, [response(rows, kind=kind)])
    with pytest.raises(PublicDataError, match="conflicting duplicate"):
        run(c, request(kind))


def test_missing_leading_internal_trailing_bars_and_empty_page(tmp_path):
    c, _, _ = client(tmp_path, [response([candle(3), candle(1)]), response([])])
    result = run(c)
    assert result.coverage["missing_closed_bars"] == 3
    assert len(result.coverage["gaps"]) == 3
    assert result.coverage["status"] == "INCOMPLETE"
    assert result.coverage["research_admitted"] is False
    assert len(result.records) == 2  # no fill


def test_empty_history_is_not_complete(tmp_path):
    c, _, _ = client(tmp_path, [response([])])
    assert run(c).coverage["missing_closed_bars"] == 5


def test_24_7_grid_includes_weekend_and_year_boundary():
    start = datetime(2023, 12, 31, 23, 59, tzinfo=UTC)
    windows = CRYPTO_24_7_UTC.windows(start, start + timedelta(minutes=2))
    assert sum((e - s).total_seconds() for s, e in windows) == 120


def test_unclosed_capture_is_never_promoted_by_cache_resume(tmp_path):
    early = T + timedelta(minutes=4, seconds=30)
    req = replace(request(), asof=early)
    c, _, _ = client(tmp_path, [response([candle(i) for i in range(5)], now=early)], now=early)
    first = run(c, req)
    assert len(first.records) == 4 and len(first.unclosed_timestamps) == 1
    assert first.coverage["unclosed_requested"] == 1
    assert not list((c.cache.root / "requests").glob("*.json"))
    later = T + timedelta(minutes=6)
    c2, transport, _ = client(tmp_path, [response([candle(i) for i in range(5)], now=later)], now=later)
    second = run(c2, replace(req, asof=later))
    assert len(second.records) == 5 and len(transport.calls) == 1


def test_future_asof_is_rejected_before_http(tmp_path):
    c, transport, _ = client(tmp_path, [])
    with pytest.raises(PublicDataError, match="exceeds acquisition clock"):
        run(c, replace(request(), asof=NOW + timedelta(days=1)))
    assert not transport.calls


@pytest.mark.parametrize("value", ["1704067200", "1704067200000000", "1704067200001", "abc", 1704067200000])
def test_timestamp_units_are_not_guessed(value):
    with pytest.raises(PublicDataError):
        parse_timestamp(value)


@pytest.mark.parametrize("field,value", [
    ("role", DatasetRole.OOS), ("role", DatasetRole.VALIDATION), ("role", DatasetRole.SEALED_OOS),
    ("role", DatasetRole.FORWARD), ("exposure", "DEV_VALIDATION"), ("exposure", "BURNED_HOLDOUT"),
])
def test_dataset_role_boundaries(field, value):
    with pytest.raises(PermissionError):
        replace(request(), **{field: value})


def test_partition_guard_precedes_cache_and_http_and_includes_warmup(tmp_path):
    c, transport, _ = client(tmp_path, [])
    req = request()
    reg = registry(req)
    outside = replace(req, start=T - timedelta(minutes=1))
    with pytest.raises(PermissionError):
        acquire(c, outside, reg)
    protected = PartitionRecord(dataset_id=req.dataset_id, dataset_hash="1" * 64,
            candidate_family="OTHER_FAMILY", role=PartitionRole.SEALED_HOLDOUT,
            start=T, end=NOW, sealed=True, access_status=AccessStatus.SEALED)
    reg.add(protected)
    with pytest.raises(PermissionError):
        acquire(c, req, reg)
    with pytest.raises(ValueError):
        acquire(c, req, DatasetPartitionRegistry())
    assert not transport.calls and not c.cache.root.exists()


@pytest.mark.parametrize("mutation", ["naive", "unaligned", "inverted", "too_long", "session"])
def test_explicit_interval_contract(mutation):
    req = request()
    kw = {"naive": {"start": T.replace(tzinfo=None)},
          "unaligned": {"end": req.end + timedelta(seconds=1)},
          "inverted": {"end": T}, "too_long": {"end": T + timedelta(days=367)},
          "session": {"session_id": "FX_24_5"}}[mutation]
    with pytest.raises(PublicDataError):
        replace(req, **kw)


@pytest.mark.parametrize("status,code", [(400, 0), (401, 0), (403, 0), (404, 0), (200, 10001)])
def test_nonretryable_http_api_errors_fail_without_retry(tmp_path, status, code):
    c, transport, _ = client(tmp_path, [response([], status=status, code=code)])
    with pytest.raises(PublicDataError):
        run(c)
    assert len(transport.calls) == 1
    assert list((c.cache.root / "objects").rglob("*"))  # response bytes preserved


@pytest.mark.parametrize("first", [TimeoutError(), ConnectionError(), response([], status=500),
                                   response([], status=429, headers={"Retry-After": "2"}),
                                   response([], code=10006)])
def test_bounded_transient_retries(tmp_path, first):
    c, transport, sleeps = client(tmp_path, [first, response([candle(0)])])
    run(c, request(n=1))
    assert len(transport.calls) == 2 and len(sleeps) == 3
    if isinstance(first, HttpResponse) and first.status == 429:
        assert 2 in sleeps


def test_retry_exhaustion_and_rate_wait_bound(tmp_path):
    c, transport, _ = client(tmp_path, [TimeoutError(), TimeoutError()], attempts=2)
    with pytest.raises(PublicDataError, match="budget exhausted"):
        run(c)
    assert len(transport.calls) == 2
    c, transport, _ = client(tmp_path / "other", [response([], status=429, headers={"Retry-After": "600"})])
    with pytest.raises(PublicDataError, match="resume later"):
        run(c)
    assert len(transport.calls) == 1


@pytest.mark.parametrize("body", [b"not json", b'[]', b'{"retCode":0,"retCode":1}',
                                  b'{"retCode":false}', b'{"retCode":0,"time":1704153600000,"result":{}}'])
def test_malformed_response_fails(tmp_path, body):
    c, _, _ = client(tmp_path, [HttpResponse(200, body, {})])
    with pytest.raises(PublicDataError):
        run(c)


def test_cache_corruption_never_refetches_silently(tmp_path):
    c, _, _ = client(tmp_path, [response([candle(0)])])
    first = run(c, request(n=1))
    digest = first.receipts[0]["body_sha256"]
    c.cache.cas.path_for(digest).write_bytes(b"corrupt")
    c2, transport, _ = client(tmp_path, [])
    with pytest.raises(CasError):
        run(c2, request(n=1))
    assert not transport.calls


def test_cache_index_and_receipt_corruption_rejected(tmp_path):
    c, _, _ = client(tmp_path, [response([candle(0)])])
    run(c, request(n=1))
    index = next((c.cache.root / "requests").glob("*.json"))
    pointer = decode_document(index.read_bytes())
    c.cache.cas.path_for(pointer["receipt_sha256"]).write_bytes(b"changed metadata")
    with pytest.raises(CasError):
        run(c, request(n=1))
    index.write_bytes(b"torn")
    with pytest.raises(PublicDataError):
        run(c, request(n=1))


def test_interrupted_acquisition_resumes_verified_pages(tmp_path):
    c, transport, _ = client(tmp_path, [response([candle(4), candle(3), candle(2)]), TimeoutError()], attempts=1)
    with pytest.raises(PublicDataError, match="budget exhausted"):
        run(c, page_limit=3)
    orphan = c.cache.root / "requests" / "orphan.part"
    orphan.write_bytes(b"unfinished")
    c2, transport2, _ = client(tmp_path, [response([candle(1), candle(0)])])
    resumed = run(c2, page_limit=3)
    assert len(transport.calls) == 2 and len(transport2.calls) == 1
    assert resumed.coverage["status"] == "COMPLETE"
    assert orphan.read_bytes() == b"unfinished"


def test_dataset_identity_excludes_retrieval_metadata_cache_path_and_page_layout(tmp_path):
    c1, _, _ = client(tmp_path / "a", [response([candle(i) for i in range(5)])])
    c2, _, _ = client(tmp_path / "b", [response([candle(4), candle(3), candle(2)]),
                                     response([candle(1), candle(0)])], now=NOW + timedelta(days=1))
    r1, r2 = run(c1), run(c2, page_limit=3)
    assert r1.dataset_sha256 == r2.dataset_sha256
    assert r1.raw_tree_sha256 != r2.raw_tree_sha256
    assert r1.receipts != r2.receipts


def test_verified_cache_hit_uses_original_raw_bytes(tmp_path):
    body = response([candle(0)])
    c, _, _ = client(tmp_path, [body])
    r1 = run(c, request(n=1))
    c2, transport, _ = client(tmp_path, [])
    r2 = run(c2, request(n=1))
    assert r1 == r2 and not transport.calls
    assert c2.cache.cas.get_bytes(r1.receipts[0]["body_sha256"]) == body.body


def test_no_stall_or_unbounded_page_loop(tmp_path):
    c, _, _ = client(tmp_path, [response([candle(4)]), response([candle(4)])])
    with pytest.raises(PublicDataError, match="no progress"):
        run(c)
    c, _, _ = client(tmp_path / "budget", [response([candle(4)])])
    with pytest.raises(PublicDataError, match="page budget"):
        run(c, max_pages=1)


def test_funding_schedule_is_explicit_never_assumed_or_filled(tmp_path):
    req = request("funding")
    c, _, _ = client(tmp_path, [response([funding(4), funding(0)], kind="funding")])
    schedule = tuple(T + timedelta(minutes=i) for i in (0, 2, 4))
    r = run(c, req, funding_schedule=schedule, funding_schedule_authority="a" * 64)
    assert len(r.records) == 2 and r.coverage["status"] == "INCOMPLETE"
    assert r.coverage["missing_timestamps"] == [schedule[1].isoformat()]
    with pytest.raises(PublicDataError, match="authority hash"):
        run(c, req, funding_schedule=schedule)


def test_reuses_canonical_resampling_without_leaking_forming_or_crossing_warmup(tmp_path):
    c, _, _ = client(tmp_path, [response([candle(i) for i in range(10)])])
    r = run(c, replace(request(n=10), evaluation_start=T + timedelta(minutes=5)))
    derived, audit = r.derive("M5")
    assert len(derived) == 2 and audit["fully_covered_buckets"] == 2
    assert audit["dataset_sha256"] == canonical_dataset_hash(derived)
    assert not audit["research_admitted"]
    crossing = replace(r, request=replace(r.request, evaluation_start=T + timedelta(minutes=3)))
    assert len(crossing.derive("M5")[0]) == 1


def test_price_precision_storage_does_not_assert_historical_tick(tmp_path):
    with pytest.raises(ValueError, match="historical tick"):
        tick_size("BTCUSDT")
    bad = candle(0, "100.123456789")
    c, _, _ = client(tmp_path, [response([bad])])
    with pytest.raises(PublicDataError, match="no rounding"):
        run(c, request(n=1))


@pytest.mark.parametrize("symbol,price,decimals", [("EURUSD", 1.23456, 5), ("GBPUSD", 1.23456, 5),
                                                   ("USDJPY", 123.456, 3), ("XAUUSD", 2000.125, 3)])
def test_fx_serialization_and_tick_contract_unchanged(symbol, price, decimals):
    b = CanonicalBar(timestamp_utc=T, symbol=symbol, open=price, high=price, low=price, close=price)
    rendered = f"{price:.{decimals}f}"
    assert b.to_row() == f"2024-01-01T00:00:00Z,{symbol}," + ",".join([rendered] * 4) + ",,,,,"
    assert tick_size(symbol) == 10 ** -decimals


def test_cache_cannot_be_inside_git():
    with pytest.raises(PublicDataError, match="outside Git"):
        PageCache(ROOT / "data" / "external" / "bybit")


def test_cli_help_dry_run_and_execution_boundary(tmp_path):
    script = str(ROOT / "scripts" / "acquire_bybit_public.py")
    help_result = subprocess.run([sys.executable, script, "--help"], capture_output=True, text=True)
    assert help_result.returncode == 0 and "--dry-run" in help_result.stdout
    args = [sys.executable, script, "--kind", "mark", "--start", T.isoformat(),
            "--evaluation-start", T.isoformat(), "--end", (T + timedelta(minutes=5)).isoformat(),
            "--asof", NOW.isoformat(), "--dry-run"]
    result = subprocess.run(args, cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0
    doc = json.loads(result.stdout)
    assert doc["network_performed"] is False and doc["cache_written"] is False
    assert doc["parameters"]["end"] == milliseconds(T + timedelta(minutes=5)) - 1
    assert list(tmp_path.iterdir()) == []
    assert subprocess.run(args + ["--acquire"], capture_output=True).returncode == 2


def test_existing_dataset_manifest_and_cas_provenance_are_reusable(tmp_path):
    c, _, _ = client(tmp_path, [response([candle(0)])])
    r = run(c, request(n=1))
    stored = decode_document(c.cache.cas.get_bytes(r.dataset_sha256))
    provenance = decode_document(c.cache.cas.get_bytes(r.provenance_sha256))
    assert stored["records"][0] == r.records[0]
    assert provenance["dataset_sha256"] == r.dataset_sha256
    assert provenance["research_admitted"] is False
    manifest = r.manifest
    assert manifest.metadata["admission"] == "NOT_ADMITTED"
    assert manifest.lineage["provenance_sha256"] == r.provenance_sha256
    assert c.cache.cas.get_text(manifest.artifacts[0].sha256).startswith("# EDGELAB_CANONICAL_BAR_V1")


@pytest.mark.parametrize("bad", ["shape", "ohlc", "negative_volume", "seconds", "wrong_symbol", "outside"])
def test_invalid_rows_fail_without_repair(tmp_path, bad):
    row = candle(0)
    reply = response([row])
    if bad == "shape":
        row.pop()
    elif bad == "ohlc":
        row[2] = "1"
    elif bad == "negative_volume":
        row[5] = "-1"
    elif bad == "seconds":
        row[0] = "1704067200"
    elif bad == "wrong_symbol":
        d = json.loads(reply.body)
        d["result"]["symbol"] = "ETHUSDT"
        reply = HttpResponse(200, json.dumps(d).encode(), {})
    else:
        row = candle(5)  # exact exclusive end
    if bad != "wrong_symbol":
        reply = response([row])
    c, _, _ = client(tmp_path, [reply])
    with pytest.raises(PublicDataError):
        run(c)


def test_conflict_across_overlapping_pages_is_not_lost(tmp_path):
    c, _, _ = client(tmp_path, [response([candle(4), candle(3), candle(2)]),
                              response([candle(2, "100.25"), candle(1), candle(0)])])
    with pytest.raises(PublicDataError, match="conflicting duplicate"):
        run(c, page_limit=3)


def test_successful_page_with_exhausted_limit_obeys_reset_header(tmp_path):
    headers = {"X-Bapi-Limit-Status": "0", "X-Bapi-Limit-Reset-Timestamp": str(milliseconds(NOW) + 2000)}
    c, _, sleeps = client(tmp_path, [response([candle(0)], headers=headers)])
    run(c, request(n=1))
    assert 2 in sleeps


def test_capture_server_time_must_prove_closure(tmp_path):
    server_time = T + timedelta(seconds=30)
    c, _, _ = client(tmp_path, [response([candle(0)], now=server_time)])
    r = run(c, request(n=1))
    assert not r.records and len(r.unclosed_timestamps) == 1
    assert r.coverage["missing_closed_bars"] == 1


def test_cache_wrong_request_pointer_fails_closed(tmp_path):
    c, _, _ = client(tmp_path, [response([candle(0)])])
    run(c, request(n=1))
    index = next((c.cache.root / "requests").glob("*.json"))
    pointer = decode_document(index.read_bytes())
    receipt = decode_document(c.cache.cas.get_bytes(pointer["receipt_sha256"]))
    receipt["request"]["parameters"]["symbol"] = "OTHER"
    from ag_edgelab.data.fingerprint import canonical_json
    wrong = c.cache.cas.put_text(canonical_json(receipt))
    index.write_text(json.dumps({"receipt_sha256": wrong}), encoding="utf-8")
    with pytest.raises(PublicDataError, match="request/status mismatch"):
        run(c, request(n=1))


def test_raw_object_identity_binds_request_even_for_identical_response_bodies(tmp_path):
    c, _, _ = client(tmp_path, [response([]), response([])])
    a = run(c, request(n=1))
    b = run(c, request(n=2))
    assert a.receipts[0]["body_sha256"] == b.receipts[0]["body_sha256"]
    assert a.receipts[0]["raw_object"]["raw_id"] != b.receipts[0]["raw_object"]["raw_id"]
    assert a.raw_tree_sha256 != b.raw_tree_sha256


@pytest.mark.parametrize("reset", ["NaN", "Infinity", "-1"])
def test_malformed_reset_timestamp_cannot_be_silently_ignored(tmp_path, reset):
    c, _, _ = client(tmp_path, [response([], status=429, headers={
        "X-Bapi-Limit-Status": "0", "X-Bapi-Limit-Reset-Timestamp": reset})])
    with pytest.raises(PublicDataError, match="malformed rate-limit"):
        run(c)
