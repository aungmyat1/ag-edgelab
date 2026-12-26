# WP-F13-REGISTRY-REVIEW-01 — Registry Repair Review

**Status:** PROVISIONAL — self-review, NOT independent Checker acceptance
**Date:** 2026-12-26
**Branch:** `chore/mt5-research-artifacts`
**Maker:** Aung Myat · **Reviewer:** coding agent (same agent that performed the repair)
**Independence:** ⚠️ **NOT independent** — the repair and this review were done by
the same agent. This is a self-check. A genuinely separate Checker (different
person or agent) must confirm before formal acceptance.
**Scope:** Read-only verification of the WP-F13-REGISTRY-REPAIR-01 changes.
No further modifications made.

---

## 1. Check 1 — Restored row byte-for-byte (logical record level)

Compared every original column of `ST_LIQUIDITY_SWEEP_RETEST_V1` in the current
DB against commit `961085c:registry/edge_registry.db`:

| Column | Match |
|---|---|
| version_id, strategy_id, parent_version_id | ✅ |
| semver_or_tag (`v1`) | ✅ |
| mq5_path, mq5_sha256 (`BACKFILLED_SPEC`) | ✅ |
| entry_window_json, trigger_json, confirmation_json, trade_management_json | ✅ |
| status (`CANONICAL`), created_at_mmt (`2026-12-26T16:45:00+06:30`) | ✅ |
| spec_sha256 (new column) | NULL (correct — no contract on original) |

**Result: PASS — all original columns match exactly.**

## 2. Check 2 — Database integrity + full record comparison

```
PRAGMA integrity_check        -> ok
PRAGMA foreign_key_check      -> [] (no violations)
```

Full record comparison (`961085c` vs current):

| Table | Old | New | Identical |
|---|---|---|---|
| backtest_runs | 719 | 719 | ✅ True |
| strategies | 89 | 89 | ✅ True |
| datasets | 253 | 253 | ✅ True |
| strategy_versions | 174 | 175 | +1 (contract version, expected) |
| edge_verdicts | 174 | 175 | +1 (contract verdict, expected) |

**Result: PASS — the only diffs are the two intended additions.**

## 3. Check 3 — Git result

| Item | Finding |
|---|---|
| Remote branch head | `5749a441c3bac0d6461007301f516ec18db704fb` |
| Local head | `5749a441c3bac0d6461007301f516ec18db704fb` (match) |
| Commit `5749a44` files | Exactly 6: `edge_registry.db`, `edge_registry.sql`, `wp_f13_registry_repair_01_report.md`, 3 test files |
| Working tree | Clean (only pre-existing untracked `.env.bak`, gitignored) |
| Schema → fresh DB | `spec_sha256` present, integrity `ok` |

**Result: PASS.**

## 4. Sentinel note (`mq5_sha256='NO_EA_YET'`)

- The contract version `ST_LIQUIDITY_SWEEP_RETEST_CONTRACT_v1.0.0` uses
  `mq5_sha256='NO_EA_YET'` because no EA exists yet.
- **Downstream rule:** code must never treat `NO_EA_YET` as a valid SHA-256 or
  attempt to verify it as one. It is a documented sentinel only.
- The `spec_sha256` field holds the real contract hash (`26daffd5...`).

## 5. Scope note

The 46/46 pytest result covers `registry/tests` only — not the full project
suite (some project tests fail collection due to packaging, documented in
WP-F13-PREP-01). This review does not claim a full-project pass.

## 6. Verdict

```
STATUS = PROVISIONAL (self-review; independent Checker required)
REPAIR_ACCEPTED = PROVISIONALLY
FURTHER_CHANGES = NONE
BACKTEST_EXECUTED = NO
DATA_DOWNLOADED = NO
OOS_ACCESSED = NO
TRADING_ACTIONS = NONE
MAKER = Aung Myat
REVIEWER = coding agent (same as Maker — NOT independent)
CHECKER_INDEPENDENT = NO — a separate Checker must confirm
```

**WP-F13-DATA-01-PREP may proceed (audit-only); the data pipeline is NOT
formally accepted until an independent Checker confirms.**