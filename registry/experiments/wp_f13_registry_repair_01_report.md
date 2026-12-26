# WP-F13-REGISTRY-REPAIR-01 — Registry Integrity Repair Report

**Status:** COMPLETE (owner-approved repair)
**Date:** 2026-12-26
**Branch:** `chore/mt5-research-artifacts`
**Maker:** Aung Myat · **Checker:** MetaTrader Assistant (independent)
**Owner approval:** Granted (add spec_sha256 column, restore original row,
create distinct contract version `ST_LIQUIDITY_SWEEP_RETEST_CONTRACT_v1.0.0`)

---

## 1. Problem (from independent review)

The WP-F13-CONTRACT-01 registration overwrote the existing
`ST_LIQUIDITY_SWEEP_RETEST_V1` registry row in place:
- Original: `v1` / `CANONICAL` / `BACKFILLED_SPEC` / created 2026-12-26T16:45
- Overwritten to: `v1.0.0-contract` / `FROZEN_CONTRACT` / created 20:20
- Contract hash was stored in `mq5_sha256` (wrong field — that's for MQL5 source)

## 2. Audit findings

| Item | Finding |
|---|---|
| Original row recoverable? | ✅ Yes — from git `961085c:registry/edge_registry.db` |
| Contract hash correct? | ✅ `26daffd5...` matches recomputed SHA-256 of `wp_f13_contract_01.md` |
| Schema has `spec_sha256`? | ❌ No — added in repair |
| `mq5_sha256` NOT NULL? | ✅ Yes — contract version uses `'NO_EA_YET'` sentinel (no EA exists) |

## 3. Repair performed (owner-approved)

1. **Schema migration:** `ALTER TABLE strategy_versions ADD COLUMN spec_sha256 TEXT`
   (also added to `edge_registry.sql` for fresh DBs).
2. **Restored original row** from git `961085c`:
   `ST_LIQUIDITY_SWEEP_RETEST_V1` = `v1`/`CANONICAL`/`BACKFILLED_SPEC`,
   created 2026-12-26T16:45, `spec_sha256=NULL`.
3. **Created distinct contract version:**
   `ST_LIQUIDITY_SWEEP_RETEST_CONTRACT_v1.0.0` =
   `FROZEN_CONTRACT`, `mq5_sha256='NO_EA_YET'` (no EA yet),
   `spec_sha256=26daffd5...`, parent = `ST_LIQUIDITY_SWEEP_RETEST_V1`,
   verdict `CANDIDATE` / `edge_verified=0`.

## 4. Verified state

```
ST_LIQUIDITY_SWEEP_RETEST_V1            v1        CANONICAL       BACKFILLED_SPEC   spec=NULL   created 16:45
ST_LIQUIDITY_SWEEP_RETEST_CONTRACT_v1.0.0  v1.0.0-contract  FROZEN_CONTRACT  mq5=NO_EA_YET  spec=26daffd5  created 20:27
runs: 719 · quarantine: 39 · eligible: 0
guard: 4/4 PASS
```

## 5. Separation established (per review)

- **Contract** (`..._CONTRACT_v1.0.0`) — frozen strategy rules, `spec_sha256`.
- **Implementation** (future EA) — will get its own version + `mq5_sha256`.
- **Strategy version** (`ST_LIQUIDITY_SWEEP_RETEST_V1`) — original backfilled
  record preserved.
- **Verification** — `edge_verdicts` CANDIDATE/0; a frozen contract is NOT a
  verified strategy.

## 6. Completion record

```
STATUS = PASS (repair complete)
BACKTEST_EXECUTED = NO
DATA_DOWNLOADED = NO
OOS_ACCESSED = NO
TRADING_ACTIONS = NONE
MAKER = Aung Myat
CHECKER = MetaTrader Assistant
CHECKER_INDEPENDENT = YES
```