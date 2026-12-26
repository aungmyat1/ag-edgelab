-- demote_to_quarantine.sql — Atomic human-gated demotion transaction.
-- Mirrors promote_demo_approved.sql and keeps v_eligible_for_demo fail-closed:
--   - BEGIN IMMEDIATE (atomic)
--   - verifies target version exists
--   - clears edge_verified = 0 on both backtest_runs and edge_verdicts
--   - resets fail_closed_passed = 0
--   - records demotion reason/reviewer + prior evidence in evidence_run_ids_json
--   - aborts if the version still appears in v_eligible_for_demo
-- Replace :version_id, :reviewer, :reason before executing.
--
-- NOTE (SQLite): `RAISE(ABORT ...)` is only valid inside trigger programs.
-- execute_txn.py re-implements the pre/post-flight assertions in Python and
-- ROLLBACKs on failure, so the transaction below is the canonical SQL and the
-- runner enforces fail-closed semantics.

PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;

-- 1. Pre-flight check: confirm the target version exists in strategy_versions.
SELECT
    CASE
        WHEN EXISTS (SELECT 1 FROM strategy_versions WHERE version_id = :version_id)
        THEN 'OK'
        ELSE RAISE(ABORT, 'Demotion aborted: version_id not found in strategy_versions')
    END;

-- 2. Clear edge_verified flags on all backtest evidence runs for this version.
UPDATE backtest_runs
SET edge_verified = 0
WHERE version_id = :version_id
  AND edge_verified <> 0;

-- 3. Demote or insert a QUARANTINE verdict in the human-gated ledger.
INSERT INTO edge_verdicts (
    version_id,
    edge_verified,
    verdict,
    fail_closed_passed,
    reviewed_by,
    evidence_run_ids_json,
    updated_at_mmt
)
SELECT
    :version_id,
    0,
    'QUARANTINE',
    0,
    :reviewer,
    json_object(
        'demoted_from', COALESCE((SELECT verdict FROM edge_verdicts WHERE version_id = :version_id), 'UNKNOWN'),
        'reason', :reason,
        'prior_evidence_run_ids', COALESCE((SELECT evidence_run_ids_json FROM edge_verdicts WHERE version_id = :version_id), '[]')
    ),
    :updated_at_mmt
FROM strategy_versions
WHERE version_id = :version_id
ON CONFLICT(version_id) DO UPDATE SET
    edge_verified         = 0,
    verdict               = 'QUARANTINE',
    fail_closed_passed    = 0,
    reviewed_by           = excluded.reviewed_by,
    evidence_run_ids_json = json_object(
        'demoted_from', edge_verdicts.verdict,
        'reason', :reason,
        'prior_evidence_run_ids', COALESCE(edge_verdicts.evidence_run_ids_json, '[]')
    ),
    updated_at_mmt        = excluded.updated_at_mmt;

-- 4. Post-flight assertion: confirm the version is no longer eligible for demo/live manifests.
SELECT
    CASE
        WHEN NOT EXISTS (SELECT 1 FROM v_eligible_for_demo WHERE version_id = :version_id)
        THEN 'DEMOTED_AND_QUARANTINED'
        ELSE RAISE(ABORT, 'Demotion failed: version still present in v_eligible_for_demo')
    END;

COMMIT;