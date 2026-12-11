"""Proposed identity path: synthetic grants, synthetic transport, no real HTTP."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from ag_edgelab.data.authority.acquisition_registration import (
    AcquisitionContract, AcquisitionRegistration, PATH_ID, EXPOSURE,
    bind_capture, capture_exposure_ledger, identity_path_sha256, registration_readiness)
from ag_edgelab.data.authority.cas import CasError, CasStore
from ag_edgelab.data.authority.partition import DatasetPartitionRegistry, PartitionRecord
from ag_edgelab.data.authority.sources.bybit_acquisition import acquire, acquire_pipeline
from ag_edgelab.data.authority.sources.bybit_public import PageCache, PublicClient
from ag_edgelab.optimization.contracts import DatasetExposure
from ag_edgelab.verification.provenance import ExposureEvent
from test_bybit_validation import FIXTURE, NOW, SyntheticTransport


def scope():
    return AcquisitionContract.from_fixture(FIXTURE)


def approved(c):
    # Test-only approvals. Never persisted to either actual governance registry.
    return {"acquisitions": {c.sha256: {
        "acquisition_contract_sha256": c.sha256, "identity_path_id": PATH_ID,
        "status": "OWNER_APPROVED", "owner_ruling_ref": "SYNTHETIC_TEST_ONLY",
        "exposure_classification": EXPOSURE}},
        "identity_paths": {identity_path_sha256(): {"identity_path_id": PATH_ID, "status": "REVIEWED_APPROVED",
            "review_ref": "SYNTHETIC_PM_REVIEW_ONLY", "implementation_sha256": identity_path_sha256()}}}


def client(tmp_path):
    transport = SyntheticTransport()
    c = PublicClient(PageCache(tmp_path / "cache"), transport=transport,
                     clock=lambda: NOW, sleep=lambda _: None, timeout=5, attempts=2, max_delay=5)
    return c, transport


def capture(tmp_path):
    contract = scope()
    c, transport = client(tmp_path)
    result, binding = acquire_pipeline(c, contract.requests()[0], contract, approved(contract), DatasetPartitionRegistry())
    return contract, c, result, binding, transport


@pytest.mark.parametrize("field", ["dataset_hash", "raw_tree_sha256", "normalized_dataset_sha256", "provenance_sha256"])
def test_pre_registration_forbids_claiming_data_identity(field):
    with pytest.raises(ValidationError, match="Extra inputs"):
        AcquisitionRegistration(acquisition_contract_sha256=scope().sha256, **{field: scope().sha256})


@pytest.mark.parametrize("missing", ["scope", "owner_ref", "review", "review_pin", "review_ref"])
def test_both_exact_authorities_are_required_before_cache_or_http(tmp_path, missing, monkeypatch):
    contract = scope()
    catalog = approved(contract)
    grant = catalog["acquisitions"][contract.sha256]
    review = catalog["identity_paths"][identity_path_sha256()]
    if missing == "scope": grant["status"] = "PROPOSED"
    if missing == "owner_ref": grant["owner_ruling_ref"] = None
    if missing == "review": review["status"] = "PROPOSED"
    if missing == "review_pin": review["implementation_sha256"] = "0" * 64
    if missing == "review_ref": review["review_ref"] = None
    c, transport = client(tmp_path)
    monkeypatch.setattr(c.cache, "load", lambda *a: pytest.fail("cache accessed before permission"))
    with pytest.raises(PermissionError, match="both exact"):
        acquire_pipeline(c, contract.requests()[0], contract, catalog, DatasetPartitionRegistry())
    assert not transport.calls and not c.cache.root.exists()


@pytest.mark.parametrize("change", ["window", "asof", "purpose_text", "timeout", "page_size", "endpoint"])
def test_scope_mutation_invalidates_existing_authorization(tmp_path, change):
    contract = scope()
    doc = contract.document
    if change == "window":
        for key in ("start", "evaluation_start", "end"):
            doc["fixture"][key] = doc["fixture"][key].replace("12-01", "11-30")
    elif change == "asof": doc["fixture"]["asof"] = "2026-12-03T00:00:00+00:00"
    elif change == "purpose_text": doc["fixture"]["purpose"] += " altered"
    elif change == "timeout": doc["fixture"]["socket_timeout_seconds"] = 6
    elif change == "page_size": doc["fixture"]["page_limit"] = 41
    else: doc["public_base_url"] = "https://other.invalid"
    from ag_edgelab.data.fingerprint import canonical_json
    changed = AcquisitionContract(canonical_json(doc))
    c, transport = client(tmp_path)
    with pytest.raises(PermissionError):
        acquire_pipeline(c, contract.requests()[0], changed, approved(contract), DatasetPartitionRegistry())
    assert not transport.calls and not c.cache.root.exists()


def test_request_or_client_policy_cannot_escape_the_authorized_contract(tmp_path):
    contract = scope()
    c, transport = client(tmp_path)
    req = replace(contract.requests()[0], asof=NOW)
    with pytest.raises(PermissionError, match="request differs"):
        acquire_pipeline(c, req, contract, approved(contract), DatasetPartitionRegistry())
    c.timeout = 10
    with pytest.raises(PermissionError, match="HTTP policy"):
        acquire_pipeline(c, contract.requests()[0], contract, approved(contract), DatasetPartitionRegistry())
    assert not transport.calls


def test_scope_permission_and_identity_readiness_are_reported_separately():
    c = scope()
    catalog = approved(c)
    catalog["identity_paths"][identity_path_sha256()]["status"] = "PROPOSED"
    r = registration_readiness(c, catalog)
    assert r["scope_authorization"] == "AUTHORIZED"
    assert r["identity_path_review"] == "PENDING_OR_STALE_REVIEW"
    assert r["retrieval_enabled"] is False
    assert r["raw_tree_sha256"] is r["normalized_dataset_sha256"] is None


def test_post_capture_uses_actual_cas_identities_and_exact_contract(tmp_path):
    contract, c, result, binding, transport = capture(tmp_path)
    assert len(transport.calls) == 3
    assert result.request.role is None
    assert binding["acquisition_contract_sha256"] == contract.sha256
    assert binding["normalized_dataset_sha256"] == result.dataset_sha256 != contract.sha256
    assert binding["raw_tree_sha256"] == result.raw_tree_sha256
    payload = json.loads(c.cache.cas.get_text(result.dataset_sha256))
    assert len(payload["records"]) == 120 and payload["acquisition_contract_sha256"] == contract.sha256
    assert binding["dataset_role"] is None and binding["research_evidence_admitted"] is False
    with pytest.raises(PermissionError, match="manufacture"):
        _ = result.manifest


def test_no_content_claim_when_referenced_data_has_not_been_retrieved(tmp_path):
    contract, _, result, _, _ = capture(tmp_path / "producer")
    with pytest.raises(CasError):
        bind_capture(contract, result, CasStore(tmp_path / "empty-store"))
    with pytest.raises(CasError):
        bind_capture(contract, replace(result, dataset_sha256=contract.sha256), CasStore(tmp_path / "empty-store"))


def test_captured_artifact_cannot_be_attached_to_different_authorized_scope(tmp_path):
    contract, c, result, binding, _ = capture(tmp_path)
    altered = deepcopy(FIXTURE)
    altered["asof"] = "2026-12-03T00:00:00+00:00"
    other = AcquisitionContract.from_fixture(altered)
    with pytest.raises(ValueError, match="request differs"):
        bind_capture(other, result, c.cache.cas)
    with pytest.raises(ValueError):
        capture_exposure_ledger(binding, other, c.cache.cas)


@pytest.mark.parametrize("tamper", ["unseen", "exposure", "role", "admission"])
def test_pipeline_capture_cannot_be_relabelled_unseen(tmp_path, tamper):
    contract, c, result, binding, _ = capture(tmp_path)
    ledger = capture_exposure_ledger(binding, contract, c.cache.cas)
    assert ledger.state(result.dataset_sha256) == DatasetExposure.OBSERVED_VALIDATION
    assert not ledger.was_unseen_when_opened(result.dataset_sha256)
    with pytest.raises(ValueError, match="invalid exposure"):
        ExposureEvent(dataset_sha256=result.dataset_sha256, previous=DatasetExposure.OBSERVED_VALIDATION,
                      current=DatasetExposure.UNSEEN, observed_at=NOW)
    if tamper == "unseen": binding["unseen_strategy_evidence"] = True
    if tamper == "exposure": binding["exposure_classification"] = "UNSEEN"
    if tamper == "role": binding["dataset_role"] = "OOS"
    if tamper == "admission": binding["research_evidence_admitted"] = True
    with pytest.raises(ValueError, match="cannot be relabelled"):
        capture_exposure_ledger(binding, contract, c.cache.cas)


@pytest.mark.parametrize("role", ["SEALED_HOLDOUT", "OOS", "WALK_FORWARD"])
def test_pipeline_scope_does_not_override_protected_partitions(tmp_path, role):
    contract = scope()
    f = FIXTURE
    record = PartitionRecord(dataset_id="OTHER_PROTECTED", dataset_hash="a" * 64,
        candidate_family="OTHER", role=role, start=f["start"], end=f["end"],
        access_status="SEALED" if role == "SEALED_HOLDOUT" else "AVAILABLE", sealed=role == "SEALED_HOLDOUT")
    c, transport = client(tmp_path)
    with pytest.raises(PermissionError, match="protected partition"):
        acquire_pipeline(c, contract.requests()[0], contract, approved(contract), DatasetPartitionRegistry([record]))
    assert not transport.calls and not c.cache.root.exists()


def test_pipeline_request_cannot_use_the_existing_dataset_read_entry_point(tmp_path):
    contract = scope()
    c, transport = client(tmp_path)
    with pytest.raises(PermissionError, match="no admitted partition"):
        acquire(c, contract.requests()[0], DatasetPartitionRegistry())
    assert not transport.calls


@pytest.mark.parametrize("kind", ["acquisitions", "identity_paths"])
def test_append_only_revocation_does_not_require_rewriting_a_grant(tmp_path, kind):
    contract = scope()
    catalog = approved(contract)
    original = deepcopy(catalog)
    catalog["revocations"] = {kind: [contract.sha256 if kind == "acquisitions" else identity_path_sha256()]}
    assert catalog["acquisitions"] == original["acquisitions"]
    assert catalog["identity_paths"] == original["identity_paths"]
    c, transport = client(tmp_path)
    with pytest.raises(PermissionError):
        acquire_pipeline(c, contract.requests()[0], contract, catalog, DatasetPartitionRegistry())
    assert not transport.calls


@pytest.mark.parametrize("tamper", ["url", "limit"])
def test_raw_request_binding_cannot_be_forged_by_rehashing_provenance(tmp_path, tamper):
    contract, c, result, _, _ = capture(tmp_path)
    receipts = deepcopy(result.receipts)
    if tamper == "url": receipts[0]["request"]["url"] = "https://other.invalid/"
    else: receipts[0]["request"]["parameters"]["limit"] = 1000
    provenance = json.loads(c.cache.cas.get_text(result.provenance_sha256))
    provenance["receipts"] = receipts
    from ag_edgelab.data.fingerprint import canonical_json
    digest = c.cache.cas.put_text(canonical_json(provenance))
    forged = replace(result, receipts=receipts, provenance_sha256=digest)
    with pytest.raises(ValueError, match="raw request differs"):
        bind_capture(contract, forged, c.cache.cas)
