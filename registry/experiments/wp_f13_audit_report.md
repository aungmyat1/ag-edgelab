# WP-F13-AUDIT — Preflight Audit Report

**Mission ID:** WP-F13-AUDIT
**Status:** COMPLETE (read-only audit; no backtest executed)
**Date:** 2026-12-26
**Baseline:** `main` @ `85f50a64d2c2524a929a96656e13925fda9109b6`
**Maker:** Aung Myat · **Checker:** MetaTrader Assistant (independent)
**Scope:** Read-only inspection of strategy identity, crypto data provenance,
funnel analyzer capability, and governance. No backtest, no data download, no
repo modification, no OOS/holdout access.

---

## 1. Repository baseline

- `BASE_SHA = 85f50a64d2c2524a929a96656e13925fda9109b6` (main)
- `FINAL_SHA = UNCHANGED` (audit is read-only; no commits made)
- `WORKTREE_CHANGED = NO` (only this report + mission draft added as new files)
- `BACKTEST_EXECUTED = NO` · `STRATEGY_TESTER_EXECUTED = NO` · `DATA_DOWNLOADED = NO`
- `OOS_ACCESSED = NO` · `SEALED_HOLDOUT_ACCESSED = NO` · `TRADING_ACTIONS = NONE`
- `EXECUTION_CAPABILITY_ADDED = NO`

## 2. BTC strategy identity — `ST_LIQUIDITY_SWEEP_RETEST_V1`

| Item | Finding | Source |
|---|---|---|
| Verdict | `VERIFICATION_RECORD_ONLY` / `INSUFFICIENT_EVIDENCE` | `config/governance/candidate_ledger.json` |
| Failure stage | `EVIDENCE_POPULATION` — "no qualifying historical economic population committed for BTCUSDT v2.0.0; forward observation 0/30" | same |
| Strategy hash | **NOT FROZEN** ("not frozen in this repository") | same |
| Evidence bundle | Archived on `feat/strategy-verification` branch | same |
| Reproducibility | Not reproducible from `main` — no committed real-data economic population | same |

**Blocked.** The candidate has no frozen identity and no qualifying real-data
population. It cannot be measured through the three funnels until WP-F13-CONTRACT
freezes the rules and WP-F13-DATA qualifies real BTC data.

## 3. Crypto historical data — provenance findings

| Source | Status | Contract failures |
|---|---|---|
| **Bybit** (archived `feat/bybit-public-data`) | NOT MERGED | missing-bar validation FAIL; raw archive SHA-256 FAIL; no dataset manifest |
| **Binance** (archived `feat/crypto-btc-spot-candidate`) | NOT MERGED | missing-bar detection FAIL; no zip hashes; timestamp convention PARTIAL |
| **Synthetic** `data/artifacts/synthetic_btcusdt` | CI fixture only | `dataset_is_authoritative: false`; constant volume=1.0; **NOT edge evidence** |
| **Acquisition script** `scripts/acquire_btcusdt_perp_m5.sh` | Present at baseline | Binance USDⓈ-M futures monthly zips, SHA-256 pinning, but **sandbox egress blocked** — never executed |

Source: `config/governance/data_authority_gap.json` (crypto_coverage), archived
branch reviews.

## 4. Data authority gap assessment

Per `data_authority_gap.json` `CRYPTO_STATUS = REAL_DATA_AUTHORITY_INSUFFICIENT_SYNTHETIC_LANE_IS_NOT_EDGE_EVIDENCE`.

The multi-year data authority contract requires: source provenance, raw SHA-256
pinned before derivation, timezone normalization, gap inventory, duplicate
policy, causal resampling, DEVELOPMENT/OOS/SEALED_HOLDOUT partitions, and
provenance. **No crypto dataset satisfies all requirements.** The Bybit and
Binance adapters each fail missing-bar validation and checksum provenance.

**Verdict: BLOCKED** for real BTC data authority.

## 5. Funding and execution-cost authority

- Funding: Bybit adapter has funding history API + conservative synthetic-schedule
  fallback (PASS per review). Binance is spot (N/A).
- Friction: `friction_authority_gap.json` — repository-level friction authority
  is **missing** (the 2017 FX lane used VT Markets RAW ECN baseline + measured
  Dukascopy XAUUSD spread as a campaign-level authority, not a repo authority).
- For BTCUSDT perp: maker/taker fees, funding, spread, slippage assumptions are
  **not established** in a repo authority.

**Verdict: INSUFFICIENT** — friction authority must be built for BTC perp before
any cost-adjusted backtest.

## 6. Existing three-funnel analyzer capability matrix

Canonical (per `config/governance/canonical_subsystems.json`):
`src/ag_edgelab/analytics/funnel.py` + `analytics/diagnostic.py` +
`contracts/diagnostic.py` (Universal Three-Funnel Analyzer V0.2).

| Capability | Present? | Evidence |
|---|---|---|
| Trigger target-reach | ✅ | `TargetReachability` (target_r, reached_n, reached_pct) |
| Confirmation target-reach | ✅ | `analyze_three_funnel` with `stage_excursions` |
| MFE/MAE | ✅ | `ExcursionObservation` / `StageExcursionObservation` |
| Exit-policy diagnostics | ✅ | `ExitPolicyDiagnostic` (win_rate, expectancy_r, PF, max_dd_r) |
| Wilson CI | ✅ | `wilson_interval` (single implementation) |
| Sample-size handling | ✅ | `_pct_reached`, `_economics` with n=0 → None |
| Candidate identity/event accounting | ⚠️ | `CandidateRecord` exists; real-strategy generator missing |
| Multi-exit trade-management R | ⚠️ | `ExitPolicyResult` exists; deterministic multi-exit runner missing |
| Chronological/lookahead protection | ⚠️ | Data layer has fail-closed guards; strategy runner not wired |
| EDGE_VERIFIED authority | ✅ | Explicitly DEVELOPMENT-only (no EDGE_VERIFIED bound) |

**Smallest gap:** connect the canonical analyzer to a real-strategy candidate
generator with complete event accounting + deterministic multi-exit R
calculations. Do not build a parallel analyzer.

## 7. Governance and data partitions

- FX 2017: DEVELOPMENT `[2017-01-01, 2017-09-01)`, OOS `[2017-09-01, 2017-12-01)`
  **CONSUMED twice** (OOS-001, OOS-002), SEALED_HOLDOUT `[2017-12-01, 2018-01-01)`
  **NEVER OPENED** (fail-closed `HoldoutAccessError`).
- Crypto: no partitions registered; no OOS consumed; no sealed holdout exists.
- Contamination: no BTC-specific contamination recorded; FX Asian-sweep lane
  disclosed as conceptual lineage only.

**Implication:** a BTC experiment would need fresh partitions defined and
committed BEFORE any candidate work (per the multi-year contract).

## 8. Blockers ranked by severity

1. **No real BTC data authority** (missing-bar + provenance contracts fail) — blocks everything.
2. **Strategy hash not frozen** — cannot reproduce or measure the candidate.
3. **No repo friction authority for BTC perp** — cannot compute cost-adjusted metrics.
4. **No real-strategy runner wired to the funnel analyzer** — engine gap.
5. **No crypto partitions defined** — governance gap.

## 9. Recommended implementation sequence

| Order | WP | Completion condition |
|---|---|---|
| 1 | WP-F13-AUDIT | ✅ This report (independently checked) |
| 2 | WP-F13-DATA | Real BTC dataset passes crypto data authority (fix missing-bar + provenance) |
| 3 | WP-F13-CONTRACT | Trigger/confirmation/management contracts frozen + hash |
| 4 | WP-F13-ENGINE | Canonical funnel analyzer + real strategy runner + multi-exit R |
| 5 | WP-F13-DEV | Explicitly authorized DEVELOPMENT backtest |
| 6 | WP-F13-VERIFY | Frozen survivor → separately authorized verification |

## 10. Completion record

```
STATUS = BLOCKED (data authority) — audit itself PASS
BASE_SHA = 85f50a64d2c2524a929a96656e13925fda9109b6
FINAL_SHA = UNCHANGED
WORKTREE_CHANGED = NO
BACKTEST_EXECUTED = NO
STRATEGY_TESTER_EXECUTED = NO
DATA_DOWNLOADED = NO
OOS_ACCESSED = NO
SEALED_HOLDOUT_ACCESSED = NO
TRADING_ACTIONS = NONE
EXECUTION_CAPABILITY_ADDED = NO
MAKER = Aung Myat
CHECKER = MetaTrader Assistant
CHECKER_INDEPENDENT = YES
```

**Bottom line:** the audit confirms the pasted analysis. The three-funnel
analyzer foundation exists and is reusable, but **real BTC data qualification is
the main blocker** — no credible BTC three-funnel backtest can run until
WP-F13-DATA passes. The next engineering priority is building the crypto data
authority (fix missing-bar validation + raw SHA-256 provenance), not coding the
strategy.