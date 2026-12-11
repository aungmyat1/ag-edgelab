# Crypto backtesting project status

Checkpoint: 2026-12-09 (Asia/Rangoon).

- Project: IN_PROGRESS; P0 inventory executed, later integrations pending.
- edge_status: UNVERIFIED.
- verification_stage: IMPLEMENTATION_PLANNING_AND_OFFLINE_BASELINE.
- Baseline branch: feat/bybit-public-data.
- BASE/PARENT_SHA: 5cb89dd773d8a6b0994c4c0d52b70d69f21df219.
- Initial worktree: clean. Changes in this mission are uncommitted.
- Crypto data adapter authority: NONE, per canonical_subsystems.json.
- Actual connectivity: NOT_VALIDATED, per existing registration review checkpoint.
- Retrieval: BLOCKED; no active acquisition_registry.json at inventory time.
- Scope authorization: NOT_AUTHORIZED in existing proposal.
- Technical path review: PENDING_OR_STALE_REVIEW in existing checkpoint.
- Operational pipeline CLI migration: not applied.
- Full regression baseline: PASS, 1785 passed, 23 skipped, exit 0, 258.18 seconds;
  1808 collected, no tests removed. Process-local PYTHONUTF8=1 was required.
- Initial attempt: 1784 passed, 23 skipped, 1 child-process encoding failure
  without inherited PYTHONUTF8; resolved by the documented environment setting,
  without modifying source, tests or suppressing warnings.
- Focused encoding verification: 71 data-authority tests passed with thread warnings
  treated as errors after setting process-local PYTHONUTF8=1.
- This mission: no market HTTP, candidate evaluation, OOS/holdout access or execution.

Roadmap: [implementation checklist](CRYPTO_BACKTEST_IMPLEMENTATION_ROADMAP.md).
Refresh local observations with `scripts/crypto_backtest_status.py`; this document
is a dated checkpoint, not proof that a later worktree retains the same readiness.

## Optional external connection update — 2026-12-09

[BacktestLoop](BACKTESTLOOP_INTEGRATION.md) was configured in the personal Codex
config with 16 read-only tools. MCP discovery and an authenticated crypto fee-model
read succeeded; installed CLI config validation passed. Native tools need a client
reload/restart. No job, upload, strategy evaluation or market-data retrieval occurred.
Returned crypto presets are spot models, not a Bybit perpetual cost authority.
The regression baseline below describes the earlier unchanged core implementation;
this connection/configuration checkpoint did not rerun the full repository suite.

## Completed baseline inventory

| Area | Existing implementation | Next action |
| --- | --- | --- |
| Acquisition identity | data/authority/acquisition_registration.py separates scope permission and content identity, checks implementation pins and revocations | Reuse; obtain exact approvals before operational activation |
| Pipeline runner | scripts/validate_bybit_public.py still loads oos_access_log.json for the old fixture authorization path | Reviewed migration after registration requirements are resolved |
| Raw evidence | CAS, raw members, provenance bindings, quality and resampling primitives exist | Reuse; validate real capture only under authorized scope |
| Replay | engines/reference/replay.py supports market/limit/stop, expiry, partial targets, conservative stop-first collision and delayed break-even | Use as fixture oracle for its documented subset; assess external engine semantics |
| Result accounting | contracts/trade.py ExecutionResult has aggregate gross_r and remaining allocation, not a per-fill fee/funding ledger | Design linked fill/cost evidence before net-economic adapter claims |
| End-of-data | Reference OPEN_AT_END retains remaining allocation; gross_r covers realized exits | Preserve distinction; do not treat as forced liquidation without a versioned policy |
| Bar availability | EvaluationContext rejects future timestamps; reference replay admits bars timestamped >= intent.created_at | Specify bar-open/close availability at adapter boundary; timestamp comparison alone cannot prove completed-bar causality |
| Portfolio behavior | Reference executes each intent independently | Explicitly define sizing, overlap, margin and liquidation support before portfolio claims |
| Funnel and optimization | Existing runner/graph, analytics, immutable variants, optimizer and freeze infrastructure | Map and reuse; generic presence does not prove complete real-strategy event accounting |
| Engine dependencies | Backtesting.py, vectorbt, Freqtrade and LEAN absent from core dependencies | Isolate and pin optional environments after capability review |

## Decisions and blockers

1. Existing registration proposal, not this checklist, defines exact acquisition
   scope and independent technical approval requirements. Proposed records are
   not active grants. Preserve existing proposal/checkpoint bytes.
2. Pipeline capture is exposed validation data. Research admission is a later,
   separately authorized stage; no automatic conversion to unseen evidence.
3. No strategy has been selected by this mission. A complete explicit strategy
   contract is required before simulation implementation or candidate work.
4. Keep Backtesting.py first, then vectorbt, Freqtrade and LEAN under the documented
   sequence. No new authority, thresholds or trading semantics are introduced here.

## Next execution slice

Completed independent offline deliverable:
[adapter capability and accounting review](CRYPTO_SIMULATION_ADAPTER_REVIEW.md),
including proposed linked fill/cost evidence and hand-calculated fixture arithmetic.

Baseline validation is complete. Next review the offline simulation capability contract
against one explicit versioned strategy. P1 real retrieval remains blocked by the
existing [registration proposal](governance/rulings/PROPOSED_WP21_ACQUISITION_REGISTRATION.md).
Independent offline design continues without inventing the missing scope ruling.

## Validation commands

Use process-local UTF-8 for Python subprocesses on Windows, matching the existing
registration review instructions. The interpreter's -X utf8 flag alone is not
inherited by child Python processes.

```powershell
$env:PYTHONUTF8='1'
.venv/Scripts/python.exe -X utf8 -m pytest -o addopts= -q -W error::pytest.PytestUnhandledThreadExceptionWarning
.venv/Scripts/python.exe -X utf8 scripts/crypto_backtest_status.py --json
git diff --check
```

Status command human/JSON/help modes executed successfully. The observed scope
and implementation hashes match the existing registration checkpoint; no pinned
implementation file or governance record was modified by this mission.

## Mission return

```text
STATUS=PASS (planning, status tooling, baseline and offline capability review only)
BASE/PARENT_SHA=5cb89dd773d8a6b0994c4c0d52b70d69f21df219
FINAL_SHA=5cb89dd773d8a6b0994c4c0d52b70d69f21df219 (no commit created)
TREE_SHA=103b10d224d3fc625b6502a532ece2c3d0f14ced (committed tree, excludes worktree edits)
WORKTREE_CLEAN=NO
TEST_COUNT=1808 collected; 1785 passed; 23 skipped
TESTS=PASS
CHANGED_FILES=README.md; docs/CRYPTO_BACKTEST_IMPLEMENTATION_ROADMAP.md;
 docs/CRYPTO_BACKTEST_PROJECT_STATUS.md; docs/CRYPTO_SIMULATION_ADAPTER_REVIEW.md;
 scripts/crypto_backtest_status.py
SEALED_HOLDOUT_ACCESSED=NO
EXECUTION_CAPABILITY_ADDED=NO
MARKET_HTTP_ATTEMPTS=0
edge_status=UNVERIFIED
verification_stage=IMPLEMENTATION_PLANNING_AND_OFFLINE_BASELINE
```

Accepted: checklists, dependencies, acceptance criteria, current blockers, dynamic
local status, reference capability gaps and regression baseline. Pending: real
acquisition authorization, strategy selection, dataset admission and all external
engine integrations. The full crypto backtesting project is not complete.
