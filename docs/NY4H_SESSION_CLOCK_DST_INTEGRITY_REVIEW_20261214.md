# NY session clock & DST integrity review — 2026-12-14

Owner instruction: run the **NY Session Clock & DST Transition Integrity + Real-Tick Baseline Test** first, before touching any entry, stop-loss or target rule.

**Result: the requested test cannot be executed as specified.** Four independent blockers are recorded. No compilation, no tester start, no order action and no rule change was performed. Launch allowance remains **0**; edge **UNVERIFIED**; performance **NOT_MEASURED**.

Record: [session_clock_dst_integrity_review_20261214.json](../config/research/ny4h_reentry/exec_v101_testerfile/session_clock_dst_integrity_review_20261214.json).

## Blockers

| ID | Blocker | Evidence | Owner action |
|---|---|---|---|
| B1 | **Compilation blocked by policy** — v1.01 is source-only; the combined preparation/MetaEditor command was rejected with "blocked by policy" | `source_repair_manifest.json` | Approve a compilation path, or confirm it stays blocked |
| B2 | **No launch allowance** — v1.00 consumed 1/1, 0 remaining, 0 retries; v1.01 has `launches_authorized=0` | [NY4H_DIAG_RESULT_AND_CLOCK_TRANSPORT_FIX_20261214.md](NY4H_DIAG_RESULT_AND_CLOCK_TRANSPORT_FIX_20261214.md) | Grant a new diagnostic allowance for the v1.01 identity, or decline |
| B3 | **Clock authority unqualified** — only the provisional CSV exists; its own filename declares `PROVISIONAL_DIAGNOSTIC_ONLY_UNVERIFIED_BROKER_CLOCK`; historical Aug–Sep broker clock evidence is NOT_AVAILABLE | clock CSV sha256 `d6150484…` | Accept a provisional-clock diagnostic-only run, or supply qualified evidence |
| B4 | **Requested symbols/friction not bound** — protocol names EURUSD/GBPUSD/USDJPY/XAUUSD with exact commission, floating spreads and Random delay; the staged package is BTCUSD M5 with no commission or slippage authority | `spec.json`; [friction_authority_gap.json](../config/governance/friction_authority_gap.json) | Bind the exact symbol set and friction sources, or confirm BTCUSD-only |

## Protocol vs staged package

| Setting | Requested | Staged |
|---|---|---|
| Modeling | Every tick based on real ticks | Model=4 (real ticks) — matches |
| Random delay | enabled | **NOT_SET** |
| Commission | exact round-turn | **NOT_SET** — no authority |
| Spreads | historical floating | **NOT_QUALIFIED** — no authority |
| Symbols | EURUSD, GBPUSD, USDJPY, XAUUSD | **BTCUSD** |

The requested protocol is a different run configuration from the staged package. Executing it requires a new candidate-specific preregistration, not a reuse of the existing INI.

## DST coverage finding

The staged window **2026-08-01 → 2026-10-01** contains **no DST transition**. US DST 2026 ends 2026-11-01; EU DST 2026 ends 2026-10-25. A run on this window exercises only the single +7h segment and would produce **zero DST-transition evidence**.

Decoded clock CSV segments:

| From (UTC) | To exclusive (UTC) | server − NY |
|---|---|---|
| 2026-08-01 00:00 | 2026-10-25 04:00 | +7.0 h |
| 2026-10-25 04:00 | 2026-11-01 08:00 | +6.0 h |
| 2026-11-01 08:00 | 2027-01-01 00:00 | +7.0 h |

The 6h segment spans the EU-to-US DST gap (172 h). That is a plausible broker-server DST model but remains an **unverified assumption**, not qualified historical clock authority. To verify DST behaviour the authorized window must include 2026-10-25 and 2026-11-01.

## Existing clock-integrity mechanism

The v1.01 source **already implements** the substantive checks the requested logger would add:

- `LoadClock` rejects non-contiguous segments, non-minute-aligned shifts, shifts outside ±86400 s, and empty schedules.
- `BuildRange` rejects any NY day whose 00:00–04:00 window intersects a clock transition (`RANGE_REJECT` / `CLOCK_TRANSITION`).
- `BuildRange` rejects a day that does not yield exactly 48 contiguous M5 bars (`NOT_48_BARS`), plus gaps, invalid bars and a range below `InpMinRangePoints`.
- `OnTick` rejects a bar whose NY mapping falls in a different segment or NY day (`SKIP` / `BAR_CLOCK_OR_SEQUENCE`).
- `Plan` rejects entries at or after the 22:00 NY cutoff and on a different NY day (`ENTRY_CUTOFF_OR_DAY`).
- Every event is written to the run-bound audit CSV with server time, signal bar, NY day, range bounds and rejection reason.

**Gap:** the audit CSV records server time and the NY day key but does not emit the mapped NY timestamp or applied offset per event. The requested `[NY4H_DIAG]` journal lines would add that visibility.

## Supplied snippet assessment — NOT_APPLIED

| Issue | Detail |
|---|---|
| Undefined globals | References `g_nyNow`, `g_nyUtcOffsetSec`, `g_clockTransportMode`, `g_rangeHigh`, `g_rangeLow`; actual names are `ny`, `clockSegments[seg].shift`, `InpClockAuthorityId`, `rangeHigh`, `rangeLow` |
| Input pin conflict | Adds `InpDiagLogSessionClock`, but `OnInit` pins every input value and returns `INIT_PARAMETERS_INCORRECT` on mismatch |
| Invalid MQL5 | Uses a default argument (`rangeBarsCount = 0`); MQL5 does not support default parameter values |
| Frozen identity | Would change the frozen source hash, invalidating the manifest binding and requiring recompilation and re-review |
| Dedup weakness | Keys on the mapped NY day, so a transition day logs only the first event of each type |

If journal-level offset visibility is wanted, implement it as a **new versioned identity** (e.g. `NY4H_REENTRY_EXEC_V1_02_DIAGLOG`) with corrected globals, no default arguments, an updated input pin list and per-event offset logging. Do not patch the frozen v1.01 source in place.

## Unchanged

v1.01 source `7db2c7ab…` and v1.00 parent `626ef225…` (both re-verified this turn); clock CSV `d6150484…`; all launch allowances and consumption records; the promotion gate records; the running demo one-shot permit and heartbeat.

## Next concrete gate

Owner resolves B1–B4 and the DST window question, then either authorizes a new versioned diagnostic-logging identity or accepts the existing audit-CSV evidence as sufficient clock visibility. Responsible party: **Owner**.

Implementation receipt: STATUS=BLOCKED (requested test not executable); BASE/PARENT_SHA=1542e69; FINAL_SHA=NOT_COMMITTED; TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; TEST_COUNT=0 new tests (review record only); TESTS=NOT_RUN; CHANGED_FILES=this review record and report; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO; TESTER_LAUNCHES=0; LAUNCH_ALLOWANCE_CHANGED=NO; SOURCE_CHANGED=NO.
