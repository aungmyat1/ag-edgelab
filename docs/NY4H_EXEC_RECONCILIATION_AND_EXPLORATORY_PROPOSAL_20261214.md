# NY4H execution child reconciliation and best-effort run proposal

The owner supplied a transcript of earlier implementation and then directed prioritizing actual backtest results with best-effort evidence. Existing implementation reconciled and registered in the normalized catalog; a concrete exploratory performance proposal is staged. No launch occurred. Performance remains NOT_MEASURED; edge UNVERIFIED.

## Existing artifacts verified

The transcript describes commit `323fca5b66e529c352b40e9866189b55eb06c48a`, already present in this repository. All seven existing build-manifest members matched their SHA-256 and byte size. Preserved log confirms 0 errors, 0 warnings, 2446 ms, X64 Regular; no new compilation was needed.

| Artifact | Exact path | SHA-256 |
|---|---|---|
| NY4H executable source | `D:/edge lab bybit/ag-edgelab/config/research/ny4h_reentry/exec_v100/NY4H_Reentry_Exec_v100.mq5` | `626ef2259665c0cd3a5d8667cbb5880ff118085cf56397face3d7b84e50b59e7` |
| Existing binary | `C:/Users/aungp/AppData/Local/EdgeLab/Backtests/NY4H_exec_v100_build_20261213/NY4H_Reentry_Exec_v100.ex5` | `8b49de27b9e2ab78e82723252f0fc09148a53fd814ccbb169cc638ab69087c5c` |

The embedded failed Create File payload has hash `a363d4607d8c57b17dd76eb93d57652cd21168d439778c0f35b14a95b31d56e6`. It differs from the committed source only in line endings and one wrapped boolean condition; whitespace-stripped content matches. It is preserved separately and is not relabelled as the compiled source. The byte-exact transcript, extracted payload and diff are in `config/research/ny4h_reentry/submissions/20261214_exec_transcript/`.

Transcript claims of a clean worktree and 1601 passing / 23 skipped tests describe the earlier snapshot, not current state. Later SD8EMA/Pivot changes are present and remain preserved. Transcript shell commands, commit bypass flags and co-author metadata were not executed or adopted as new instructions.

The normalized catalog previously lacked `NY4H_REENTRY_EXEC_V1_00`. It now contains that distinct non-promotable candidate with verified source/binary/preset bindings, no invented run/performance row, and an appended intake record. There are 12 strategy versions and still 2 runs. SQLite integrity and foreign keys passed. Exact database/backup paths and hashes: `config/research/ny4h_exec_transcript_reconciliation_20261214.json`.

## Best-effort proposal prepared

Proposal: `NY4H_EXEC_EXP_DEV_20261214_P01`.

- Existing binary, BTCUSD M5 on VTMarkets-Demo research target.
- Already-exposed DEVELOPMENT window `[2026.08.01, 2026.10.01)`.
- Requested real ticks (Model=4), USD 10,000, leverage 1:100; actual native application must be recorded.
- Proposed budget: **1 launch, 0 retries**. Current authorized budget remains **0**.
- Proposed inputs: `InpDryRun=false`, `InpExecAuthorized=true`, unique run ID and audit CSV.
- Existing provisional +7-hour server-minus-NY mapping covers this window. Historical clock evidence remains **not available**, not reconstructed or broker-verified. The October/November +6/+7 segments are assumptions outside this test window.
- Classify every result PRELIMINARY_EXPLORATORY / UNVERIFIED / NON_PROMOTABLE.

Prepared UTF-16LE BOM/CRLF `.set.proposed` and `.ini.proposed` files and exact hashes are in `config/research/ny4h_reentry/exec_v100_exploratory_proposal_20261214/proposal_manifest.json`. They are not deployed or launched. The manifest includes an explicit proposed owner approval block, required captures, current budget, limitations and unchanged boundaries. These settings intentionally differ from the original dry-run draft; original pins remain untouched.

Missing historical clock/cost minutiae and unavailable optional exports need not block this proposed preliminary exploration if the owner approves the stated assumptions. Capture available native trades, net profit, PF, drawdown, native report/deals, audit CSV and logs with hashes. Missing reports, fees, swap, realized R or equity series remain explicitly unavailable/NULL. Do not retry, substitute a different mode/window/symbol through another launch, or manufacture economic fields to fill a database.

The executable child uses fixed SL/TP and counts three **qualified plans**, including a subsequently rejected order request, per NY day. Its logger is not a complete execution/accounting proof. Historical include snapshots are not fully pinned by the old manifest. The separate SIZE_CLAMPED_TO_MAX_LOT event exists only in the performance branch; dry-run clamps lack that event despite broad preregistration wording. These limits are recorded rather than silently changing the frozen binary. Native runtime and cash/deal reconciliation remain unverified.

## Remaining owner decision

The existing owner preregistration explicitly authorizes zero launches and requires a separate reviewer. The priority for results does not supply an exact replacement launch allowance or a repaired-package review disposition. One approval can authorize the frozen proposal's single launch and expressly defer pending independent review for this non-promotable exploration. This does not waive review/clock/economic evidence for edge verification or promotion.

Next concrete task: owner approves the staged proposal's 1-launch/0-retry budget, provisional assumptions and exploratory-only review deferral. Engineering then stages the approved frozen files/dependencies, records allowance consumption immediately before Start, executes exactly once, preserves available outputs and ingests the actual result. No repeated completeness collection is proposed before that exploratory run.

P1490 remains quarantined; P1491 remains rejected for promotion with exhausted exploratory allowance; NY4H v1.02 remains dry-run-only with its original conditional allowance. OOS 2027.01.01–2027.04.01, live/demo orders and promotion remain blocked.

Implementation receipt: STATUS=PASS (reconciliation/catalog/proposal), PENDING (owner launch budget); BASE/PARENT_SHA=323fca5b66e529c352b40e9866189b55eb06c48a; FINAL_SHA=NOT_COMMITTED; TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; TEST_COUNT=0 new code tests (administrative evidence work); TESTS=NOT_RUN; VALIDATION=7 artifact size/hash checks, preserved compile receipt, source diff, SQLite integrity/FK and draft-setting encoding; CHANGED_FILES=transcript/payload/diff snapshots, reconciliation receipt, proposed preset/INI/manifest and this report; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO; NEW_COMPILATIONS=0; TESTER_LAUNCHES=0.
