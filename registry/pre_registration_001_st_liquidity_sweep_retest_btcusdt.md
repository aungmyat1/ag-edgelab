# Pre-registration — Adaptive Edge Discovery: ST_LIQUIDITY_SWEEP_RETEST_V1 (BTCUSDT M5)

**Status:** PRE-REGISTERED (locked before any model fitting)
**Date:** 2026-12-26 · **Owner:** Aung Myat (reviewer: MetaTrader Assistant)
**Rule:** Discovery != Verification. This file pre-registers features, regime
folds, gates, and success thresholds. Changing them AFTER fitting invalidates
the experiment and the hypothesis must be re-sealed at DISCOVERY_ONLY.

## 1. Target

- Strategy version: `ST_LIQUIDITY_SWEEP_RETEST_V1`
- Instrument: BTCUSDT M5 (MT5 Tester\cache/TPB provenance + Bybit V5 / Parquet where spread and maker/taker fees are logged)
- Contract (4-part, registry canonical): C3/C5 sweep+CHOCH, prev-UTC-day pool
  (288 closed M5 bars), LIMIT retest expiry <= 3 bars, RR >= 1.5-2.0.

## 2. Locked feature set (pre-registered)

| # | Feature | Definition | Rationale |
|---|---|---|---|
| F1 | Session window | Asia/Rangoon (UTC+6:30): trade 07:00-15:00 MMT = 00:30-08:30 UTC | matches ASIAN_LONDON / LONDON_NEWYORK ref-pair card windows |
| F2 | ATR-normalized displacement | sweep beyond ref low/high scaled by ATR14 on the trigger TF | normalization so displacement is comparable across regimes |
| F3 | Relative volume | bar volume / EMA(20) volume on trigger TF | volume surge proxy for sweep conviction |
| F4 | Spread-to-SL gate | spread <= 15% of stop (0.15 R) — hard reject above | contract extra-limits; enforced pre-model |

No other feature may be added to the candidate without a new pre-registration.

## 3. Regime + validation protocol

- Fit regime models (HMM_v1 / HDBSCAN_v1) and SHAP importance **strictly inside IS folds**.
- Chronological walk-forward: fixed IS window -> next OOS fold -> slide. No post-hoc rule edits.
- Holdout: one untouched final segment; holdout_sha256 must be committed BEFORE
  the OOS open (verified: hash pinned, not extractable from training).
- Provenance: every snapshot keys dataset_id -> datasets(artifact_sha256) in the registry.

## 4. Promotion gates (unchanged from registry)

- Hypothesis may reach HOLD_PASS only with: holdout_sha256 (64 hex) + wf_oos_expectancy_r.
- HOLD_PASS is DISCOVERY evidence only. Real promotion still requires
  `promote_demo_approved.sql` on backtest_runs (OOS PF > 1.0 + FULL_YEAR PF >= 1.0
  + fail_closed_passed + human verdict).
- Health monitor may downgrade (WARNING -> REDUCED_CONFIDENCE, DECAYED -> PAUSED/
  QUARANTINE); it never auto-promotes back to DEMO_APPROVED.

## 5. Negative control

- `PivotEmaRsiScalper_v148` stays QUARANTINE. The drift detector MUST flag its
  (all-IS, fragile) run set as decaying/non-generalizing before it can ever be
  reconsidered — a benchmark for the detector, not a candidate.

## 6. Falsification thresholds (locked)

- HOLD_PASS requires wf_oos_expectancy_r >= 0.15 R over >= 4 chronological folds.
- Any fold with expectancy_r <= 0 or PF < 1.0 -> hypothesis REJECTED (no partial credit).
- Spread-to-SL p95 > 0.15 across folds -> REJECTED (execution-cost drift failure).