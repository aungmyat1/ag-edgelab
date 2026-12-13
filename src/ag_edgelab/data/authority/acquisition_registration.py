"""PROPOSED scope registration and post-capture binding. Not an authority grant.

Pre-retrieval contract hashes describe permission, not data. Content identities
are emitted only after existing CAS objects and their provenance are verified.
Existing partition models/enums and exposure transition rules are unchanged.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Literal
from urllib.parse import urlencode

from pydantic import BaseModel, ConfigDict, Field

from ag_edgelab.data.authority.cas import CasStore
from ag_edgelab.data.authority.partition import AccessStatus, DatasetPartitionRegistry, PartitionRole
from ag_edgelab.data.authority.rawobj import RawMember, merkle_root
from ag_edgelab.data.fingerprint import canonical_json, sha256_file, sha256_json
from ag_edgelab.optimization.contracts import DatasetExposure
from ag_edgelab.verification.provenance import ExposureEvent, ExposureLedger

EXPOSURE = "PIPELINE_VALIDATION_EXPOSED_NOT_UNSEEN"
PATH_ID = "BYBIT_PIPELINE_CAPTURE_IDENTITY_V1"
ROOT = Path(__file__).resolve().parents[4]
PATH_FILES = ("src/ag_edgelab/data/authority/acquisition_registration.py",
              "src/ag_edgelab/data/authority/sources/bybit_acquisition.py",
              "src/ag_edgelab/data/authority/sources/bybit_public.py",
              "src/ag_edgelab/data/authority/sources/bybit_validation.py",
              "src/ag_edgelab/data/authority/cas.py", "src/ag_edgelab/data/authority/schema.py",
              "src/ag_edgelab/data/authority/rawobj.py", "src/ag_edgelab/verification/provenance.py",
              "src/ag_edgelab/data/fingerprint.py", "src/ag_edgelab/data/authority/partition.py",
              "src/ag_edgelab/data/authority/resample.py", "src/ag_edgelab/data/authority/session.py",
              "src/ag_edgelab/data/authority/quality.py", "src/ag_edgelab/contracts/dataset.py",
              "src/ag_edgelab/verification/time.py")


class AcquisitionRegistration(BaseModel):
    """Permission identity only. Dataset/raw/normalized hashes are forbidden."""
    model_config = ConfigDict(frozen=True, extra="forbid")
    acquisition_contract_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    identity_path_id: Literal["BYBIT_PIPELINE_CAPTURE_IDENTITY_V1"] = PATH_ID
    status: Literal["PROPOSED", "OWNER_APPROVED"] = "PROPOSED"
    owner_ruling_ref: str | None = None
    exposure_classification: Literal["PIPELINE_VALIDATION_EXPOSED_NOT_UNSEEN"] = EXPOSURE


@dataclass(frozen=True)
class AcquisitionContract:
    canonical_document: str

    def __post_init__(self):
        if canonical_json(json.loads(self.canonical_document)) != self.canonical_document:
            raise ValueError("acquisition contract must be canonical JSON")

    @property
    def document(self) -> dict:
        return json.loads(self.canonical_document)  # fresh copy; immutable stored identity

    @property
    def sha256(self) -> str:
        return sha256_json(self.document)

    @classmethod
    def from_fixture(cls, fixture: dict):
        from .sources.bybit_validation import fixture_requests
        from .sources.bybit_public import BASE_URL, ENDPOINTS
        fixture_requests(fixture)  # reuse existing exact bounded-scope validation
        return cls(canonical_json({"schema": "ACQUISITION_CONTRACT_V1", "fixture": fixture,
                 "public_base_url": BASE_URL, "endpoints": ENDPOINTS, "method": "GET",
                 "pacing_seconds": 0.25, "timestamp_unit": "milliseconds",
                 "normalization": "EXISTING_CANONICAL_BAR_V1_BTC8_AND_FUNDING18",
                 "purpose": "PIPELINE_VALIDATION", "dataset_role": None,
                 "exposure_classification": EXPOSURE}))

    def requests(self):
        from .sources.bybit_validation import fixture_requests
        return tuple(replace(r, role=None, exposure=EXPOSURE, purpose="PIPELINE_VALIDATION",
                             acquisition_contract_sha256=self.sha256)
                     for r in fixture_requests(self.document["fixture"]))


def identity_path_sha256() -> str:
    """Review identity of actual implementation bytes, never a dataset hash."""
    return sha256_json({p: sha256_file(ROOT / p) for p in PATH_FILES})


def registration_readiness(contract: AcquisitionContract, catalog: dict) -> dict:
    grant = catalog.get("acquisitions", {}).get(contract.sha256)
    implementation = identity_path_sha256()
    review = catalog.get("identity_paths", {}).get(implementation, {})
    scope_ready = False
    try:
        parsed = AcquisitionRegistration.model_validate(grant)
        scope_ready = (parsed.acquisition_contract_sha256 == contract.sha256 and
                       parsed.status == "OWNER_APPROVED" and bool(parsed.owner_ruling_ref))
    except ValueError:
        pass
    revoked = catalog.get("revocations", {})
    scope_ready = scope_ready and contract.sha256 not in revoked.get("acquisitions", [])
    path_ready = (review.get("identity_path_id") == PATH_ID and
                  review.get("status") == "REVIEWED_APPROVED" and bool(review.get("review_ref")) and
                  review.get("implementation_sha256") == implementation and
                  implementation not in revoked.get("identity_paths", []))
    return {"scope_authorization": "AUTHORIZED" if scope_ready else "NOT_AUTHORIZED",
            "identity_path_review": "REVIEWED" if path_ready else "PENDING_OR_STALE_REVIEW",
            "technical_readiness": "CONTRACT_IMPLEMENTED_CONNECTIVITY_NOT_VALIDATED",
            "retrieval_enabled": scope_ready and path_ready,
            "raw_tree_sha256": None, "normalized_dataset_sha256": None,
            "research_evidence_admitted": False}


def authorize_capture(contract: AcquisitionContract, catalog: dict, request, client,
                      protected_registry: DatasetPartitionRegistry) -> None:
    if not registration_readiness(contract, catalog)["retrieval_enabled"]:
        raise PermissionError("both exact owner scope authorization and reviewed identity path are required")
    # Regenerate the approved complete contract: changing any protocol detail is
    # not allowed merely because a caller rehashes its own object.
    expected = AcquisitionContract.from_fixture(contract.document["fixture"])
    if expected != contract or request not in contract.requests():
        raise PermissionError("request differs from authorized acquisition contract")
    f = contract.document["fixture"]
    if (client.timeout != f["socket_timeout_seconds"] or client.attempts != f["attempts_per_page"] or
            client.max_delay != f["max_retry_delay_seconds"] or client.pacing != 0.25):
        raise PermissionError("HTTP policy differs from authorized acquisition scope")
    # This path creates new, unadmitted raw captures; it never reads a partition.
    # Conservatively reject overlap with any supplied protected/non-readable
    # partition, including a differently named dataset/family.
    for p in protected_registry.records:
        if (p.start < request.end and request.start < p.end and
                (p.role != PartitionRole.DEVELOPMENT or p.sealed or p.access_status != AccessStatus.AVAILABLE)):
            raise PermissionError("acquisition scope overlaps a protected partition")


def bind_capture(contract: AcquisitionContract, result, cas: CasStore) -> dict:
    """Verify post-retrieval identities against stored producer bytes."""
    if result.request not in contract.requests():
        raise ValueError("retrieved request differs from acquisition contract")
    payload = json.loads(cas.get_text(result.dataset_sha256))
    provenance = json.loads(cas.get_text(result.provenance_sha256))
    identity = result.request.identity_contract()
    if payload != json.loads(canonical_json({**identity, "records": result.records})):
        raise ValueError("normalized content not bound to authorized request/records")
    if (payload.get("acquisition_contract_sha256") != contract.sha256 or
            provenance.get("acquisition_contract_sha256") != contract.sha256 or
            provenance.get("dataset_sha256") != result.dataset_sha256 or
            provenance.get("exposure") != EXPOSURE or provenance.get("research_admitted") is not False or
            provenance.get("receipts") != list(result.receipts)):
        raise ValueError("capture provenance/contract binding mismatch")
    members = []
    from .sources.bybit_acquisition import INTERVALS, milliseconds
    for receipt in result.receipts:
        request = receipt["request"]
        params = request["parameters"]
        lower, upper = request["start_ms"], request["end_ms"]
        expected_params = {"symbol": "BTCUSDT", "category": "linear", "limit": contract.document["fixture"]["page_limit"]}
        if result.request.kind == "funding":
            expected_params.update(startTime=lower, endTime=upper)
        else:
            expected_params.update(start=lower, end=upper, interval=INTERVALS[result.request.timeframe])
        expected_url = (contract.document["public_base_url"] + contract.document["endpoints"][result.request.kind]
                        + "?" + urlencode(sorted(expected_params.items())))
        if (lower != milliseconds(result.request.start) or not lower <= upper < milliseconds(result.request.end) or
                params != expected_params or request["url"] != expected_url or receipt["http_status"] != 200):
            raise ValueError("raw request differs from authorized acquisition scope")
        raw = cas.get_bytes(receipt["body_sha256"])
        members.append(RawMember(sha256_json(request) + ".json", receipt["body_sha256"], len(raw)))
    if not members or merkle_root(tuple(members)) != result.raw_tree_sha256 or provenance.get("raw_tree_sha256") != result.raw_tree_sha256:
        raise ValueError("raw identities absent or inconsistent")
    # Born exposed: no initial UNSEEN state or authority to open OOS is asserted.
    observed = datetime.fromisoformat(result.receipts[0]["retrieved_at"]).astimezone(timezone.utc)
    event = ExposureEvent(dataset_sha256=result.dataset_sha256,
                          previous=DatasetExposure.OBSERVED_VALIDATION,
                          current=DatasetExposure.OBSERVED_VALIDATION, observed_at=observed)
    cas.put_text(canonical_json(event.model_dump(mode="python")))
    return {"schema": "PIPELINE_CAPTURE_BINDING_V1", "acquisition_contract_sha256": contract.sha256,
            "stream": result.request.kind, "raw_tree_sha256": result.raw_tree_sha256,
            "normalized_dataset_sha256": result.dataset_sha256, "provenance_sha256": result.provenance_sha256,
            "exposure_classification": EXPOSURE, "exposure_event": event.model_dump(mode="json"),
            "exposure_event_sha256": event.sha256, "dataset_role": None,
            "research_evidence_admitted": False, "unseen_strategy_evidence": False}


def capture_exposure_ledger(binding: dict, contract: AcquisitionContract, cas: CasStore) -> ExposureLedger:
    """Revalidate stored lineage; caller cannot relabel a capture as unseen."""
    payload = json.loads(cas.get_text(binding["normalized_dataset_sha256"]))
    event = ExposureEvent.model_validate(binding["exposure_event"])
    stored_event = json.loads(cas.get_text(binding["exposure_event_sha256"]))
    if (binding.get("acquisition_contract_sha256") != contract.sha256 or
            payload.get("acquisition_contract_sha256") != contract.sha256 or
            payload.get("exposure") != EXPOSURE or binding.get("exposure_classification") != EXPOSURE or
            binding.get("unseen_strategy_evidence") is not False or
            binding.get("research_evidence_admitted") is not False or binding.get("dataset_role") is not None or
            event.dataset_sha256 != binding["normalized_dataset_sha256"] or
            event.current != DatasetExposure.OBSERVED_VALIDATION or event.sha256 != binding["exposure_event_sha256"] or
            ExposureEvent.model_validate(stored_event) != event):
        raise ValueError("pipeline exposure/lineage cannot be relabelled or detached")
    return ExposureLedger((event,))
