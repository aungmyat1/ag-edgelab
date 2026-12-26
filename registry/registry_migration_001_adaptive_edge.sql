-- registry_migration_001_adaptive_edge.sql
-- Adaptive Edge Discovery & Decay Detection — research-only extension.
-- Three research tables feed ZERO orders directly; verification/promotion still
-- flows exclusively through backtest_runs + edge_verdicts + promote_demo_approved.sql.

PRAGMA foreign_keys = ON;

-- Stage 1-2: regime snapshots (model-on-snapshot, research only)
CREATE TABLE IF NOT EXISTS regime_snapshots (
    snapshot_id         TEXT PRIMARY KEY,
    dataset_id          TEXT NOT NULL REFERENCES datasets(dataset_id),
    bar_time_utc        TEXT NOT NULL,
    regime_label        TEXT NOT NULL, -- TRENDING, RANGING, HIGH_VOL, LOW_VOL, NEWS_SENSITIVE, LIQUIDITY_TRANSITION
    regime_model        TEXT NOT NULL, -- HMM_v1, HDBSCAN_v1, ...
    spread_to_sl_ratio  REAL,
    funding_or_session_tag TEXT,
    created_at_mmt      TEXT NOT NULL
);

-- Stage 3-4: edge discovery hypotheses (ML may PROPOSE, never VERIFY)
CREATE TABLE IF NOT EXISTS edge_discovery_hypotheses (
    hypothesis_id       TEXT PRIMARY KEY,
    version_id          TEXT NOT NULL REFERENCES strategy_versions(version_id),
    condition_spec_json TEXT NOT NULL, -- e.g. {"H1_EMA50_ALIGNED":true,"M5_SWEEP":true,"SPREAD_SL_LE_0.15":true}
    discovery_source    TEXT NOT NULL, -- LIGHTGBM_SHAP, XGBOOST, ...
    is_expectancy_r     REAL,
    wf_oos_expectancy_r REAL,
    holdout_sha256      TEXT,
    gate_status         TEXT NOT NULL DEFAULT 'DISCOVERY_ONLY', -- DISCOVERY_ONLY, REJECTED, HOLD_PASS
    created_at_mmt      TEXT NOT NULL
);

-- Stage 5-6: edge health events (monitor may DOWNGRADE, never auto-promote)
CREATE TABLE IF NOT EXISTS edge_health_events (
    event_id            TEXT PRIMARY KEY,
    version_id          TEXT NOT NULL REFERENCES strategy_versions(version_id),
    evaluated_at_mmt    TEXT NOT NULL,
    rolling_r_n50       REAL,
    rolling_pf          REAL,
    win_rate_z          REAL,
    regime_similarity   REAL,
    adwin_drift_flag    INTEGER NOT NULL DEFAULT 0,
    ph_drift_flag       INTEGER NOT NULL DEFAULT 0,
    health_state        TEXT NOT NULL, -- HEALTHY, WARNING, DECAYED
    permission          TEXT NOT NULL, -- ACTIVE, REDUCED_CONFIDENCE, PAUSED, RESEARCH_REQUIRED
    created_at_mmt      TEXT NOT NULL
);

-- Guard view 1: hypotheses that claim PASS but lack an untouched holdout hash
-- are NOT promotable evidence — they must never feed v_eligible_for_demo.
CREATE VIEW IF NOT EXISTS v_noncompliant_hypotheses AS
SELECT
    hypothesis_id,
    version_id,
    gate_status,
    holdout_sha256,
    wf_oos_expectancy_r
FROM edge_discovery_hypotheses
WHERE gate_status = 'HOLD_PASS'
  AND (holdout_sha256 IS NULL OR length(holdout_sha256) != 64)
  OR (gate_status = 'HOLD_PASS' AND wf_oos_expectancy_r IS NULL);

-- Guard view 2: health events that improperly auto-promote (health may never
-- raise permission above the verdict ledger's state).
CREATE VIEW IF NOT EXISTS v_noncompliant_health AS
SELECT
    e.version_id,
    e.health_state,
    e.permission
FROM edge_health_events e
JOIN edge_verdicts ev ON ev.version_id = e.version_id
WHERE (ev.verdict = 'QUARANTINE' OR ev.edge_verified = 0)
  AND e.permission IN ('ACTIVE', 'REDUCED_CONFIDENCE');

-- Guard view 3: any active/demo permission that lacks a matching verdict sign-off.
CREATE VIEW IF NOT EXISTS v_health_permission_mismatch AS
SELECT
    e.version_id,
    e.permission
FROM edge_health_events e
WHERE e.permission = 'ACTIVE'
  AND NOT EXISTS (
      SELECT 1 FROM edge_verdicts ev
      WHERE ev.version_id = e.version_id AND ev.edge_verified = 1
  );