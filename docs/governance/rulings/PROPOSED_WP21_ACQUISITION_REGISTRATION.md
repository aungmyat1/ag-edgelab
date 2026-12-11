# PROPOSED_WP21_ACQUISITION_REGISTRATION

Status: proposal for PM review; no Owner authorization or technical approval is
recorded. No HTTP is permitted by the supplied proposed catalog.

## Existing patterns inspected

- `scripts/acquire_histdata_fx_multiyear.py`: retrieve actual archive bytes,
  then derive archive/member content hashes and write the retrieval manifest.
- `scripts/build_fx_data_authority.py`: separate producer stages normalize
  pinned raw bytes and write content-addressed datasets and lineage.
- `data/authority/rawobj.py` and `cas.py`: raw content identity and verified
  immutable storage, not permission-to-retrieve identity.
- `data/authority/partition.py`: admitted dataset read boundaries. Its
  `dataset_hash` remains a content-derived dataset identity.
- `verification/provenance.py`: existing content-addressed exposure events and
  irreversible seen-state transitions. No new exposure enum is needed.

## Minimal proposed registration change

Add a separate acquisition registry; do not place a not-yet-retrieved fixture
in `oos_access_log.dataset_registry`. The review-only draft is
`config/governance/acquisition_registry.proposed.json`. No active registry is
created. An eventual active file would be a separately approved
`config/governance/acquisition_registry.json`.

| Identity | Object identified | When available | Must not mean |
|---|---|---|---|
| `acquisition_contract_sha256` | Canonical complete scope: fixture, URL/routes, instrument, timeframe, interval, cutoff, resource bounds, normalization and exposure policy | Before retrieval | Raw or normalized data bytes |
| `implementation_sha256` | Named implementation source-file bundle | Before review | Market data identity |
| `raw_tree_sha256` / body SHA256 | Actual captured response bytes and member tree | After retrieval and CAS verification | Request permission |
| `normalized_dataset_sha256` | Actual stored normalized document, including scope binding and records | After normalization and CAS verification | A placeholder acquisition hash |
| `provenance_sha256` | Actual stored capture provenance | After capture | Permission or research admission |

The pre-retrieval `AcquisitionRegistration` schema forbids `dataset_hash`, raw,
normalized and provenance hashes. Null raw/normalized fields in blocked reports
remain null. The proposed registry has an empty post-capture artifact collection.

Two independent approvals are required:

1. An exact scope grant keyed by `acquisition_contract_sha256`, with an actual
   Owner ruling reference. Draft status is PROPOSED, reference null.
2. A technical path review keyed by the actual implementation bundle hash, with
   its path ID and review reference. Draft status is PROPOSED, reference null.

Changing scope invalidates its grant. Changing implementation bytes invalidates
its review; a new review can be appended under the new code hash without
rewriting the old review or reinterpreting a dataset hash. Append-only revocations
can deny a grant/review without changing its original approval record.

The fixture still has its existing canonical fixture hash. It is nested inside
the complete acquisition contract; those two pre-retrieval hashes identify
different objects. Neither is used as `PartitionRecord.dataset_hash`.

## Concrete code diff

`docs/proposals/wp21_registration_identity.patch` is relative to the accepted
WP2.1 worktree snapshot, not Git HEAD (WP1/WP2 files are still untracked). The
proposal code is already present for deterministic tests; do not apply the patch
again to this same worktree.

- New `acquisition_registration.py`: immutable scope document; separate scope
  and code-review checks; verified post-capture binding; existing exposure ledger.
- `bybit_acquisition.py`: a narrow, explicit `PIPELINE_VALIDATION` request purpose
  with `role=None`; a separate `acquire_pipeline` entry point; reuse of the same
  producer kernel. The existing `acquire` entry point still invokes its original
  partition guard, and refuses pipeline requests. Protected-window overlap is
  denied on the proposed raw-capture path as well.
- Pipeline results cannot create a DEVELOPMENT `DatasetManifest`. They produce
  a post-capture binding only after CAS validates actual normalized/provenance/raw
  objects. Raw request URLs/parameters must match the authorized scope.

The original DEVELOPMENT request defaults, serialized identities, partition
models, guard implementations, role enums, canonical serializers and research
dataset admission rules remain unchanged. Pipeline normalization adds its scope
hash and exposure only to its new, purpose-specific content document.

## Exposure and admission

The pipeline capture has no dataset role. Its existing exposure-ledger state is
born `OBSERVED_VALIDATION`, never UNSEEN. This exposure label describes observed
pipeline data, not a grant to access a VALIDATION/DEV_VALIDATION partition.
The same framework rejects transition back to UNSEEN. Post-capture binding
validation rejects relabeling, removed scope lineage or an OOS role claim.

No production verifier or authority catalog is changed. Future admission and any
derived dataset must carry source scope, content lineage and exposure proofs into
the existing trusted provenance registry. Dropping lineage is not a supported
freshness reset. This proposal does not authorize any research admission or claim
that new untrusted manifests are automatically production verification evidence.

## Activation and migration implications

1. PM reviews this diff, schemas, tests and exact implementation pin.
2. Owner separately authorizes the complete bounded acquisition scope. Do not
   infer this approval from PM acceptance of implementation.
3. Keep this proposed file unchanged as the review artifact. Populate a new
   active acquisition catalog with approved records as append-only additions;
   do not rewrite existing PROPOSED statuses into approvals in authority history.
4. In a reviewed follow-up, migrate the operational WP2.1 runner from its old
   pre-retrieval dataset-registry lookup to the new catalog and guarded capture
   entry point. Load the authoritative protected-window registry and bind all
   returned captures. This operational wiring is not activated by this proposal.
5. Append verified post-capture bindings/exposure proofs after successful capture.
   Register a research dataset only in its separately authorized admission stage.

No existing `dataset_hash` value is migrated, renamed or reinterpreted. Existing
WP2 research callers retain the same signature and behavior; existing pipeline
CLI remains blocked. No fabricated DEVELOPMENT partition, hash substitution,
data download, authority promotion, strategy evaluation or trading occurs here.

Current scope authorization and technical review readiness are reported
separately in `docs/validation/bybit_registration_review.json`; actual
connectivity remains NOT_VALIDATED.

## Review checkpoint evidence

Existing project Python 3.13.17; repository root; process-local
`$env:PYTHONUTF8='1'`:

```powershell
.venv/Scripts/python.exe -X utf8 -m pytest tests/test_acquisition_registration.py tests/test_bybit_validation.py tests/test_bybit_public_data.py -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
.venv/Scripts/python.exe -X utf8 -m pytest -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
```

- Focused: **126 passed, 0 failed, 0 skipped**, exit 0, 54.33 seconds.
- Full: **1734 passed, 0 failed, 23 skipped, 0 warnings**, exit 0,
  372.70 seconds. Total 1757 versus accepted WP2.1 total 1725 (+32 cases).
- Patch application is checked in an isolated temporary copy of the accepted
  worktree. Use per-command `git -c core.autocrlf=false apply` when reproducing
  the byte round-trip outside the repository, so a Windows global CRLF setting
  cannot alter the reviewed source bytes. No Git configuration is changed.
- Only the intended Bybit acquisition file changes among the 25 pre-existing
  worktree files. The other 24 remain byte-identical, including the existing
  blocked manifest with null raw/normalized identities and both blocked CLIs.
- No active acquisition registry, grants, dataset registration, exposure-ledger
  admission or data authority promotion has been written. All captures in the
  new tests are synthetic and temporary. Actual HTTP attempts: **0**.

```text
PROPOSAL_STATUS=READY_FOR_PM_REVIEW
SCOPE_AUTHORIZATION=NOT_AUTHORIZED
IDENTITY_PATH_REVIEW=PENDING
TECHNICAL_READINESS=CONTRACT_TESTED; OPERATIONAL_MIGRATION_NOT_APPLIED
ACTUAL_CONNECTIVITY=NOT_VALIDATED
BRANCH=feat/bybit-public-data
BASE/PARENT_SHA=9affbd9d94d5b0aeb40bcce5b6417acbebb6e63d
FINAL_SHA=9affbd9d94d5b0aeb40bcce5b6417acbebb6e63d
TREE_SHA=ba3b6717be820a0199ce28771837c334bdef147b
WORKTREE_CLEAN=NO
HTTP_ATTEMPTS=0
SEALED_HOLDOUT_ACCESSED=NO
DEV_VALIDATION_ACCESSED=NO
STRATEGY_PERFORMANCE_EVALUATED=NO
EXECUTION_CAPABILITY_ADDED=NO
CRYPTO_DATA_ADAPTER_AUTHORITY=NONE
edge_status=UNVERIFIED
verification_stage=DATA_ADAPTER_CONNECTIVITY_VALIDATION
```

The SHAs describe the committed tree; the proposal remains uncommitted. No
commit, push, merge or real acquisition. Review of this proposal does not itself
constitute an Owner scope ruling or activation of the operational runner.

## Owner answer

`null`
