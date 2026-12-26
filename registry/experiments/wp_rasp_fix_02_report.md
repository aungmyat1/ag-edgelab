# WP-RASP-FIX-02A — Rework Report

**Status:** COMPLETE — rework addressing independent review findings
**Date:** 2026-12-26
**Branch:** `chore/mt5-research-artifacts`
**Commit:** `a356ae9` (base) → rework commit (this report)
**Maker:** Aung Myat · **Checker:** MetaTrader Assistant (independent)

---

## 1. Independent review findings → dispositions

| # | Finding | Priority | Disposition |
|---|---|---|---|
| 1 | Invalid SQL join order (`vd.dataset_id` referenced before `verified_dataset vd` join) | P0 | **False positive (documented).** SQLite resolves CTE references regardless of textual order; verified empirically — the committed view queries successfully (0 rows on empty data). Added `test_committed_view_queries_after_migration` that executes the actual committed migration then QUERIES the view (not just existence). |
| 2 | Backup via `shutil.copy2` not WAL-safe | P1 | **Fixed.** `backup_db` now uses SQLite `Connection.backup()` (online backup API) — consistent under WAL/concurrent writers. Tested in WAL mode. |
| 3 | Recovery copies backup over open connection | P1 | **Fixed.** `_restore_from_backup` uses `Connection.backup()` after closing the target connection; tested with injected failure in WAL mode. |
| 4 | `verified_dataset` can return multiple datasets per version | P1 | **Fixed.** CTE now deterministic: OOS run only, `ORDER BY ingested_at_mmt DESC LIMIT 1`; view exposes `evidence_dataset_id`. Tested with two OOS datasets → exactly one row, most recent wins. |
| 5 | `_split_statements` not a general SQL parser | P2 | **Accepted (documented).** Comments stripped before splitting; semicolons inside literals would break it. Migration scripts are controlled (single approved entry point); noted as a future hardening item. |
| 6 | Missing review artifact `wp_rasp_fix_02_report.md` | P2 | **Fixed.** This report. |

## 2. Changes in this rework

- `registry/migrate_rasp.py`:
  - `backup_db` → `Connection.backup()` (WAL-safe consistent backup)
  - `_restore_from_backup` → `Connection.backup()` after closing target conn
  - `_split_statements` strips comments BEFORE splitting (prevents `;` in comments fragmenting statements)
- `registry/migrate_rasp_schema.sql`:
  - `verified_dataset` CTE: OOS-only, `ORDER BY ingested_at_mmt DESC LIMIT 1` (deterministic single dataset)
  - View SELECT exposes `evidence_dataset_id`
- `registry/tests/test_rasp_fix.py`:
  - `test_committed_view_queries_after_migration` — executes committed migration + queries view
  - `test_backup_consistent_in_wal_mode` — backup valid in WAL
  - `test_recovery_restores_after_failure_wal` — injected failure in WAL restores functional state
  - `test_verified_dataset_deterministic` — two OOS datasets → one deterministic row
  - Rollback tests compare functional state (tables) not bytes (SQLite backup rewrites file layout)

## 3. Test results

```
46 passed in 12.36s
```

Coverage: migration atomicity (rollback + backup + WAL), future-timestamp blocking,
stale-health blocking, cross-dataset isolation, deterministic dataset authority,
authoritative verdict flag, source-DB immutability, quarantine exclusion.

## 4. Migration evidence (live DB)

- Guarded atomic migration applied via `migrate_rasp.py`
- Backup created via `Connection.backup()` (WAL-safe), removed after success
- **719 backtest runs preserved** · **39 QUARANTINE verdicts preserved**
- `v_rasp_eligible_candidates` queries cleanly (0 rows — no eligible candidates, correct)
- `v_eligible_for_demo` = 0 (hard floor intact)

## 5. Unresolved / future hardening

- `_split_statements` remains a simple splitter; future scripts with semicolons in
  literals need a real SQL parser (P2, accepted).
- Branch `chore/mt5-research-artifacts` is not protected; no GitHub Actions push
  workflow exists — CI is a future hardening item.
- The BTC data-authority gap (WP-F13-DATA) remains the primary blocker for a
  credible BTC backtest; this rework does not change that.

## 6. Completion record

```
STATUS = PASS (rework complete; independent review pending)
BASE_SHA = a356ae9537fe0b028c5ab9663fe65ce69c291a58
BACKTEST_EXECUTED = NO
DATA_DOWNLOADED = NO
OOS_ACCESSED = NO
TRADING_ACTIONS = NONE
EXECUTION_CAPABILITY_ADDED = NO
MAKER = Aung Myat
CHECKER = MetaTrader Assistant
CHECKER_INDEPENDENT = YES
```