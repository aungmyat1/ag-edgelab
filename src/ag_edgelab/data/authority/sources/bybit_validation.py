"""Opt-in WP2.1 orchestration, preserving existing acquisition/partition guards.

No new role or admission authority is defined here. An absent authoritative
fixture registration blocks all requests. Tests inject synthetic authority and
transport; the operational CLI reads only the repository's authoritative log.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

from ag_edgelab.data.authority.partition import DatasetPartitionRegistry, PartitionRecord
from ag_edgelab.data.authority.schema import canonical_dataset_hash
from ag_edgelab.data.fingerprint import canonical_json, sha256_json
from .bybit_acquisition import AcquisitionRequest, acquire
from .bybit_public import PageCache, PublicClient, PublicDataError, public_get

UTC = timezone.utc
EXPOSURE = "PIPELINE_VALIDATION_EXPOSED_NOT_UNSEEN"


class FixtureAuthorizationBlocked(PermissionError):
    pass


def fixture_requests(fixture: dict) -> tuple[AcquisitionRequest, ...]:
    """Validate the narrow predeclared scope; not a real role assignment."""
    required_false = ("unseen_strategy_evidence", "strategy_evaluation_authorized",
                      "research_evidence_admitted", "crypto_authority_promotion_authorized")
    if (fixture.get("exposure_classification") != EXPOSURE or
            any(fixture.get(k) is not False for k in required_false) or
            fixture.get("streams") != ["candles", "mark", "funding"] or
            fixture.get("instrument") != "BTCUSDT" or fixture.get("category") != "linear" or
            fixture.get("timeframe") != "M1" or
            fixture.get("funding_schedule") is not None or fixture.get("funding_schedule_authority") is not None or
            fixture.get("page_limit") != 40 or fixture.get("max_pages_per_stream") != 5 or
            fixture.get("attempts_per_page") != 2 or fixture.get("socket_timeout_seconds") != 5 or
            fixture.get("max_retry_delay_seconds") != 5):
        raise PublicDataError("fixture is outside bounded WP2.1 validation contract")
    times = tuple(datetime.fromisoformat(fixture[k]) for k in ("start", "evaluation_start", "end", "asof"))
    start, split, end, _ = times
    if (end - start != timedelta(hours=2) or split - start != timedelta(hours=1) or
            start.minute or start.second):
        raise PublicDataError("fixture requires two aligned hours with a one-hour warmup split")
    return tuple(AcquisitionRequest(fixture["fixture_id"], "PIPELINE_VALIDATION_ONLY", kind, *times)
                 for kind in fixture["streams"])


def authorize_fixture(fixture: dict, authority: dict) -> tuple[DatasetPartitionRegistry, tuple[AcquisitionRequest, ...]]:
    """Require explicit central registration, then invoke unchanged guards.

    The optional fixture authorization entry is a requested registration, not
    something this runner writes. Existing PartitionRecord semantics are retained;
    pre-retrieval identity/role questions must be resolved by governance first.
    """
    requests = fixture_requests(fixture)
    entry = authority.get("dataset_registry", {}).get(fixture["fixture_id"])
    if not isinstance(entry, dict):
        raise FixtureAuthorizationBlocked("Bybit pipeline fixture is absent from authoritative dataset_registry")
    permission = entry.get("pipeline_validation_authorization", {})
    if (permission.get("status") != "OWNER_APPROVED" or not permission.get("owner_ruling_ref") or
            permission.get("fixture_contract_sha256") != sha256_json(fixture) or
            permission.get("exposure_classification") != EXPOSURE or
            permission.get("raw_retrieval_authorized") is not True or
            permission.get("strategy_evaluation_authorized") is not False or
            permission.get("research_evidence_admitted") is not False or
            permission.get("unseen_strategy_evidence") is not False):
        raise FixtureAuthorizationBlocked("missing exact owner-approved pipeline-only fixture authorization")
    records = entry.get("partition_records")
    if not isinstance(records, list) or not records:
        raise FixtureAuthorizationBlocked("no authorized existing-format partition records; no role is fabricated")
    try:
        registry = DatasetPartitionRegistry(PartitionRecord.model_validate(r) for r in records)
        for request in requests:
            request.assert_readable(registry)
    except (ValueError, PermissionError) as exc:
        raise FixtureAuthorizationBlocked(f"registered partition is not readable for this fixture: {exc}") from exc
    return registry, requests


def blocked_manifest(fixture: dict, reason: str, *, opt_in: bool) -> dict:
    return {"fixture_id": fixture["fixture_id"], "fixture_contract_sha256": sha256_json(fixture),
            "purpose": fixture["purpose"], "exposure_classification": EXPOSURE,
            "requested_interval": {k: fixture[k] for k in ("start", "evaluation_start", "end", "asof")},
            "status": "BLOCKED_GOVERNANCE", "reason": reason, "network_opt_in": opt_in,
            "http_attempts": 0, "observations_retrieved": False,
            "streams": {kind: {"raw_tree_sha256": None, "dataset_sha256": None,
                "provenance_sha256": None, "cache_replay": "NOT_RUN", "coverage": "NOT_OBSERVED"}
                for kind in fixture["streams"]},
            "research_evidence_admitted": False, "unseen_strategy_evidence": False,
            "crypto_data_adapter_authority": "NONE", "edge_status": "UNVERIFIED",
            "verification_stage": "DATA_ADAPTER_CONNECTIVITY_VALIDATION"}


def run_validation(fixture: dict, authority: dict, cache_root: Path, *, network_opt_in: bool,
                   transport: Callable = public_get, clock: Callable = lambda: datetime.now(UTC),
                   sleep: Callable | None = None) -> dict:
    if not network_opt_in:
        raise FixtureAuthorizationBlocked("public network validation requires explicit opt-in")
    registry, requests = authorize_fixture(fixture, authority)  # before cache or HTTP
    cache = PageCache(cache_root)
    attempts = []

    def counted(url, timeout):
        attempts.append({"url": url, "timeout_seconds": timeout})
        return transport(url, timeout)

    kwargs = {"clock": clock, "timeout": 5, "attempts": 2, "max_delay": 5}
    if sleep is not None:
        kwargs["sleep"] = sleep
    first_client = PublicClient(cache, transport=counted, **kwargs)
    report = blocked_manifest(fixture, "", opt_in=True)
    report.update(status="VALIDATED_NOT_ADMITTED", reason=None,
                  observations_retrieved=True,
                  authority_document_sha256=sha256_json(authority), streams={})
    for request in requests:
        before = len(attempts)
        result = acquire(first_client, request, registry, page_limit=40, max_pages=5)

        def cache_only(url, timeout):
            raise PublicDataError("second run attempted HTTP instead of verified cache replay")

        replay = acquire(PublicClient(cache, transport=cache_only, **kwargs), request, registry,
                         page_limit=40, max_pages=5)
        if (result.dataset_sha256 != replay.dataset_sha256 or
                result.raw_tree_sha256 != replay.raw_tree_sha256 or result.records != replay.records):
            raise PublicDataError("cache replay identity/record mismatch")
        # Read every body through CAS verification, not just the filename.
        raw = [{"body_sha256": receipt["body_sha256"], "raw_object_sha256": receipt["raw_object"]["sha256"],
                "byte_size": len(cache.cas.get_bytes(receipt["body_sha256"])),
                "request": receipt["request"], "retrieved_at": receipt["retrieved_at"]}
               for receipt in result.receipts]
        stream = {"dataset_sha256": result.dataset_sha256, "raw_tree_sha256": result.raw_tree_sha256,
                  "provenance_sha256": result.provenance_sha256, "raw_pages": raw,
                  "rows": len(result.records), "warmup_rows": len(result.warmup_records),
                  "pipeline_period_rows": len(result.evaluated_records),
                  "duplicate_rows": result.duplicate_rows, "coverage": result.coverage,
                  "unclosed_rows": len(result.unclosed_timestamps),
                  "container_schema": "VALIDATED", "timestamp_decimal_row_schema":
                      "VALIDATED" if result.records else "NOT_OBSERVED_EMPTY_STREAM",
                  "http_attempts_first_run": len(attempts) - before,
                  "cache_replay": {"http_attempts": 0, "dataset_identity_stable": True,
                                   "raw_identity_stable": True, "records_equal": True},
                  "derivations": {}, "interchange_manifest": result.manifest.model_dump(mode="json")}
        if request.kind != "funding":
            if result.coverage["status"] != "COMPLETE":
                report["status"] = "INCOMPLETE_VALIDATION"
                stream["derivations"] = {"status": "BLOCKED_SOURCE_GAPS_OR_UNCLOSED_BARS"}
            else:
                for timeframe in ("M5", "H1"):
                    bars, audit = result.derive(timeframe)
                    expected = 24 if timeframe == "M5" else 2
                    if (len(bars) != expected or audit["fully_covered_buckets"] != expected or
                            audit["excluded_edge_buckets"] != 0):
                        raise PublicDataError("partial/edge bucket cannot enter accepted derivation")
                    stream["derivations"][timeframe] = {"rows": len(bars), "audit": audit,
                                                       "dataset_sha256": canonical_dataset_hash(bars),
                                                       "partial_buckets_accepted": 0}
        # Missing funding schedule is a declared limitation, never an 8-hour assumption.
        report["streams"][request.kind] = stream
    report["http_attempts"] = len(attempts)
    report["limitations"] = ["funding coverage lacks a historical schedule authority",
                             "no tick/quote execution parity or historical specification proof",
                             "pipeline observations must never be called unseen strategy evidence"]
    cache.cas.put_text(canonical_json(report))
    return report
