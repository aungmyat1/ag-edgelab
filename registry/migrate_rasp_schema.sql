-- ============================================================================
-- RASP Extension: Regime Snapshots, Health Events, Eligibility Rules & View
-- Preserves v_eligible_for_demo unchanged as the hard promotion gate.
-- ============================================================================
-- Reconciles the earlier adaptive-edge schema (regime_snapshots,
-- edge_health_events were created empty) into the canonical RASP schema.
-- GUARDED migration: run via migrate_rasp.py which checks row counts BEFORE
-- executing this script and aborts if the legacy tables are non-empty.
-- (SQLite cannot RAISE(ABORT) outside triggers, so the guard lives in Python.)

PRAGMA foreign_keys = ON;

-- --- Guarded supersede of legacy adaptive-edge tables ----------------------
-- migrate_rasp.py verifies both tables are empty before this runs.
DROP TABLE IF EXISTS edge_health_events;
DROP TABLE IF EXISTS regime_snapshots;
-- regime_eligibility_rules is recreated to add max_health_age_sec; guarded
-- empty-check in migrate_rasp.py covers it too.
DROP TABLE IF EXISTS regime_eligibility_rules;

CREATE TABLE IF NOT EXISTS regime_snapshots (
    snapshot_id         TEXT PRIMARY KEY,
    dataset_id          TEXT NOT NULL REFERENCES datasets(dataset_id),
    symbol              TEXT NOT NULL,
    timeframe           TEXT NOT NULL,
    bar_time_utc        TEXT NOT NULL,
    regime_label        TEXT NOT NULL CHECK (
        regime_label IN (
            'TRENDING',
            'RANGING',
            'COMPRESSION',
            'EXPANSION',
            'TRANSITION',
            'NEWS_SENSITIVE',
            'UNKNOWN'
        )
    ),
    regime_source       TEXT NOT NULL, -- RULE_BASELINE, HMM, HDBSCAN, LIGHTGBM_SHAP
    confidence_score    REAL CHECK (confidence_score IS NULL OR (confidence_score >= 0.0 AND confidence_score <= 1.0)),
    spread_to_sl_ratio  REAL,
    features_sha256     TEXT NOT NULL,
    created_at_mmt      TEXT NOT NULL,
    UNIQUE(dataset_id, bar_time_utc, regime_source)
);

CREATE INDEX IF NOT EXISTS idx_regime_snapshots_sym_tf_time
    ON regime_snapshots(symbol, timeframe, bar_time_utc DESC);

CREATE TABLE IF NOT EXISTS regime_eligibility_rules (
    version_id              TEXT PRIMARY KEY REFERENCES strategy_versions(version_id),
    allowed_regimes_json    TEXT NOT NULL, -- e.g. ["TRENDING","EXPANSION"]
    correlation_cluster     TEXT NOT NULL DEFAULT 'UNCLUSTERED', -- CRYPTO_BETA, USD_FX, METAL
    max_spread_to_sl_ratio  REAL NOT NULL DEFAULT 0.15,
    switch_cooldown_sec     INTEGER NOT NULL DEFAULT 3600,
    max_snapshot_age_sec    INTEGER NOT NULL DEFAULT 900,
        max_health_age_sec      INTEGER NOT NULL DEFAULT 3600,
    allow_warning_entries   INTEGER NOT NULL DEFAULT 0 CHECK (allow_warning_entries IN (0, 1)),
    updated_at_mmt          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS edge_health_events (
    health_event_id     TEXT PRIMARY KEY,
    version_id          TEXT NOT NULL REFERENCES strategy_versions(version_id),
    evaluated_at_utc    TEXT NOT NULL,
    evaluated_at_mmt    TEXT NOT NULL,
    window_trades       INTEGER NOT NULL DEFAULT 0,
    rolling_expectancy_r REAL,
    rolling_pf          REAL,
    win_rate_z          REAL,
    regime_similarity   REAL,
    adwin_drift_flag    INTEGER NOT NULL DEFAULT 0 CHECK (adwin_drift_flag IN (0, 1)),
    ph_drift_flag       INTEGER NOT NULL DEFAULT 0 CHECK (ph_drift_flag IN (0, 1)),
    exec_cost_ok        INTEGER NOT NULL DEFAULT 1 CHECK (exec_cost_ok IN (0, 1)),
    health_state        TEXT NOT NULL CHECK (
        health_state IN ('HEALTHY', 'WARNING', 'DECAYED', 'UNKNOWN')
    ),
    last_switch_utc     TEXT,
    evidence_sha256     TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_edge_health_events_ver_time
    ON edge_health_events(version_id, evaluated_at_utc DESC);

-- Derived RASP selector view:
-- 1. Historical verification: must come from v_eligible_for_demo
-- 2. Current health: latest edge_health_events row must not be DECAYED/UNKNOWN
-- 3. Current eligibility: latest regime_snapshots row must match rule + pass spread/cooldown gates
CREATE VIEW IF NOT EXISTS v_rasp_eligible_candidates AS
WITH latest_health AS (
    SELECT
        eh.*,
        ROW_NUMBER() OVER (
            PARTITION BY eh.version_id
            ORDER BY eh.evaluated_at_utc DESC, eh.rowid DESC
        ) AS rn
    FROM edge_health_events eh
),
latest_regime AS (
    SELECT
        rs.*,
        ROW_NUMBER() OVER (
            PARTITION BY rs.symbol, rs.timeframe, rs.dataset_id
            ORDER BY rs.bar_time_utc DESC, rs.rowid DESC
        ) AS rn
    FROM regime_snapshots rs
),
-- The candidate's authoritative evidence dataset: the dataset of its
-- edge_verified OOS run (verification evidence). Deterministic: OOS takes
-- precedence; if multiple OOS datasets exist, the most recent run wins.
-- Regime snapshots from OTHER datasets (e.g. a different venue) must never
-- qualify this candidate.
verified_dataset AS (
    SELECT
        br.version_id,
        br.dataset_id
    FROM backtest_runs br
    WHERE br.edge_verified = 1
      AND br.split_role = 'OOS'
    ORDER BY br.ingested_at_mmt DESC
    LIMIT 1
)
SELECT
    demo.version_id,
    demo.strategy_id,
    s.primary_symbol                  AS symbol,
    s.primary_tf                    AS timeframe,
    vd.dataset_id                   AS evidence_dataset_id,
    demo.best_oos_pf,
    demo.min_1y_pf,
    rules.correlation_cluster,
    COALESCE(lh.health_state, 'UNKNOWN') AS health_state,
    COALESCE(lh.rolling_expectancy_r, 0.0) AS rolling_expectancy_r,
    COALESCE(lh.adwin_drift_flag, 0)     AS adwin_drift_flag,
    COALESCE(lh.ph_drift_flag, 0)        AS ph_drift_flag,
    lr.regime_label                    AS current_regime,
    lr.bar_time_utc                    AS regime_bar_time_utc,
    lr.spread_to_sl_ratio,
    CASE
        WHEN lh.health_state = 'HEALTHY' THEN 'FULL_SIZE'
        WHEN lh.health_state = 'WARNING' AND rules.allow_warning_entries = 1 THEN 'REDUCED_CONFIDENCE'
        ELSE 'BLOCKED'
    END AS sizing_tier
FROM v_eligible_for_demo demo
JOIN strategy_versions sv
    ON sv.version_id = demo.version_id
JOIN strategies s
    ON s.strategy_id = sv.strategy_id
JOIN regime_eligibility_rules rules
    ON rules.version_id = demo.version_id
LEFT JOIN latest_health lh
    ON lh.version_id = demo.version_id AND lh.rn = 1
LEFT JOIN latest_regime lr
    ON lr.symbol = s.primary_symbol
   AND lr.timeframe = s.primary_tf
   AND lr.dataset_id = vd.dataset_id
   AND lr.rn = 1
LEFT JOIN verified_dataset vd
    ON vd.version_id = demo.version_id
WHERE
    -- Historical verification floor preserved via v_eligible_for_demo
    demo.fail_closed_passed = 1
    -- Regime must be bound to the candidate's verified evidence dataset
    AND vd.dataset_id IS NOT NULL
    -- Health must not be decayed or missing
    AND lh.health_state IN ('HEALTHY', 'WARNING')
    AND (lh.health_state = 'HEALTHY' OR rules.allow_warning_entries = 1)
    AND lh.adwin_drift_flag = 0
    AND lh.ph_drift_flag = 0
    AND lh.exec_cost_ok = 1
    -- Regime snapshot must exist and match the strategy's declared operating list
    AND lr.regime_label IS NOT NULL
    AND EXISTS (
        SELECT 1
        FROM json_each(rules.allowed_regimes_json) je
        WHERE je.value = lr.regime_label
    )
    -- Spread-to-SL gate (<= 15% default); NULL spread is UNKNOWN -> fail closed
        AND lr.spread_to_sl_ratio IS NOT NULL
        AND lr.spread_to_sl_ratio <= rules.max_spread_to_sl_ratio
        -- Snapshot freshness: 0 <= age <= max_snapshot_age_sec (future timestamps BLOCKED)
        AND (julianday('now') - julianday(lr.bar_time_utc)) * 86400.0 >= 0
        AND (julianday('now') - julianday(lr.bar_time_utc)) * 86400.0 <= rules.max_snapshot_age_sec
        -- Health freshness: latest health event must be recent (default 3600s)
        AND (julianday('now') - julianday(lh.evaluated_at_utc)) * 86400.0 >= 0
        AND (julianday('now') - julianday(lh.evaluated_at_utc)) * 86400.0 <= COALESCE(rules.max_health_age_sec, 3600)
    -- Switch cooldown guard (enforced when last_switch_utc is populated)
    AND (
        lh.last_switch_utc IS NULL
        OR (julianday(lr.bar_time_utc) - julianday(lh.last_switch_utc)) * 86400.0 >= rules.switch_cooldown_sec
    );
-- RASP fail-closed guard: health may never grant active posture to a version
-- that is QUARANTINE or not edge-verified (health != auto-unpause).
DROP VIEW IF EXISTS v_noncompliant_health;
DROP VIEW IF EXISTS v_health_permission_mismatch;
CREATE VIEW IF NOT EXISTS v_rasp_health_violations AS
SELECT
    eh.health_event_id,
    eh.version_id,
    eh.health_state,
    ev.verdict,
    ev.edge_verified
FROM edge_health_events eh
JOIN edge_verdicts ev ON ev.version_id = eh.version_id
WHERE (ev.verdict = 'QUARANTINE' OR ev.edge_verified = 0)
  AND eh.health_state IN ('HEALTHY', 'WARNING');