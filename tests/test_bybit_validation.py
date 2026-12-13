"""WP2.1 deterministic orchestration only; all responses/authority are synthetic."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from ag_edgelab.data.authority.partition import PartitionRole
from ag_edgelab.data.authority.sources.bybit_acquisition import milliseconds
from ag_edgelab.data.authority.sources.bybit_public import HttpResponse, PublicDataError
from ag_edgelab.data.authority.sources.bybit_validation import (
    FixtureAuthorizationBlocked, authorize_fixture, blocked_manifest, run_validation)
from ag_edgelab.data.fingerprint import sha256_json

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = json.loads((ROOT / "config/validation/bybit_wp21_fixture.json").read_text(encoding="utf-8"))
T = datetime.fromisoformat(FIXTURE["start"])
NOW = T + timedelta(days=3)


def synthetic_authority():
    # Pure unit-test authority. Never written to governance or used with HTTP.
    return {"dataset_registry": {FIXTURE["fixture_id"]: {
        "pipeline_validation_authorization": {
            "status": "OWNER_APPROVED", "owner_ruling_ref": "SYNTHETIC_UNIT_TEST_ONLY_NOT_AN_OWNER_RULING",
            "fixture_contract_sha256": sha256_json(FIXTURE),
            "exposure_classification": FIXTURE["exposure_classification"],
            "raw_retrieval_authorized": True, "strategy_evaluation_authorized": False,
            "research_evidence_admitted": False, "unseen_strategy_evidence": False},
        "partition_records": [{"dataset_id": FIXTURE["fixture_id"],
            "dataset_hash": sha256_json({"source": "SYNTHETIC_120_MINUTE_FIXTURE", "price": "100.12"}),
            "role": "DEVELOPMENT", "candidate_family": "PIPELINE_VALIDATION_ONLY",
            "start": FIXTURE["start"], "end": FIXTURE["end"], "access_status": "AVAILABLE"}]}}}


class SyntheticTransport:
    def __init__(self, drop=(), overlap=False, funding_empty=False):
        self.calls = []
        self.drop, self.overlap, self.funding_empty = set(drop), overlap, funding_empty

    def __call__(self, url, timeout):
        self.calls.append(url)
        query = parse_qs(urlparse(url).query)
        assert timeout == 5 and query["category"] == ["linear"] and query["symbol"] == ["BTCUSDT"]
        is_funding = "/funding/history" in url
        kind = "funding" if is_funding else "mark" if "mark-price" in url else "candles"
        start = int(query["startTime" if is_funding else "start"][0])
        end = int(query["endTime" if is_funding else "end"][0])
        limit = int(query["limit"][0])
        rows = []
        if is_funding:
            if not self.funding_empty and start <= milliseconds(T) <= end:
                rows = [{"symbol": "BTCUSDT", "fundingRate": "-0.00005",
                         "fundingRateTimestamp": str(milliseconds(T))}]
        else:
            times = [milliseconds(T + timedelta(minutes=i)) for i in range(120)
                     if i not in self.drop and start <= milliseconds(T + timedelta(minutes=i)) <= end]
            rows = [self.bar(t, kind) for t in sorted(times, reverse=True)[:limit]]
            # Repeat the prior boundary only after a prior page actually ran.
            if self.overlap and end < milliseconds(T + timedelta(hours=2)) - 1:
                rows = [self.bar(end + 1, kind)] + rows[:limit - 1]
        result = {"category": "linear", "list": rows}
        if not is_funding:
            result["symbol"] = "BTCUSDT"
        return HttpResponse(200, json.dumps({"retCode": 0, "result": result,
                                             "time": milliseconds(NOW)}).encode(), {})

    @staticmethod
    def bar(timestamp, kind):
        row = [str(timestamp), "100.12", "101.25", "99.5", "100.125"]
        return row + ["2", "200.25"] if kind == "candles" else row


def run(tmp_path, transport=None, authority=None, fixture=None):
    transport = transport or SyntheticTransport()
    result = run_validation(fixture or FIXTURE, authority or synthetic_authority(), tmp_path / "cas",
                            network_opt_in=True, transport=transport, clock=lambda: NOW, sleep=lambda _: None)
    return result, transport


def test_all_three_streams_multiple_pages_raw_provenance_cache_and_derivation(tmp_path):
    result, transport = run(tmp_path)
    assert result["status"] == "VALIDATED_NOT_ADMITTED"
    assert len(transport.calls) == result["http_attempts"] == 7
    for kind in ("candles", "mark"):
        stream = result["streams"][kind]
        assert stream["rows"] == 120
        assert stream["warmup_rows"] == stream["pipeline_period_rows"] == 60
        assert stream["coverage"]["status"] == "COMPLETE"
        assert stream["http_attempts_first_run"] == 3
        assert stream["cache_replay"]["http_attempts"] == 0
        assert stream["cache_replay"]["dataset_identity_stable"]
        assert len(stream["raw_pages"]) == 3
        assert all(p["byte_size"] > 0 and len(p["body_sha256"]) == 64 for p in stream["raw_pages"])
        assert stream["derivations"]["M5"]["rows"] == 24
        assert stream["derivations"]["H1"]["rows"] == 2
        assert all(d["partial_buckets_accepted"] == 0 for d in stream["derivations"].values())
    funding = result["streams"]["funding"]
    assert funding["rows"] == 1
    assert funding["coverage"]["expected"] is None
    assert funding["coverage"]["status"] == "NOT_ESTIMABLE_MISSING_HISTORICAL_SCHEDULE"
    assert not result["research_evidence_admitted"] and not result["unseen_strategy_evidence"]
    assert result["crypto_data_adapter_authority"] == "NONE"


@pytest.mark.parametrize("drop", [(0,), (10,), (119,), (0, 10, 119)])
def test_gap_or_partial_edge_cannot_leak_into_accepted_derivation(tmp_path, drop):
    result, _ = run(tmp_path, SyntheticTransport(drop=drop))
    assert result["status"] == "INCOMPLETE_VALIDATION"
    for kind in ("candles", "mark"):
        assert result["streams"][kind]["coverage"]["missing_closed_bars"] == len(drop)
        assert result["streams"][kind]["derivations"] == {"status": "BLOCKED_SOURCE_GAPS_OR_UNCLOSED_BARS"}


def test_overlap_pages_keep_dataset_identity_and_account_duplicates(tmp_path):
    ordinary, _ = run(tmp_path / "ordinary")
    overlap, _ = run(tmp_path / "overlap", SyntheticTransport(overlap=True))
    for kind in ("candles", "mark"):
        assert ordinary["streams"][kind]["dataset_sha256"] == overlap["streams"][kind]["dataset_sha256"]
        assert overlap["streams"][kind]["duplicate_rows"] == 3
        assert overlap["streams"][kind]["http_attempts_first_run"] == 4


def test_missing_funding_is_not_invented(tmp_path):
    result, _ = run(tmp_path, SyntheticTransport(funding_empty=True))
    stream = result["streams"]["funding"]
    assert stream["rows"] == 0 and stream["coverage"]["expected"] is None
    assert stream["timestamp_decimal_row_schema"] == "NOT_OBSERVED_EMPTY_STREAM"


def test_opt_in_does_not_replace_registration(tmp_path):
    transport = SyntheticTransport()
    with pytest.raises(FixtureAuthorizationBlocked, match="absent"):
        run_validation(FIXTURE, {"dataset_registry": {}}, tmp_path / "not_created", network_opt_in=True,
                       transport=transport)
    assert not transport.calls and not (tmp_path / "not_created").exists()
    with pytest.raises(FixtureAuthorizationBlocked, match="opt-in"):
        run_validation(FIXTURE, synthetic_authority(), tmp_path / "not_created", network_opt_in=False,
                       transport=transport)
    assert not transport.calls


@pytest.mark.parametrize("key,value", [("status", "PROPOSED"), ("owner_ruling_ref", None),
    ("fixture_contract_sha256", "bad"), ("raw_retrieval_authorized", False),
    ("unseen_strategy_evidence", True), ("research_evidence_admitted", True),
    ("strategy_evaluation_authorized", True)])
def test_proposed_or_mismatched_permission_does_not_unlock_http(tmp_path, key, value):
    authority = synthetic_authority()
    authority["dataset_registry"][FIXTURE["fixture_id"]]["pipeline_validation_authorization"][key] = value
    transport = SyntheticTransport()
    with pytest.raises(FixtureAuthorizationBlocked):
        run(tmp_path, transport, authority)
    assert not transport.calls and not (tmp_path / "cas").exists()


@pytest.mark.parametrize("role", ["OOS", "WALK_FORWARD", "SEALED_HOLDOUT"])
def test_registration_never_bypasses_partition_guard(tmp_path, role):
    authority = synthetic_authority()
    record = authority["dataset_registry"][FIXTURE["fixture_id"]]["partition_records"][0]
    record["role"] = role
    if role == "SEALED_HOLDOUT":
        record.update(sealed=True, access_status="SEALED")
    transport = SyntheticTransport()
    with pytest.raises(FixtureAuthorizationBlocked):
        run(tmp_path, transport, authority)
    assert not transport.calls


def test_blocked_manifest_contains_no_fabricated_data_identities():
    result = blocked_manifest(FIXTURE, "not registered", opt_in=True)
    assert result["http_attempts"] == 0
    assert all(s["dataset_sha256"] is None and s["raw_tree_sha256"] is None for s in result["streams"].values())


def test_scope_cannot_be_extended_by_network_flag(tmp_path):
    fixture = deepcopy(FIXTURE)
    fixture["end"] = (T + timedelta(hours=3)).isoformat()
    with pytest.raises(PublicDataError, match="two aligned hours"):
        run(tmp_path, fixture=fixture)
