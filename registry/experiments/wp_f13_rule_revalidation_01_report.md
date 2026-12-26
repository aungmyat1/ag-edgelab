# WP-F13-RULE-REVALIDATION-01 — Rule-to-Code Audit & Revalidation Plan

**Status:** PASS_WITH_GAPS (audit complete; gaps documented)
**Date:** 2026-12-26 · **Branch:** chore/mt5-research-artifacts
**Maker:** Aung Myat · **Independent Checker:** PENDING (separate reviewer required)
**Scope:** READ-ONLY. No backtests, no tester runs, no data downloads, no OOS/
holdout access, no orders, no DB writes, no source edits, no commits/pushes.

---

## 1. Strategy identity & authority

| Artifact | Identity | Hash |
|---|---|---|
| Contract doc | `wp_f13_contract_01.md` | spec_sha256 `26daffd5...` (registry) |
| Registry contract version | `ST_LIQUIDITY_SWEEP_RETEST_CONTRACT_v1.0.0` | FROZEN_CONTRACT, mq5=`NO_EA_YET` |
| Registry strategy version | `ST_LIQUIDITY_SWEEP_RETEST_V1` | v1/CANONICAL/BACKFILLED_SPEC |
| EA source | `P1144985_SweepRetest.mq5` | **B9826C3F...** |
| EA binary | `P1144985_SweepRetest.ex5` | **7B917D86...** |
| DEV report | `wp_f13_dev_01_report.md` | — |
| Tester config | `wp_f13_dev_01_tester.ini` + `.set` | — |

## 2. Contradictions resolved

| # | Contradiction | Finding |
|---|---|---|
| 1 | Contract doc DRAFT vs registry FROZEN_CONTRACT | **Confirmed.** Doc header says "DRAFT — requires owner approval"; registry says FROZEN_CONTRACT. The freeze was owner-approved in-session but the doc was never updated. |
| 2 | Registry `NO_EA_YET` vs compiled EA exists | **Confirmed.** Registry `mq5_sha256='NO_EA_YET'` but `P1144985_SweepRetest.ex5` exists (hash `7B917D86...`). The sentinel was never updated after the EA was identified. |
| 3 | Tester config "NOT executed" vs report "executed" | **Confirmed.** `.set` comment says "prepared, NOT executed"; DEV report says `BACKTEST_EXECUTED = YES`. The `.set` comment is stale. |
| 4 | EA implements H4/H1/M15/M5? | **NO.** EA uses only `PERIOD_H1` + `PERIOD_M5`. **H4 (direction) and M15 (sweep) are NOT implemented.** The EA is a different strategy than the frozen contract. |
| 5 | Exact hashes | Source `B9826C3F...`, binary `7B917D86...`, spec `26daffd5...`. |

## 3. Rule-to-code matrix (key findings)

| Phase | Contract rule | EA implementation | Status |
|---|---|---|---|
| CONTEXT | H4 swing + EMA50 direction | **Not present** (no H4 refs) | **NOT IMPLEMENTED** |
| LOCATION | H1 liquidity pool, ATR distance | H1 fractal swings (`ExtractFractalSwings(PERIOD_H1,...)`) | PARTIAL |
| TRIGGER | M15 sweep + reclaim | **Not present** (no M15 refs) | **NOT IMPLEMENTED** |
| RISK | Stop, spread buffer, RR floor | ATR(M5) stop buffer, `InpMaxSpreadRiskPct=15`, `InpMinTP2RewardRisk=1.5` | IMPLEMENTED |
| EXECUTION | M5 CHOCH, market/limit, expiry | M5 swings + entry drift check (`InpMaxEntryDriftR=0.35`), TTL | PARTIAL (no explicit CHOCH) |
| OUTCOME | TP1/partial/BE/TP2/stop/timeout | TP1 50% + BE + TP2 (`InpTP1VolumePct=50`) | IMPLEMENTED |

**Conclusion:** The EA implements an **H1/M5 variant** of sweep-retest, NOT the
frozen H4/H1/M15/M5 contract. The DEV result belongs to the EA variant, not the
contract version.

## 4. DEVELOPMENT result traceability

- Symbol: BTCUSD (VT Markets demo) ✓
- Window: 2025-01-02 → 2025-10-01 (tester.ini) ✓
- Model: every-tick real (Model=4) ✓
- EA: `P1144985_SweepRetest.ex5` (hash `7B917D86...`) ✓
- Report: `.htm` hash `034291ed...` ✓
- **Dataset hash = report hash** (`034291ed...`) — the dataset's `artifact_sha256`
  identifies the HTML report, NOT market data. **Violates data-authority
  requirement** (dataset hash must identify actual market data).
- Result (1 trade, −$16.50) is traceable to the EA variant, **not** the frozen
  contract version (which has no EA).

## 5. Funnel completeness

The EA logs rejects (drift, RR, TP-side, guard lock, weekend skip, ATR fail,
non-project symbol, real-account block) — good funnel accounting exists for
RISK/EXECUTION. **Missing:** CONTEXT/LOCATION/TRIGGER reject counts (H4/M15 not
implemented), and no explicit no-trade event ledger export (rejects are
`Print`-only, not structured records).

## 6. Registry & tests audit

- Run `RUN_DEV_20250102_20251001` → contract version (should be EA version).
- Dataset `DS_BTCUSD_M5_VTMARKETS_20250102_20251001` hash = report hash (wrong).
- `NO_EA_YET` sentinel: consumers must not treat it as a hash (documented).
- Tests: 46/46 pass; dedup test tolerates new cache artifacts (correct).

## 7. Recommended immutable baseline identity

```
ST_LIQUIDITY_SWEEP_RETEST_EA_v1.12   (the actual EA: H1/M5 variant)
  mq5_sha256 = B9826C3F...  (source)
  binary_sha256 = 7B917D86...  (ex5)
  parent = ST_LIQUIDITY_SWEEP_RETEST_CONTRACT_v1.0.0 (contract, H4/H1/M15/M5)
```

The contract (H4/H1/M15/M5) and the EA (H1/M5) are **different artifacts** and
must have separate identities.

## 8. Proposed child-experiment structure

Any rule change (e.g. add H4 direction, add M15 sweep) creates a **new child
version** — never modifies the frozen baseline. Each child: new spec hash, new
EA version, new DEV run, separate verdict.

## 9. Proposed DEVELOPMENT revalidation protocol

1. Fix the registry: EA version identity + real dataset hash (separate mission).
2. Decide: (a) implement the full H4/H1/M15/M5 contract in a new EA, or
   (b) revalidate the H1/M5 EA variant as its own contract.
3. Extend window to full ~2.8y tester history for sample size.
4. Structured funnel event export (not Print-only).
5. Independent Checker review before any verdict.

## 10. Independent Checker findings & unresolved risks

- **Checker: PENDING** — a separate reviewer must confirm this audit.
- Unresolved: dataset hash = report hash (data authority violation); EA/contract
  mismatch; `NO_EA_YET` sentinel stale; `.set` comment stale.

## 11. Final status

```
STATUS = PASS_WITH_GAPS
BACKTEST_EXECUTED = NO (this mission)
DATA_DOWNLOADED = NO
OOS_ACCESSED = NO
SEALED_HOLDOUT_ACCESSED = NO
TRADING_ACTIONS = NONE
DB_WRITES = NONE
SOURCE_EDITS = NONE
COMMITS_PUSHES = NONE
MAKER = Aung Myat
CHECKER = PENDING (independent reviewer required)
```

A successful audit does not establish profitability or authorize a backtest.