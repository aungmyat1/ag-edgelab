# EDGE-VERIFY-00 Stage 1 — authority reconciliation proposal

Date: 2026-12-14 (Asia/Rangoon).

Delivery status: COMPLETE_FOR_REVIEW. Authority reconciliation: UNRESOLVED.
edge_status: INSUFFICIENT_EVIDENCE. verification_stage: LOCAL_AUTHORITY_REVIEW.

This stage records the current authority conflict and a concrete resolution
proposal. It does not adopt a new policy or amend an existing authorization.
The owner requested staged implementation and direct GitHub upload for Codex
online review, without a pull request. Review of this branch is not acceptance.

## Verified baseline

- Repository: `D:/edge lab bybit/ag-edgelab`.
- Parent branch: `research/mt5-three-candidate-readiness`.
- Parent commit: `7151d2054962ed7b9b0baae85867c492379bef94`.
- Parent tree: `00487bd0955879d1967d2cf4747a5b8b551bf5b9`.
- Initial staged, unstaged and untracked inventory: empty.
- Origin: `https://github.com/aungmyat1/ag-edgelab`.
- Delivery branch: `governance/edge-verify-00-stage1`.

The accompanying JSON manifest pins the consulted evidence bytes. No terminal,
account, process, permit, chart or current trading state was inspected or changed.

## Conflict requiring explicit disposition

1. `docs/ARCHITECTURE.md`, section 10, prohibits repository components from
   placing or modifying real or demo orders. The project charter separates
   research from downstream execution.
2. `config/governance/ticket_integration_contract.json` states that execution is
   disabled repository-wide and requires a governance mission amending that
   record before future execution authorization.
3. `config/governance/demo_one_shot_chart_owner_authorization_20261214.json`
   records a narrowly bounded owner demo authorization for Pivot Policy A.
4. `config/research/demo_one_shot_20261214/Pivot_A_Demo_OneShot_v100.mq5`
   contains `g_trade.Buy` and `g_trade.Sell` calls. Its activation report records
   historical deployment; that report does not establish its present state.

The later owner authorization is evidence of a specific permission, not proof
that the repository-wide architectural and amendment requirements were reconciled.
AGENTS.md requires stopping and reporting disagreement. No strategy implementation
or canonical authority amendment is included in this stage.

## Proposed disposition for review

Keep EdgeLab research and verification free of operational execution authority.
Treat the existing demo child as a legacy downstream artifact awaiting explicit
owner disposition, without claiming that relabeling removes the conflict.

Before adopting this proposal, the owner must select and record the exact
downstream location, responsible authority, migration scope and handling of
existing deployed artifacts. A subsequent bounded mission should preserve source,
binary and authorization hashes and Git history, then reconcile architecture,
ticket permissions and downstream references together. Do not move files, reset
permits, stop/start terminals or alter permissions as part of this review.

An alternative policy allowing execution components in this repository requires
an explicit owner decision and coordinated canonical amendments. This branch
does not choose that alternative or infer approval from the upload request.

## Reviewer acceptance checklist

- Confirm the four conflict claims against the pinned evidence.
- Confirm no canonical record, strategy source or execution state changed.
- Review the proposed research/downstream boundary and record a disposition.
- Keep historical authorization separate from current operational state.
- Keep S1 identity unresolved: Pivot Policy A and SD8EMA are not substitutes for
  EMA Pullback S1.
- Do not treat the historical November BTCUSD D0 rejection as a locally verified
  current admission verdict.

Independent acceptance and owner disposition are PENDING. No independent Checker
role or PM_GPT authority is assigned by this proposal; historical role names
require current adoption before they become project authority.

## Next stage and restrictions

After authority resolution, complete the local evidence audit: exact S1 identity,
mission/lock inventory, latest BTCUSD use-specific admission, historical cost
evidence, run receipts and independent review records. Pin missing evidence as
unavailable rather than inventing rules or PASS results. Strategy, data and
economic implementation remain blocked on their applicable prerequisites.

No backtest, data admission, optimization, OOS access, holdout access, demo/live
activity or launch budget is authorized by this delivery.

## Implementation receipt

STATUS=COMPLETE_FOR_REVIEW; RECONCILIATION=UNRESOLVED;
BASE/PARENT_SHA=7151d2054962ed7b9b0baae85867c492379bef94;
FINAL_SHA/TREE_SHA=resolve from the uploaded branch tip (not self-pinned);
WORKTREE_CLEAN=verify after commit; TEST_COUNT/TESTS=see validation receipt;
CHANGED_FILES=this proposal, evidence manifest and validation receipt;
SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO.
