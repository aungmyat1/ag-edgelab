-- Adapted from the owner-supplied schema. Unknowns are NULL, never zero defaults.
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS journal_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS strategy_versions(
 strategy_version_id TEXT PRIMARY KEY,strategy_family TEXT NOT NULL,version_tag TEXT NOT NULL,
 governance_status TEXT NOT NULL CHECK(governance_status IN ('DRAFT','EXPLORATORY_UNVERIFIED','QUARANTINED','RESEARCH_ONLY_NON_PROMOTABLE')),
 source_path TEXT,source_sha256 TEXT CHECK(source_sha256 IS NULL OR length(source_sha256)=64),
 binary_path TEXT,binary_sha256 TEXT CHECK(binary_sha256 IS NULL OR length(binary_sha256)=64),
 preset_path TEXT,preset_sha256 TEXT CHECK(preset_sha256 IS NULL OR length(preset_sha256)=64),
 rules_json TEXT NOT NULL,notes_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS backtest_runs(
 run_id TEXT PRIMARY KEY,strategy_version_id TEXT NOT NULL REFERENCES strategy_versions,
 run_class TEXT NOT NULL CHECK(run_class IN ('DRY_RUN_DIAGNOSTIC','EXPLORATORY_DEV','DEVELOPMENT_BASELINE','PREREGISTERED_IS','HOLDOUT_OOS')),
 data_exposure_tag TEXT NOT NULL CHECK(data_exposure_tag IN ('EXPOSED_DEV','UNEXPOSED_OOS','UNKNOWN')),
 edge_verdict TEXT NOT NULL CHECK(edge_verdict IN ('UNVERIFIED','INSUFFICIENT_EVIDENCE','NO_EDGE','EDGE_VERIFIED')),
 verification_stage TEXT NOT NULL,broker_server TEXT,symbol TEXT,timeframe TEXT,modeling_mode TEXT,
 date_from TEXT,date_to TEXT,timestamp_basis TEXT NOT NULL DEFAULT 'BROKER_SERVER_UNQUALIFIED',
 initial_deposit REAL,final_balance REAL,net_profit REAL,profit_factor REAL,
 max_balance_dd_abs REAL,max_balance_dd_pct REAL,max_equity_dd_abs REAL,max_equity_dd_pct REAL,
 applied_leverage INTEGER,clock_authority_status TEXT NOT NULL,cost_authority_status TEXT NOT NULL,
 margin_authority_status TEXT NOT NULL,bundle_root_path TEXT,manifest_sha256 TEXT,
 notes_json TEXT NOT NULL,executed_utc TEXT
);
CREATE TABLE IF NOT EXISTS opportunity_windows(
 window_id TEXT PRIMARY KEY,run_id TEXT NOT NULL REFERENCES backtest_runs,
 session_date TEXT,session_label TEXT,window_start_ts TEXT,window_end_ts TEXT,
 is_complete INTEGER CHECK(is_complete IN (0,1)),expected_bars INTEGER,observed_bars INTEGER,
 range_high REAL,range_low REAL,range_width_pts REAL,atr_value REAL,htf_bias TEXT,rejection_reason TEXT,
 provenance_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS evidence_artifacts(
 artifact_id TEXT PRIMARY KEY,run_id TEXT REFERENCES backtest_runs,path TEXT NOT NULL,
 sha256 TEXT NOT NULL CHECK(length(sha256)=64),byte_size INTEGER NOT NULL,role TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS signal_events(
 signal_id TEXT PRIMARY KEY,run_id TEXT NOT NULL REFERENCES backtest_runs,
 window_id TEXT REFERENCES opportunity_windows,bar_open_ts TEXT,bar_close_ts TEXT,
 side TEXT CHECK(side IN ('LONG','SHORT')),trigger_type TEXT NOT NULL,confirmation_json TEXT NOT NULL,
 planned_entry REAL,planned_sl REAL,planned_tp REAL,sl_distance_pts REAL,sl_distance_price REAL,
 spread_pts REAL,spread_to_sl_pct REAL,planned_lots REAL,planned_risk_money REAL,
 decision TEXT NOT NULL CHECK(decision IN ('ACCEPTED','REJECTED','DRY_RUN_LOGGED','UNRESOLVED')),
 rejection_reason TEXT,source_line INTEGER,provenance_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS entry_attempts(
 attempt_id TEXT PRIMARY KEY,run_id TEXT NOT NULL REFERENCES backtest_runs,
 signal_id TEXT NOT NULL REFERENCES signal_events,event_ts TEXT,side TEXT CHECK(side IN ('LONG','SHORT')),
 decision TEXT NOT NULL,reason TEXT,request_called INTEGER,retcode INTEGER,
 broker_order_id TEXT,broker_deal_id TEXT,planned_entry REAL,planned_sl REAL,planned_tp REAL,
 planned_lots REAL,spread_to_sl_pct REAL,margin_required REAL,source_line INTEGER,raw_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trades(
 trade_id TEXT PRIMARY KEY,run_id TEXT NOT NULL REFERENCES backtest_runs,
 signal_id TEXT REFERENCES signal_events,broker_position_id TEXT,broker_entry_order_id TEXT,
 broker_entry_deal_id TEXT NOT NULL,side TEXT NOT NULL CHECK(side IN ('LONG','SHORT')),
 entry_ts TEXT NOT NULL,entry_price REAL NOT NULL,initial_sl REAL,initial_tp REAL,initial_lots REAL NOT NULL,
 initial_risk_money REAL,exit_ts TEXT,avg_exit_price REAL,exit_reason TEXT,remaining_lots REAL,
 gross_pnl REAL,commission REAL,swap REAL,net_pnl REAL,realized_r REAL,provenance_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS deal_events(
 deal_event_id TEXT PRIMARY KEY,run_id TEXT NOT NULL REFERENCES backtest_runs,
 trade_id TEXT REFERENCES trades,broker_deal_id TEXT NOT NULL,broker_order_id TEXT,
 broker_position_ref TEXT,event_ts TEXT,side TEXT NOT NULL CHECK(side IN ('LONG','SHORT')),
 entry_flag TEXT NOT NULL CHECK(entry_flag IN ('ENTRY','EXIT','UNRESOLVED')),
 price REAL,volume REAL,gross_pnl REAL,commission REAL,swap REAL,net_pnl REAL,
 source_line INTEGER NOT NULL,link_status TEXT NOT NULL,raw_line TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS trade_management_events(
 mgmt_event_id TEXT PRIMARY KEY,run_id TEXT NOT NULL REFERENCES backtest_runs,
 trade_id TEXT REFERENCES trades,broker_position_ref TEXT,event_ts TEXT NOT NULL,
 event_type TEXT NOT NULL CHECK(event_type IN ('SL_TIGHTENED','SL_MODIFIED','SL_MOVED_BREAKEVEN','PARTIAL_CLOSE','TP_MODIFIED','FINAL_EXIT','EXIT_UNRESOLVED')),
 broker_deal_id TEXT,old_sl REAL,new_sl REAL,old_tp REAL,new_tp REAL,closed_lots REAL,
 remaining_lots REAL,realized_pnl_delta REAL,trigger_reason TEXT,source_line INTEGER NOT NULL,
 provenance_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS import_issues(
 issue_id TEXT PRIMARY KEY,run_id TEXT NOT NULL REFERENCES backtest_runs,code TEXT NOT NULL,
 details_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ingestion_receipts(
 run_id TEXT PRIMARY KEY REFERENCES backtest_runs,manifest_sha256 TEXT NOT NULL,
 producer_sha256 TEXT NOT NULL,rows_sha256 TEXT NOT NULL,counts_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_journal_runs_strategy ON backtest_runs(strategy_version_id);
CREATE INDEX IF NOT EXISTS idx_journal_signals ON signal_events(run_id,decision);
CREATE INDEX IF NOT EXISTS idx_journal_trades ON trades(run_id,entry_ts);
CREATE INDEX IF NOT EXISTS idx_journal_management ON trade_management_events(run_id,trade_id,event_ts);
-- Aggregate each population before joining: no signals x trades fanout.
CREATE VIEW IF NOT EXISTS v_run_funnel AS
 WITH s AS(SELECT run_id,count(*) total_signals,
 sum(decision='ACCEPTED') accepted_signals,sum(decision='REJECTED') rejected_signals,
 sum(decision='UNRESOLVED') unresolved_signals FROM signal_events GROUP BY run_id),
 t AS(SELECT run_id,count(*) executed_trades,count(net_pnl) trades_with_net_pnl,
 sum(net_pnl) sum_trade_net_pnl,avg(realized_r) avg_realized_r FROM trades GROUP BY run_id)
 SELECT r.run_id,r.strategy_version_id,r.run_class,r.edge_verdict,r.net_profit reported_run_net_profit,
 CASE WHEN i.run_id IS NOT NULL THEN coalesce(s.total_signals,0) END total_signals,
 CASE WHEN i.run_id IS NOT NULL THEN coalesce(s.accepted_signals,0) END accepted_signals,
 CASE WHEN i.run_id IS NOT NULL THEN coalesce(s.rejected_signals,0) END rejected_signals,
 CASE WHEN i.run_id IS NOT NULL THEN coalesce(s.unresolved_signals,0) END unresolved_signals,
 CASE WHEN i.run_id IS NOT NULL THEN coalesce(t.executed_trades,0) END executed_trades,
 CASE WHEN i.run_id IS NOT NULL THEN coalesce(t.trades_with_net_pnl,0) END trades_with_net_pnl,
 t.sum_trade_net_pnl,t.avg_realized_r FROM backtest_runs r LEFT JOIN s USING(run_id) LEFT JOIN t USING(run_id)
 LEFT JOIN ingestion_receipts i USING(run_id);
CREATE VIEW IF NOT EXISTS v_rejection_breakdown AS
 SELECT run_id,rejection_reason,count(*) rejected_count FROM signal_events
 WHERE decision='REJECTED' GROUP BY run_id,rejection_reason;
CREATE VIEW IF NOT EXISTS v_partial_close_impact AS
 SELECT run_id,count(*) partial_events,count(trade_id) linked_partial_events,
 sum(closed_lots) closed_lots,count(realized_pnl_delta) events_with_pnl,
 sum(realized_pnl_delta) known_pnl_delta FROM trade_management_events
 WHERE event_type='PARTIAL_CLOSE' GROUP BY run_id;
