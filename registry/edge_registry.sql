-- edge_registry.sql — Strategy & Backtest Version Database
-- Tailored to: 4-part schema (Entry Window, Trigger, Confirmation, Trade Management),
-- MT5 Tester cache/TPB artifacts, ag-edgelab verification gates.
-- Immutable code/config versions + raw run artifacts (SHA-256) + promotion gates.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS strategies (
    strategy_id     TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    asset_class     TEXT NOT NULL, -- FX, CRYPTO, METAL
    primary_symbol  TEXT,
    primary_tf      TEXT,
    created_at_mmt  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS strategy_versions (
    version_id            TEXT PRIMARY KEY,
    strategy_id           TEXT NOT NULL REFERENCES strategies(strategy_id),
    parent_version_id     TEXT REFERENCES strategy_versions(version_id),
    semver_or_tag         TEXT NOT NULL,
    mq5_path              TEXT,
        mq5_sha256            TEXT NOT NULL, -- MQL5 source hash; 'NO_EA_YET' sentinel when no EA exists
        spec_sha256           TEXT, -- frozen strategy-contract document hash (distinct from mq5_sha256)
    entry_window_json     TEXT NOT NULL, -- session, UTC/MMT hours, blackout rules
    trigger_json          TEXT NOT NULL, -- sweep, pivot, breakout, FVG
    confirmation_json     TEXT NOT NULL, -- EMA alignment, RSI band, HTF bias
    trade_management_json TEXT NOT NULL, -- SL, 1R 50% partial, BE, ATR trail, post-only
    status                TEXT NOT NULL DEFAULT 'DRAFT',
    created_at_mmt        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS datasets (
    dataset_id        TEXT PRIMARY KEY,
    source_venue      TEXT NOT NULL, -- MT5_VTMARKETS, BYBIT, MEXC, PARQUET
    symbol            TEXT NOT NULL,
    timeframe         TEXT NOT NULL,
    tick_quality      TEXT NOT NULL, -- REAL_TICK, M1_OHLC, SYNTHETIC
    range_start_utc   TEXT NOT NULL,
    range_end_utc     TEXT NOT NULL,
    artifact_sha256   TEXT NOT NULL,
    median_spread_pts REAL
);

CREATE TABLE IF NOT EXISTS backtest_runs (
    run_id            TEXT PRIMARY KEY,
    version_id        TEXT NOT NULL REFERENCES strategy_versions(version_id),
    dataset_id        TEXT NOT NULL REFERENCES datasets(dataset_id),
    source_type       TEXT NOT NULL, -- TESTER_CACHE, TPB_HTML, AUDIT_MD, VBT
    split_role        TEXT NOT NULL, -- IS, OOS, FULL_YEAR, WALK_FORWARD
    artifact_path     TEXT NOT NULL,
    artifact_sha256   TEXT NOT NULL,
    total_trades      INTEGER NOT NULL DEFAULT 0,
    profit_factor     REAL,
    net_profit        REAL,
    max_dd_pct        REAL,
    expectancy_r      REAL,
    spread_sl_ratio   REAL,
    edge_verified     INTEGER NOT NULL DEFAULT 0,
    notes             TEXT,
    ingested_at_mmt   TEXT NOT NULL,
    UNIQUE(version_id, dataset_id, split_role, artifact_sha256)
);

-- Promotion ledger — only a human gatekeeper may set edge_verified=1 on a version.
CREATE TABLE IF NOT EXISTS edge_verdicts (
    version_id          TEXT PRIMARY KEY REFERENCES strategy_versions(version_id),
    edge_verified       INTEGER NOT NULL DEFAULT 0, -- 0/1
    verdict             TEXT NOT NULL DEFAULT 'CANDIDATE', -- CANDIDATE, QUARANTINE, REJECTED, DEMO_APPROVED
    fail_closed_passed  INTEGER NOT NULL DEFAULT 0,
    reviewed_by         TEXT,
    evidence_run_ids_json TEXT,
    updated_at_mmt      TEXT NOT NULL
);

CREATE VIEW IF NOT EXISTS v_latest_edge_status AS
SELECT
    sv.strategy_id,
    sv.version_id,
    sv.parent_version_id,
    COUNT(br.run_id) AS run_count,
    MAX(CASE WHEN br.split_role = 'OOS' THEN br.profit_factor END) AS best_oos_pf,
    MIN(CASE WHEN br.split_role = 'FULL_YEAR' THEN br.profit_factor END) AS min_1y_pf,
    MAX(br.edge_verified) AS any_verified_flag,
    CASE
        WHEN sv.version_id LIKE 'PivotEmaRsiScalper%' THEN 'QUARANTINE'
        WHEN MAX(br.edge_verified) = 1 AND COUNT(DISTINCT br.split_role) >= 2 THEN 'EDGE_VERIFIED'
        ELSE 'UNVERIFIED'
    END AS registry_verdict
FROM strategy_versions sv
LEFT JOIN backtest_runs br ON br.version_id = sv.version_id
GROUP BY sv.strategy_id, sv.version_id, sv.parent_version_id;

-- Promotion gate: only versions with a positive OOS arm AND a FULL_YEAR check
-- (or walk-forward) that pass fail-closed are eligible for live/demo manifests.
CREATE VIEW IF NOT EXISTS v_eligible_for_demo AS
SELECT
    v.version_id,
    v.strategy_id,
    v.best_oos_pf,
    v.min_1y_pf,
    e.fail_closed_passed
FROM v_latest_edge_status v
JOIN edge_verdicts e ON e.version_id = v.version_id
WHERE v.any_verified_flag = 1
  AND v.best_oos_pf > 1.0
  AND v.min_1y_pf IS NOT NULL AND v.min_1y_pf >= 1.0
  AND e.edge_verified = 1
  AND e.fail_closed_passed = 1
  AND e.verdict = 'DEMO_APPROVED';