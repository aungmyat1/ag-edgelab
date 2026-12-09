# LSR v010 — readiness report for isolated MT5 preparation (2026-12-10)

Status: **CANDIDATE_UNVERIFIED**, unchanged. No export, no smoke test, no tester job.
This report records work actually performed and the exact evidence paths.

## 1. Governance and conflict check

Read: `AGENTS.md`, `README.md`, `docs/ARCHITECTURE.md`,
`docs/AGENT_IMPLEMENTATION_GUIDE.md`, `docs/governance/BRANCHING_POLICY_V1.md`,
`config/governance/{candidate_ledger,data_authority_gap,friction_authority_gap,oos_access_log,canonical_subsystems,ticket_integration_contract}.json`,
and the five LSR preparation records named in the mission.

**No code/document conflict found.** The candidate remains `CANDIDATE_UNVERIFIED`,
the parent remains `RETIRED_NOT_PROMOTED`, sweep semantics / regime ON /
partials OFF / non-resetting three-loss halt are untouched, and no candidate
artifact was mixed into the retired parent's manifest.

The browser/internal "codex app-server: path not found" route was not used. The
available route was the local Computer Use engine plus read-only shell/file
inspection.

## 2. Actions actually performed

| # | Action | Result |
|---|---|---|
| 1 | Verified all 12 pinned candidate artifacts by SHA-256 | 12/12 match the manifest; `manifest.json` hashes to `55a56d…b7a0` |
| 2 | Verified EX5 + compile log | `69e1d1…4fbf`, log shows 0 errors / 0 warnings for both EA and export script |
| 3 | Verified export script pins | mq5 `cfca3c…27c9`, ex5 `e029c8…e495`, log `f89a26…0752` — all match `export_preparation.json` |
| 4 | Ran the pinned auditor test suite | `tests/test_lsr_pinning.py` — 22 passed |
| 5 | Inspected the running terminal read-only (Symbols dialog, Specification/Bars/Ticks tabs, Market Watch, clock) | Recorded; no settings, charts, accounts or orders touched |
| 6 | Hashed the four warm-up-aligned monthly BTCUSD tick containers | 4 hashes recorded (see §3) |
| 7 | Attempted a structural decode of a `.tkc` container | **Failed to decode with a fixed stride — abandoned** |
| 8 | Wrote two new evidence records | See §4 |
| 9 | Re-ran `scripts/audit_lsr_pinning_inputs.py` on the new evidence root | 69 unresolved fields, exit 2, status `OBSERVATIONS_ONLY_REPLAY_BLOCKED` |

Terminal reads only. Zero writes to any MetaQuotes directory, zero order calls,
zero account switches, active terminal left running.

## 3. Export route: what exists, and why nothing was exported

**Bounded export exists only as the script.** `LSR_BoundedHistoryExport.mq5`
supports exactly what the mission needs — per-day `CopyRates`/`CopyTicksRange`,
exclusive end boundaries (`to-1`, `to*1000-1`), raw broker timestamps, all tick
fields including flags, no dedup/interpolation. It refuses to run here.

Its guards, all of which are currently unsatisfied:

- `TERMINAL_DATA_PATH` must equal the declared isolated path → no such path exists.
- Must not equal the active `9BB124B7…` directory → it does.
- `TERMINAL_CONNECTED` must be false → the terminal is connected.
- `TERMINAL_TRADE_ALLOWED` must be false → trading is enabled.
- `MQL_TESTER` must be false → satisfied, but moot.

**The GUI route cannot bound by date.** Per primary documentation
([Market Watch / downloading price history](https://www.metatrader5.com/en/terminal/help/trading/market_watch)),
`Request` downloads *all available* data and `Export` writes the downloaded set;
there are no start/end pickers. The observed Symbols dialog showed only
Specification / Bars / Ticks with an availability panel. Market Watch `Export`
writes the live quote snapshot, and `File > Save As` requires a chart.

So the only GUI path produces whole monthly/annual containers. Every BTCUSD
container in scope is out of range:

- `2024.hcc`, `2025.hcc`, `2026.hcc` — entire calendar years; e.g. 2025 dev ends
  2025-08-13, 2026 dev ends 2026-12-03.
- Warm-up tick months `202411.tkc` `a436c0cc…c01e6`, `202412.tkc` `ac075e1f…4c668`,
  `202511.tkc` `2f5ba913…4c95`, `202512.tkc` `267d0dbc…9061`. These align with
  the warm-up windows and are the closest legal fit, but they are monthly caches
  whose contents have not been parsed, so strike them as *located, not admitted*.

Consequently: **no export was run.** Truncating a container post hoc would mean
copying out-of-scope dates, which the mission forbids.

**Disclosed limitation:** the candidate feed for `CopyTicksRange`/`CopyRates` is
whatever the connected terminal's server holds, i.e. a synchronized feed.
Any future export therefore stays unadmitted until provenance is verified.

## 4. New evidence records (content-addressed)

| Path | SHA-256 |
|---|---|
| [native_export_route_inspection.json](artifacts/lsr_export_intake/20261210/native_export_route_inspection.json) | `41a1529764d4916461a3f737719552dfb7e2a8f5ecae28eec245a8600c65d2fe` |
| [environment_evidence_observed.json](artifacts/lsr_environment_evidence/20261210/environment_evidence_observed.json) | `43f91564a10cd1e4df91573761b19891900cc209c36e2e10d609d71d06030413` |
| [input_audit.json](artifacts/lsr_pinning_input_audit/20261210T203700Z/input_audit.json) | `915dc6a0c3fcf5e47eeaa514f2850430052c3519f2621266a6524b05c214dc10` |

No existing record was modified; `export_preparation.json`, `reuse_audit.json`,
the manifest and all candidate artifacts keep their original hashes.

## 5. Export bounds, coverage and quality findings

Requested bounds (broker time, start inclusive / end exclusive): unchanged from
the mission. **Observed coverage: none** — no export exists, so there is no first
record, last record, duplicate count, gap count or tick coverage to report. The
auditor confirms this: `missing_fields = 69`, `data = {}`, `coverage = null`,
`evidence_admitted = false`, `pin_generation_allowed = false`, `smoke_allowed = false`.

Quality findings that *are* established:

- The `.tkc` container format could not be decoded reproducibly (section
  `container_format_decode_attempt`), so cache mining cannot substitute for an
  export. An epoch-seconds value `1733011216` and length `323063` appear near
  offset 232, but no stride yields monotonic times.
- The auditor refuses flag-bearing native headers and requires an explicit clock
  mapping, so a raw MT5 CSV is *not* directly auditable — a separately hashed
  normalization step with retained raw lineage is needed.

## 6. Verified vs unresolved environment facts

**Verified (present-day, observation only):** MT5 build `5.0.0.6380`
(`b647454e…e67f`); broker clock is **not** UTC — two reads showed ≈ +2 h against
UTC; BTCUSD shows digits 2, contract size `1 BTC`, spread `floating`, stops level
0, margin currency `BTC`; annual bar containers and monthly tick containers exist
as listed in §3; the active account is 1144985 with 42.45 USD balance.

**Deliberately NOT treated as fact:** tick size, tick value, point, volume limits,
margin rates, sessions, commission, swap, rollover clock, historical DST. Digits
`2` does not prove tick size `0.01`; the observed `0.00` commission is an
accumulated account figure, not a dated schedule; a `floating` label is not a
spread distribution.

**Unresolved:** the dated historical contract, dated cost schedule, historical
clock/DST/session contract, and the bounded M1/tick exports themselves.

## 7. Build and isolation checks

- Candidate source `b9978a…ceea`, SET `600f34…0554`, diff `5d07fc…e740`, EX5
  `69e1d1…4fbf` — all match the manifest. The "0 errors, 0 warnings" claim is a
  *compile* result only; nothing was executed.
- Portable isolation: **not established.** Every discovered terminal folder is a
  non-portable roaming profile; the two portable instances are P143/P148 build
  workspaces with no BTCUSD data. `starts_p148_isolated_tester.py`-staged package
  `p148-isolated-tester/stage-20261209-01` is hash-intact but still
  `STAGED_NOT_STARTED_BLOCKED`. It also carries the *parent* EA, so it cannot
  host this candidate without a new package.
- Live credentials are reachable from the only data-bearing terminal — a hard
  reason the smoke test cannot run there.

## 8. Execution ledger

| Item | Occurred? |
|---|---|
| Export | **No** |
| Tester job | **No** |
| Smoke test | **No** |
| MT5 launched or configured by me | **No** (inspected the already-running terminal read-only) |
| MT5 stopped | **No** |
| Account switched / chart attached / order sent | **No** |

The two-loss/three-loss halt guard, rejected-order accounting, net-P&L
reconciliation, fail-closed missing-data handling and real-tick fallback are all
**unverified** — a smoke that does not actually produce three consecutive net
losses cannot verify that guard.

## 9. Remaining blockers and next concrete action

Blockers, in dependency order:

1. A portable, offline, credential-free terminal instance (data-bearing) exists
   nowhere yet.
2. Bounded M1 + tick exports for both authorized windows cannot be produced
   without (1).
3. Dated symbol contract, commission, swap, rollover and spread authority are
   missing.
4. Historical clock/DST/session contract is missing.
5. `LSR_V010_Pins.mqh` still holds 65 unresolved inputs / -1 sentinels, so the EA
   will `INIT_FAILED` by design.

**Next concrete action — the single missing manual step.** Create one portable
instance and run the already-compiled exporter inside it. The exporter's own
guards then hold: no connection, no trading, no tester, fresh folder.

```text
1. Copy terminal64.exe + MetaEditor64.exe into a NEW folder outside the repo,
   e.g. D:\edge lab bybit\btcusd-pinned-portable\
2. Create D:\edge lab bybit\btcusd-pinned-portable\portable.txt (empty file).
3. Copy the pinned script:
   D:\edge lab bybit\lsr-v010-build\history-export-20261210-01\MQL5\Scripts\
     LSR_BoundedHistoryExport.mq5 (+ .ex5, sha256 e029c870…e495)
   to <portable>\MQL5\Scripts\.
4. Launch:  terminal64.exe /portable
   Do NOT log in. Verify the Navigator shows no accounts and Algo Trading is off.
5. Run the script from the Navigator twice with a fresh folder each time:
     InpIsolatedDataPath = <portable>\   (must equal TERMINAL_DATA_PATH exactly)
     InpWindow = 0   ->  output folder  LSRWU2025_01
     InpWindow = 1   ->  output folder  LSRWU2026_01
6. Report the printed [LSR_EXPORT] line and the requests.csv FINAL row.
```

Caveat to disclose before step 6: `CopyRates`/`CopyTicksRange` still need
*some* broker feed. If the portable instance is not logged in, the requests
return zero rows and `requests.csv` records `REQUEST_OK_NOT_COVERAGE_PROOF` per
day with `nb=0`/`nt=0`. That is an honest "no data" result, not a coverage proof,
and it must be reported as such rather than treated as a bounded export.

If a logged-in feed is unavoidable, that limitation must be disclosed and the
resulting bytes held unadmitted until provenance and the clock mapping are
independently verified.

## 10. Governance state (unchanged)

- `LiquiditySweepReclaim_v010_RegimeON` — `CANDIDATE_UNVERIFIED`, `edge_status=UNVERIFIED`.
- PivotEmaRsiScalper parent — `RETIRED_NOT_PROMOTED`.
- No parameter, rule, mode or flag change. No promotion. No edge claim.
- No readiness flag flipped true; `external_preflight_passed`, `smoke_test_passed`
  and `promotion_allowed` remain false.
- No sealed holdout or unseen window touched. The inspected 2025/2026 windows keep
  `DEVELOPMENT_ALREADY_INSPECTED`.
- A successful smoke would be an engineering event only; it would not establish edge.