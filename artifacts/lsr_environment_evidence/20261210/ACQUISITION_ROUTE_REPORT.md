# LSR v010 — bounded BTCUSD acquisition route

Date: 2026-12-10
Candidate: `LiquiditySweepReclaim_v010_RegimeON` — **CANDIDATE_UNVERIFIED** (unchanged)
Parent `PivotEmaRsiScalper` — **RETIRED_NOT_PROMOTED** (unchanged, no candidate
artefacts added to its manifest)

This record states what was **executed**, what was **refused**, and what remains
**unresolved**. No export, no tester job, no smoke run and no broker session has
occurred.

## 1. Answer to the routing question

There is **no native bounded export route**. MT5's Symbols dialog exposes only
Specification / Bars / Ticks with an availability panel and no export control;
`Chart > Save As` and the `Request`/`Export` APIs have no date bounds, so they
emit whole containers. Every existing native BTCUSD cache spans dates outside
the authorized population, so using them would violate the authorization.

**A broker-connected acquisition terminal is therefore required.** Bounded
export exists only through `CopyRates` / `CopyTicksRange`, which read the
server-side history cache and return zero rows in an unpopulated instance
(reported by the auditor as `EMPTY_FEED_NO_DATA_REPORTED`, never as coverage).

Acquisition is strictly separated from the tester:

| Role | Location | Network | Lifecycle |
| --- | --- | --- | --- |
| Acquisition | `D:\edge lab bybit\btcusd-acquisition-portable-01` | one manual demo login | destroyed after hashing |
| Offline tester | `D:\edge lab bybit\btcusd-pinned-offline-01` | none; import only | persistent |

## 2. Staged packages (integrity verified, never launched)

### Acquisition package
- root `D:\edge lab bybit\btcusd-acquisition-portable-01`
- manifest `package_manifest.json` sha256 `14cb39a621769594c020627a2e4f478e873e5e833fb7014b6ad92ad929f186c2`
- 9 pinned files; status `STAGED_NOT_LAUNCHED_BROKER_SESSION_REQUIRED`
- engine `terminal64.exe` sha256 `b647454e42cdb56fb750738f2f1497577e71cf9dd9593ac37f500048b688e67f` (build 5.0.0.6380)
- acquisition binary `LSR_BoundedAcquisition.ex5` sha256 `1f85f548a08f1ba8d1a886e4feb8a52023ac9d8e3c6a391c120f862c05110bdb`
- acquisition source sha256 `01f51610c496e0cc4509aa823389b08425059996436be4337928560cb3c23674`
- window map sha256 `4cfb163c7b89e34f61724f1c9bc60ab60a9d6d1e32b6a3b2d3ee85eea5972718`
- `--check` → `PACKAGE_INTEGRITY_PASS`, `runtime_started: false`, `broker_session: false`

### Offline tester package (inert)
- root `D:\edge lab bybit\btcusd-pinned-offline-01`
- manifest sha256 `c01582d3ae787e349c6017d77c4ce715587aecdeff94230166f50d8a8bcb34e6`
- 15 pinned files; status `STAGED_INERT_PINS_UNRESOLVED`
- `--check` → `PACKAGE_INTEGRITY_PASS`

Admission mode was attempted first and **refused**:

```
{"status": "REFUSED", "reason": "Pins are unresolved: LSR_V010_Pins.mqh still
holds sentinels or a false readiness flag. The EA would INIT_FAILED. Generate
pins from admitted evidence first; do not flip flags by hand."}
```

While verifying that refusal an exit-code defect was found and fixed: both
staging scripts returned a computed status from `main()` but the entry point
called `main()` without `SystemExit`, so refusals exited 0. Both now exit 1 on
refusal (regression test added).

## 3. Export bounds (authorized, end-exclusive, broker time)

Segments frozen in `authorized_acquisition_windows.json` (sha above), schema
`LSR_AUTHORIZED_ACQUISITION_WINDOWS_V1`, `clock_mapping_verified: false`,
`total_authorized_minutes_upper_bound: 982080`.

| Segment | Warm-up only | Inspected DEVELOPMENT |
| --- | --- | --- |
| Y2025 | 2024-11-01 → 2025-01-01 | 2025-01-01 → 2025-08-13 |
| Y2026 | 2025-11-01 → 2026-01-01 | 2026-01-01 → 2026-12-03 |

The acquisition script issues per-day `CopyRates` for M1 and `CopyTicksRange`
for ticks, ending one millisecond before the next daily boundary, preserving raw
broker time, tick sequence, flags and duplicate timestamps. No deduplication, no
interpolation, no UTC conversion.

## 4. Observed coverage and quality findings

**None yet.** No export has executed, so there is no coverage, no gap analysis,
no first/last record and no chronology to report. The auditor
(`src/ag_edgelab/diagnostics/lsr_acquisition.py`, CLI
`scripts/audit_lsr_acquisition.py`) is built and tested (**17 passing tests**,
including the end-exclusive boundary, warm-up classification, duplicate-tick
counting, crossed-quote rejection and UTC-label rejection) and sets
`evidence_admitted: false` unconditionally. Exit 2 means *structural pass, still
unadmitted*; exit 1 means fail-closed.

## 5. Verified versus unresolved environment facts

Verified (present-day, read-only observation, recorded in
`artifacts/lsr_environment_evidence/20261210/environment_evidence_observed.json`,
sha of candidate manifest `55a56dcb…b7a0`):
- digits 2, contract `1 BTC`, margin currency `BTC`, stops level 0, spread floating.

Unresolved and **not** assumed:
- broker clock — two independent reads showed ≈ UTC+2, but no fixed offset, DST
  rule or historical mapping is proven. Timestamps are never labelled UTC.
- tick size / point / tick value — digits 2 does **not** prove 0.01.
- commission, swap, spread-in-points and rollover — no dated contract found;
  present-day snapshots are recorded as such and are not historical authority.
- history availability and provenance of any freshly synchronized feed.

`scripts/audit_lsr_pinning_inputs.py --evidence-root artifacts/lsr_environment_evidence/20261210`
→ `missing_fields: 69`, `status: OBSERVATIONS_ONLY_REPLAY_BLOCKED`, exit 2.
Diagnostic output is not admission.

## 6. Build and isolation checks

- Candidate manifest sha256 `55a56dcba9ba64524631b20a0fc7e12ecd2528447c3819da50d21be4197b7a0` — unchanged this turn.
- EX5 sha256 `69e1d16ff7ff3d20acdf27cdb718e75d99857b662b3dae6ae73124ecc5740fbf` — unchanged, staged copy matches.
- `LSR_BoundedAcquisition.mq5` compiled 0 errors / 0 warnings. Note: EX5 is **not**
  byte-reproducible (three identical compiles produced three different hashes),
  so any rebuild invalidates the EX5 pin and must be re-recorded.
- MetaEditor headless compile **silently fails on paths containing spaces**
  (`D:\edge lab bybit\…` gave exit 0, no EX5, no log); compiles run from
  `C:\lsr_acq_build_01` / `C:\lsr_fixture_build_01`.
- Isolation: both packages are portable (`portable.txt`), carry no credentials,
  no server lists, no chart profiles, no market-data caches, no remote/cloud
  agents (`UseRemote=0`, `UseCloud=0`), ports distinguished (smoke 39302,
  fixture 39303). Integrity check rejects `terminal/Config`, `terminal/bases`,
  `terminal/MQL5/Files`, `terminal/Profiles/Charts`.
- Test suite: **65 passed** across `test_lsr_pinning.py`, `test_lsr_acquisition.py`,
  `test_lsr_pin_generation.py`, `test_lsr_acquisition_terminal.py`,
  `test_lsr_offline_tester.py`.
- The pin generator refuses the real unresolved template and writes nothing;
  `LSR_V010_Pins.mqh` still holds 26 sentinels with all three readiness flags false.

## 7. Execution status

| Action | Occurred |
| --- | --- |
| Bounded export | **No** |
| Broker session in acquisition terminal | **No** |
| Import into `BTCUSD_PINNED` | **No** |
| Pin regeneration | **No** — refused; evidence absent |
| Tester / smoke run | **No** |
| Full replay, optimization, OOS, holdout | **No** |
| Active terminal touched (settings/charts/account) | **No** |

A successful compile is not runtime verification, and no smoke pass would be
proof of edge.

## 8. Remaining blockers and next concrete action

Blockers, in dependency order:
1. No populated acquisition-instance history — requires one authenticated login.
2. No admitted clock mapping, specification authority or dated cost schedule.
3. No import into `BTCUSD_PINNED`, so no tester data.
4. `LSR_V010_Pins.mqh` unresolved → the EA will `INIT_FAILED` by design.
5. The three-net-loss halt guard has a compiled fixture
   (`LSR_LossHaltFixture.ex5` sha256 `5280f043…9d4f`, 11358 bytes) but has
   **never run**, so the guard is unverified.

Next concrete action — the single unavoidable manual step:

1. Launch `D:\edge lab bybit\btcusd-acquisition-portable-01\terminal\terminal64.exe`
   **with `/portable`**, by hand.
2. Log in **once** to VTMarkets-Demo. Enable nothing: no trading, no EA, no
   charts, no cloud/remote agents, no settings changes.
3. In the Navigator, run `LSR_BoundedAcquisition` with `InpSegment=0`, then again
   with `InpSegment=1`; each writes a fresh `LSRACQ_Y2025_01` / `LSRACQ_Y2026_01`
   folder under `MQL5\Files`. Do not edit or re-run into an existing folder.
4. Close the terminal. Move both folders to a new evidence folder, hash them,
   then delete the package's `MQL5\Files` and `bases` directories.

Everything after step 4 is automated: audit → evidence → pin generation →
import → admission → gated smoke. If any authority remains unobtainable, the
correct outcome is a documented blocked state, not a flag flip.

## Governance

`LiquiditySweepReclaim_v010_RegimeON` remains **CANDIDATE_UNVERIFIED**. Sweep
semantics, regime ON, partial exits disabled and the non-resetting three-loss
halt are untouched; no parameter, cost or date change was made; no edge claim is
implied by compilation, staging or pin verification.