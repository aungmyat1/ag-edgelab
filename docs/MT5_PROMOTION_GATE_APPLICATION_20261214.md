# MT5 candidate promotion gate — 2026-12-14

The owner-supplied audit summary and sequential promotion-gate checklist have been applied as a research gate. Gate definition: [mt5_candidate_promotion_gate_v1.json](../config/governance/mt5_candidate_promotion_gate_v1.json). Per-candidate application: [promotion_gate_application_20261214.json](../config/research/mt5_three_candidate_batch_20261214/promotion_gate_application_20261214.json).

This record grants **no launch allowance, no OOS access and no execution authority**, and issues **no edge verdict**. Every candidate remains UNVERIFIED. Passing the gate is a precondition for requesting budget, not a substitute for candidate-specific preregistration or independent verification.

## Gate stages

| Stage | Items | Purpose |
|---|---|---|
| 1 — build and initialization | #1 clean compilation, #2 clean initialization | Artifact exists, is reproducible, initializes in the target tester context |
| 2 — risk-guard integrity | #3 equity risk sizing, #4 occupancy guard, #5 stop/target geometry, #6 margin check, #7 spread gate preserved | Candidate cannot take uncontrolled or mis-sized risk |
| 3 — statistical and economic validation | #8 sample sufficiency, #9 net expectancy under friction, #10 OOS and stability, #11 friction/data authority, #12 independent verification | Result is large enough, net of friction, and out-of-sample |

The supplied numbered checklist was not reproduced verbatim in the owner message; item numbering is reconstructed from the owner's stage references (Stage 1 #1–#2, Stage 2 #4 and #6, Stage 3 #8–#9). The illustrative thresholds (100 in-sample trades, 40 OOS trades, PF ≥ 1.20, 60% retention) are recorded as **proposals only** and are not acceptance policy. They do not retroactively reject the 92-trade OR4H baseline.

## Queue application

| Candidate | Stage 1 | Stage 2 | Stage 3 | Verdict |
|---|---|---|---|---|
| OR4H v1.00 | UNVERIFIED | PASS (item 4 N/A by design) | **FAIL #8, #9, #11** | STAGE_3_FAILED — hold in research |
| P1491 v1.491-r2 | init PASS, build UNVERIFIED | UNVERIFIED | **FAIL #8, #9, #11** | STAGE_3_FAILED — archive or re-scope |
| NY4H Exec v1.00 | **FAIL #2** | PASS | NOT_REACHED | STAGE_1_FAILED — budget exhausted 1/1 |
| NY4H Exec v1.01 tester_file fix | **FAIL #1** (NOT_BUILT) | PASS (bodies unchanged) | NOT_REACHED | STAGE_1_BLOCKED |
| NY4H v1.02 | init UNVERIFIED | PASS | NOT_REACHED | STAGE_1_INCOMPLETE — dry-run only |
| Pivot Child A v1.01 | init UNVERIFIED | PASS | NOT_REACHED | STAGE_1_INCOMPLETE — allowance 0 |
| SD8EMA v1.01 | init UNVERIFIED | **FAIL #4** (zone reuse) | NOT_REACHED | STAGE_2_INCOMPLETE |
| Pivot supplied baseline | **FAIL #1** | **FAIL #3, #4, #6** | NOT_REACHED | Superseded by Child A |
| P1490 | NOT_REACHED | NOT_REACHED | NOT_REACHED | Quarantined, source missing |
| Pivot demo one-shot | PASS | PASS | NOT_REACHED | Separately governed pilot, not a promotion path |

Ready for promotion: **none**. Ready for demo/live execution: **none**.

## Corrections to the supplied audit

| Supplied claim | Correction | Evidence |
|---|---|---|
| Pivot Child A v1.01 uncompiled | **Compiled** 0 errors / 0 warnings; binary `88297ff1…`; no tester run, allowance 0 | `policy_a_v101/build_manifest.json` |
| SD8EMA v1.01 uncompiled | **Compiled** 0 errors / 0 warnings; binary `6022fffc…`; no tester run, allowance 0 | `diagnostic_v101/build_manifest.json` |
| Pivot Child A missing H1 filter | True as a rule fact, **not a defect** — owner explicitly selected Policy A, which excludes the H1 route | [PIVOT_CHILD_A_V101_20261214.md](PIVOT_CHILD_A_V101_20261214.md) |
| Pivot parent lacks occupancy/margin guards | True for the parent; the **child adds both** (`InpSinglePosGuard=true`, separate `OrderCalcMargin`) | same |
| NY4H OnInit failure is an unresolved bug | **Root cause identified**: pre-seeded clock cleared from the agent sandbox, no `tester_file` directive; source-only repair exists but is NOT_BUILT | [NY4H_DIAG_RESULT_AND_CLOCK_TRANSPORT_FIX_20261214.md](NY4H_DIAG_RESULT_AND_CLOCK_TRANSPORT_FIX_20261214.md) |
| OR4H PF 1.11 is merely a thin sample | Deeper blocker is **evidence authority**: `historical_economic_authority_complete=false`, `margin_consistency=INCONCLUSIVE_51_ZERO_LOAD_OVERLAP_ROWS`, sampled-margin capture limitations | `or4h_sprint2_run_result_20261213.json` |
| P1491 is actively losing | Directionally supported but **preliminary**: `NATIVE_LOG_UI_PRELIMINARY`, trades NULL, clock/cost/margin authority UNVERIFIED_ASSUMPTION | catalog `runs`/`performance` |

## Evidence provenance finding

The OR4H baseline evidence file is **absent from the mainline tree**. `config/governance/or4h_sprint2_run_result_20261213.json` and `docs/OR4H_SPRINT2_BASELINE_RESULT_20261213.md` exist only on branch `feat/or4h-validation-contract` at commit `f298560`, which is **not an ancestor** of the current branch tip. The catalog's `evidence_sha256` `e0100550…` matches that branch blob byte-for-byte, so the pointer is coherent but not resolvable from mainline. Stage 3 item #11 cannot be satisfied for OR4H from this branch. Resolving it requires an owner decision; this record does not move or copy those files.

The OR4H source itself lives outside the repository under the MT5 Common Files tree; its hash `c5cf9f54…` matches the governance record's `source_sha256`.

## Owner actions requested

1. Confirm or amend this gate record before relying on it as acceptance policy.
2. Decide whether the OR4H evidence lineage should be brought onto the mainline.
3. Select at most one candidate for a diagnostic-only launch allowance, with broker/symbol, exposed DEVELOPMENT dates, modeling mode, deposit, leverage and retry budget.
4. Confirm the NY4H Exec v1.00 allowance stays exhausted with no retry authorized.
5. Confirm the demo one-shot pilot remains under its existing one-request permit and is not a promotion path.

## Unchanged

All launch allowances and consumption records; all frozen source/binary/preset/manifest hashes; [mt5_three_candidate_review_scope_20261214.json](../config/governance/mt5_three_candidate_review_scope_20261214.json); [ticket_integration_contract.json](../config/governance/ticket_integration_contract.json); [candidate_ledger.json](../config/governance/candidate_ledger.json); the running demo one-shot permit and heartbeat.

Implementation receipt: STATUS=PASS (gate recorded and applied); BASE/PARENT_SHA=1542e69; FINAL_SHA=NOT_COMMITTED; TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; TEST_COUNT=0 new tests (documentation/governance records only); TESTS=NOT_RUN; CHANGED_FILES=gate record, application record, this report; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO; LAUNCH_ALLOWANCE_CHANGED=NO.
