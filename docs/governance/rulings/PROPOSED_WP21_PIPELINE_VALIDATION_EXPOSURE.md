# PROPOSED_WP21_PIPELINE_VALIDATION_EXPOSURE

Status: PROPOSED, not an Owner ruling. Written under RULING_R3_03.

## Concrete requested scope

Fixture: `config/validation/bybit_wp21_fixture.json`.

- ID: `BYBIT_PUBLIC_PIPELINE_WP21_20261201_2H`.
- BTCUSDT USDT linear perpetual; public trade candles, mark candles and funding.
- Exact half-open UTC interval: `[2026-12-01T00:00:00Z, 2026-12-01T02:00:00Z)`.
- Pipeline warmup span: first hour. Pipeline comparison span: second hour.
- Closed-observation cutoff: `2026-12-02T00:00:00Z`.
- Exposure: **PIPELINE_VALIDATION_EXPOSED_NOT_UNSEEN**, recorded before requests.
- Purpose: response-schema/decimal/timestamp validation, raw-byte provenance,
  three-page M1 acquisition where coverage permits, offline cache replay and
  complete M1-to-M5/H1 derivation. This is not candidate or strategy evaluation.
- Bounds: 40 rows/page, at most 5 pages/stream, 2 attempts/page, 5-second socket
  timeout, at most 5-second retry delays. At most 30 first-run HTTP attempts;
  second run must perform zero HTTP attempts.
- Funding schedule authority: absent. Coverage must remain NOT_ESTIMABLE;
  do not infer an eight-hour historical schedule from current specifications.
- Raw responses/CAS: explicit external directory outside Git; no raw datasets
  committed. Only the small validation manifest belongs in this workspace.
- No strategy signals, performance, optimization, economic claims or execution.
- No OOS/holdout/DEV_VALIDATION exposure; never call this interval unseen.
- No automatic research admission or crypto adapter authority promotion.

Canonical fixture-object SHA256:
`402219e52b0257a719f536c7b5ff275d3f80623823a136fd80d7fd9639c442b1`.
Any requested-scope modification requires a different reviewed fixture pin.

## Actual conflict / blocked step

`AcquisitionRequest.__post_init__` accepts DEVELOPMENT only. Its
`assert_readable()` requires a real registered DEVELOPMENT partition and denies
protected overlaps before cache or HTTP access. `PartitionRole` has no
PIPELINE_VALIDATION role. The authoritative `config/governance/oos_access_log.json`
contains no crypto pipeline fixture registration.

`data_authority_gap.json` requires declared/registered partitions. CONTRIBUTING
requires consulting the authoritative log and forbids inventing evidence.
Neither PM acceptance of fixture-tested code nor the network opt-in flag supplies
a missing partition record or a ruling about the permitted role mapping.

The existing `PartitionRecord.dataset_hash` also needs an honest pre-retrieval
identity binding: normalized data bytes do not exist yet. This packet does not
fill it with zeros or quietly substitute a request hash for a data hash.

Therefore **actual public-response retrieval through the guarded acquisition
path is skipped**, including the smoke test. No direct HTTP path is used to
evade the same guard. Independent runner, deterministic tests and instructions
are prepared. The original WP2 CLI acquisition block remains intact.

## Options

A. Owner explicitly authorizes and registers this acquisition-validation scope
under an existing permitted role, with the strict pipeline-only/non-unseen
restriction and an explicit, honest pre-retrieval partition-identity convention.
Registration must precede HTTP access. This permits reuse of the existing adapter
without changing its role enums or guards.

B. Prepare a separately reviewed pipeline-validation acquisition-role extension.
This changes a governance contract and is outside WP2.1's no-redesign scope.

C. Defer real retrieval; retain deterministic fixture evidence only.

## Recommendation

A if the Owner can provide the explicit permitted-role and identity ruling;
otherwise C for this checkpoint. Do not infer that DEVELOPMENT may be assigned
merely because it would satisfy a function signature. Do not implement B here.

The prepared runner looks only in the authoritative log's `dataset_registry`
for this exact fixture ID. A prospective entry must provide:

- `pipeline_validation_authorization`: `status=OWNER_APPROVED`, a real
  `owner_ruling_ref`, exact `fixture_contract_sha256`, the exposure label above,
  `raw_retrieval_authorized=true`, and all strategy/admission/unseen flags false;
- `partition_records`: explicitly authorized records in the **existing**
  `PartitionRecord` format. Their role and identity semantics must be resolved
  by that ruling, not fabricated by this runner.

These are requested registration metadata, not an implemented authority grant.
No entry is written by this mission. Registration does not itself qualify the
data source, authorize strategy replay or promote `crypto_data_adapter=NONE`.

## Owner answer

`null`
