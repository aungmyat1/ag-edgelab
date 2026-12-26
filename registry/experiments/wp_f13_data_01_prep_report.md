# WP-F13-DATA-01-PREP — BTCUSD Data Authority Preparation (Audit-Only)

**Status:** COMPLETE (audit-only; no data download, no backtest, no repo mutation)
**Date:** 2026-12-26
**Branch:** `chore/mt5-research-artifacts`
**Maker:** Aung Myat · **Independent Checker:** [PENDING — separate person/agent required]
**Scope:** Read governance, inspect data adapters + tester history, produce an
acquisition and validation plan. No download, no OOS/holdout access, no
backtest, no repository mutation.

---

## 1. Governance read (per AGENTS.md)

- Funnel Lab may not access sealed holdouts or issue `EDGE_VERIFIED`.
- Edge Validator may not optimize or change strategy rules.
- The `no broker/live execution` invariant must be preserved.
- If code and docs disagree, stop and report.

## 2. Existing data adapters (inventory)

| Adapter | Source | Crypto? | Status |
|---|---|---|---|
| `fx_histdata.py` / `_2017` / `_multiyear` | HistData FX | No | FX authority (2017 pinned) |
| `dukascopy_tick.py` | Dukascopy | No | FX tick authority |
| `authority/schema.py` | — | — | Canonical bar schema (UTC bar-open, SHA-256 = identity) |
| `authority/partition.py` | — | — | DEVELOPMENT/WF/OOS/SEALED_HOLDOUT fail-closed registry |
| **MT5/crypto adapter** | — | — | **DOES NOT EXIST — must be built** |

**Key gap:** no MT5 broker-history adapter exists. The canonical schema
(`EDGELAB_CANONICAL_BAR_V1`) and partition registry are reusable, but a new
adapter must export MT5 history → canonical bars with provenance.

## 3. Tester-side history depth (verified — answers the key question)

| Timeframe | Chart (terminal) | **Tester cache** |
|---|---|---|
| M5 | ~7 days | **2024-02-20 → 2026-12-26 (~2.8 years, 357 windows)** |
| H1 | ~3 months | (present in tester windows) |
| D1 | ~3 days | (present) |

**Finding:** the Strategy Tester has ~2.8 years of BTCUSD M5 history — sufficient
for a meaningful DEVELOPMENT window. The chart's shallow history is NOT the
tester's history. This must be confirmed by an actual tester run (separate
authorization) but the cache evidence is strong.

## 4. Data authority requirements (from `authority/schema.py` + `data_authority_gap.json`)

The MT5 adapter must satisfy:
1. **Provenance:** broker (VT Markets), symbol (BTCUSD), timeframe, date range,
   retrieval method, retrieval time, raw file hashes.
2. **Canonical schema:** UTC bar-open, fixed-point prices, SHA-256 = dataset
   identity, absent fields explicit (never zero/synthesized).
3. **Quality:** missing-bar detection, duplicate-timestamp rejection, invalid
   OHLC checks, incomplete-HTF-candle handling.
4. **Time convention:** freeze UTC bar-open/bar-close + broker-server-time
   conversion rule.
5. **Costs:** historical spread model (not one live snapshot), commission,
   slippage, swap/financing.
6. **Partitions:** DEVELOPMENT / OOS / SEALED_HOLDOUT defined BEFORE evaluation;
   fail-closed reads.

## 5. Acquisition & validation plan (for the authorized DATA-01 mission)

### Step 1 — Export MT5 history
- Use MT5 terminal history export (or a read-only script) to dump BTCUSD
  M5/H1/H4 bars for the target window.
- Record: broker, symbol, TF, date range, export method, export time.

### Step 2 — Hash + manifest
- SHA-256 every raw export file BEFORE derivation.
- Build an immutable dataset manifest (broker, symbol, TF, range, hashes,
  retrieval metadata) — the `datasets` table in `edge_registry.db`.

### Step 3 — Canonical conversion
- Convert to `EDGELAB_CANONICAL_BAR_V1` (UTC bar-open, fixed-point).
- Derived dataset SHA-256 = dataset identity.

### Step 4 — Quality gates
- Missing bars: expected vs actual count per TF; gaps dated/classified.
- Duplicates: timestamp-keyed, count must be 0 or resolved deterministically.
- Invalid OHLC: high ≥ max(open,close), low ≤ min(open,close).
- Incomplete HTF candles: frozen bucket rule (e.g. ≥13/15 M1 minutes).

### Step 5 — Time convention
- Freeze broker-server-time → UTC conversion (VT Markets server offset).
- Record bar-open vs bar-close semantics.

### Step 6 — Cost authority
- Historical spread: sample from exported bars (spread column if present) or
  a defensible model; NOT one live snapshot.
- Commission, slippage, swap: from VT Markets spec + tester model.

### Step 7 — Partitions
- Define DEVELOPMENT / OOS / SEALED_HOLDOUT windows BEFORE any evaluation.
- Register in `partition.py` + `oos_access_log.json`.
- OOS readable once per candidate; holdout never readable.

## 6. Blockers / dependencies

| Item | Status |
|---|---|
| MT5 history adapter | BLOCKED — must be built (WP-F13-DATA-01) |
| Tester M5 depth | ✅ Evidence: ~2.8 years (needs tester-run confirmation) |
| Cost authority | BLOCKED — needs historical spread model |
| UTC conversion rule | PENDING — needs broker server offset |
| Partitions | PENDING — must be defined before evaluation |
| Independent Checker | PENDING — separate person/agent required |

## 7. Completion record

```
STATUS = PLAN_READY (audit-only)
DATA_DOWNLOADED = NO
BACKTEST_EXECUTED = NO
OOS_ACCESSED = NO
SEALED_HOLDOUT_ACCESSED = NO
REPOSITORY_MUTATED = NO
TRADING_ACTIONS = NONE
MAKER = Aung Myat
CHECKER = PENDING (independent reviewer required)
```

**Next:** owner authorization to execute WP-F13-DATA-01 (build MT5 adapter,
export + hash history, quality gates, cost model, partitions). No backtest
until the data authority passes independent review.