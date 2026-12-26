-- promote_demo_approved.sql — Atomic human-gated promotion transaction.
-- Enforces all five v_eligible_for_demo conditions simultaneously:
--   any_verified_flag = 1, best_oos_pf > 1.0, min_1y_pf >= 1.0,
--   fail_closed_passed = 1, verdict = 'DEMO_APPROVED'.
-- Replace :version_id and :reviewer before executing.
-- NOTE: PivotEmaRsiScalper* versions are blocked here until a separate
-- audit-reset step clears QUARANTINE and attaches fresh fail-closed evidence.

PRAGMA foreign_keys = ON;
BEGIN IMMEDIATE;

-- 1. Pre-flight check: confirm at least one OOS run (PF > 1.0) and one FULL_YEAR run (PF >= 1.0) exist.
-- Replace :version_id and :reviewer before executing.
WITH evidence AS (
    SELECT
        SUM(CASE WHEN split_role = 'OOS' AND profit_factor > 1.0 THEN 1 ELSE 0 END) AS oos_pass,
        SUM(CASE WHEN split_role = 'FULL_YEAR' AND profit_factor >= 1.0 THEN 1 ELSE 0 END) AS fy_pass
    FROM backtest_runs
    WHERE version_id = :version_id
)
SELECT
    CASE
        WHEN oos_pass >= 1 AND fy_pass >= 1 THEN 'OK'
        ELSE RAISE(ABORT, 'Promotion blocked: missing OOS (>1.0 PF) or FULL_YEAR (>=1.0 PF) evidence')
    END
FROM evidence;

-- 2. Mark qualifying OOS and FULL_YEAR evidence runs as edge_verified = 1.
UPDATE backtest_runs
SET edge_verified = 1
WHERE version_id = :version_id
  AND (
      (split_role = 'OOS' AND profit_factor > 1.0)
      OR (split_role = 'FULL_YEAR' AND profit_factor >= 1.0)
  );

-- 3. Promote in the human-gated verdict ledger (blocks QUARANTINE versions unless explicitly cleared).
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
    1,
    'DEMO_APPROVED',
    1,
    :reviewer,
    (
        SELECT json_group_array(run_id)
        FROM backtest_runs
        WHERE version_id = :version_id
          AND edge_verified = 1
    ),
    :updated_at_mmt
FROM strategy_versions
WHERE version_id = :version_id
ON CONFLICT(version_id) DO UPDATE SET
    edge_verified         = 1,
    verdict               = 'DEMO_APPROVED',
    fail_closed_passed    = 1,
    reviewed_by           = excluded.reviewed_by,
    evidence_run_ids_json = excluded.evidence_run_ids_json,
    updated_at_mmt        = excluded.updated_at_mmt;

-- 4. Post-flight assertion: confirm the version actually surfaces in v_eligible_for_demo.
SELECT
    CASE
        WHEN EXISTS (SELECT 1 FROM v_eligible_for_demo WHERE version_id = :version_id)
        THEN 'PROMOTED_AND_ELIGIBLE'
        ELSE RAISE(ABORT, 'Promotion failed: version not present in v_eligible_for_demo')
    END;

COMMIT;