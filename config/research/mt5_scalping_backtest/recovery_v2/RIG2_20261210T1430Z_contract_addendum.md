# Addendum to the proposed run contract — for a repository-access agent

- addendum_id: `RIG2_20261210T1430Z`
- extends: `evidence/RIG_PREP_20261210T2047Z_proposed_run_contract.json`
  (SHA-256 `d57c8ef3b7df4372eaf5ab0cc1878ac316123cbf66b0fb63c8cda1f5493a95d9`)
- status: **PROPOSED_NOT_COMMITTED_NOT_AUTHORITATIVE**
- canonical commit: **NOT MADE**. The snapshot is not a Git checkout, its ledgers are not writable
  authority, and no repository access exists from the executing session.
- edge_status: **UNVERIFIED**

This file records what changed between the staged-package state and the state after the runtime and
build probes, so that a coding agent with repository access can commit an accurate contract.

## 1. Build identities — new, must be recorded (do not replace the pinned binaries)

The pinned EX5 files were **not** overwritten. The recompiled artefacts live under
`portable-terminal/MQL5/Experts/_build_provenance/` and are additional build identities.

| arm | role | sha256 | bytes |
|---|---|---|---|
| v1.432 | pinned (staged, run candidate binary) | `71a6762391a849d3f65fa32dfd9f507642a104068a699a36175e1fcbd5e35bbc` | 76594 |
| v1.432 | rebuilt, packaged MetaEditor 5.0.0.6380, cpu `X64 Regular` | `0f14df2e46b596761dc36c64be9162d19358006c9b5bdfbd32e4dfb3bdeb79a8` | 79758 |
| v1.432 | rebuilt, workspace compiler, cpu `AVX2 + FMA3` | `cc9295f5768a487049bd16b131fd6da48d51bf670d7a0186663fe3fe43117b54` | 76610 |
| v1.483 | pinned (staged, run candidate binary) | `91ac36e66a4e36c67e660af392d25c1ab28ec9b9fbbb508bbfd385734677f1be` | 84440 |
| v1.483 | rebuilt, packaged MetaEditor 5.0.0.6380, cpu `X64 Regular` | `7042d688380afb9ac70ab2cd1090586d3f8d614bca9b247d5658b6020d3987d2` | 87532 |
| v1.483 | rebuilt, workspace compiler, cpu `AVX2 + FMA3` | `171daa59788ac16ba90ccf4056a88d4c0f0bdfeb68ff996787a49f2335f9214c` | 84506 |

Source identities unchanged and re-verified after all probes:

- v1.432 `.mq5` `3f932b23328ca2546c90b1fedfad01143274ef78fdb8e3d84ba20ff57d25d4ef` (66,371 B)
- v1.483 `.mq5` `750e911604a9c8ec8b5b1f56ec8bae23cdeef5b78e79aed200b24e9006453b6a` (81,648 B)

Both sources compile with **0 errors, 0 warnings** under the packaged compiler. Neither target
reproduces the pinned EX5 bytes, so the contract must keep
`source_to_binary_build_parity: UNVERIFIED_CURRENT_FILE_IDENTITIES_ONLY` rather than claim parity.
If the run is ever executed against the pinned binaries, the contract must state that the executed
binary is identity-verified but not source-reproducible.

## 2. Include dependency identity — now verified, safe to assert

All seven resolved include files are byte-identical between the live `MQL5/Include` tree and the
packaged copy (`include_and_rebuild_identity.txt`). This removes the include-resolution confounder
from any later build-parity work.

## 3. Symbol and clock — what may and may not be asserted

From `RIG2_20261210T1430Z_symbol_clock_evidence.txt`, observed once at `2026-12-10T14:23:51Z`:

- BTCUSD `point=0.01`, `digits=2`, `contract_size=1.0`, `calculation_mode="forex without leverage"`
- `volume_min=0.01`, `volume_max=100`, `volume_step=0.01`
- `trade_stops_level=0`, `trade_freeze_level=0`
- `swap_mode=5`, `swap_long=-20.00`, `swap_short=0.00`, `swap_rollover3day=5`
- `tick_size=0.0` and `tick_value=0.0` → **not defined at symbol level**
- broker offset at that instant: `+2h`; local DST inactive

**Must not be asserted:** that `+2h` applied across `2026.01.01–2026.09.30`; that
`InpBrokerUtcOffsetHours=2` / `InpBrokerDstAuto=true` were correct; any session-hours table; any
dated commission or spread model.

## 4. Resolutions still required before any launch

| placeholder / requirement | needed evidence | state |
|---|---|---|
| `__REQUIRED_ADMITTED_ISOLATED_SYMBOL__` | a dated symbol contract bound inside the isolated runtime, including tick size/value and margin rules | **UNRESOLVED** |
| `__REQUIRED_REVIEWED_EXECUTION_DELAY_SETTING__` | a reviewed execution-delay policy (zero latency explicitly forbidden) | **UNRESOLVED** |
| `__REQUIRED_UNIQUE_ISOLATED_AGENT_PORT__` | a reserved local agent port that provably does not collide with the live terminal's `127.0.0.1:22346` | **UNRESOLVED** |
| `__REQUIRED_UNIQUE_RUN_ID__` | a committed, immutable run id from the canonical contract | **UNRESOLVED** |
| admitted real-tick history + warm-up | a bid/ask real-tick population in a permitted root, with source/hash/clock/gap/ordering/import records | **UNRESOLVED — primary blocker** |
| commission / fee model | dated fee schedule for this broker's BTCUSD CFD | **UNRESOLVED** |
| DST rule across the window | broker holiday/DST table for 2026 | **UNRESOLVED** |
| canonical commit | this contract and the addendum committed in the original repository | **UNRESOLVED** |

## 5. Runtime state to record

- The packaged portable terminal **was** launched once in `/portable` mode for an isolation probe and
  exited by itself with code `0`. `runtime_launches: 1`, all confined to `portable-terminal/`.
- Its first launch caused the engine to install its own standard `MQL5` content: the staged tree grew
  from **11 to 476 files** (`150` `.mq5`, `9` `.ex5`). Those extra files are **engine-supplied
  standard content**, not package artefacts, and none of them replaced a pinned file.
- Therefore a clean re-stage of `portable-terminal/MQL5` is required before a formal run, or the
  collected extra content must be declared in the run manifest. Not performed here — it is a
  reversible cleanup decision, not an evidence gap.
- Tester jobs launched: `0`. Orders placed by anything in this session: `0`. The running trading
  terminal (PID 19160) and its exposure were untouched.

## 6. Statements this addendum refuses to make

- That any arm passed, ran, or produced economics.
- That the pinned EX5 equals a rebuild of the pinned source.
- That costs, data coverage, calendar/clock correctness or parity are established.
- That the snapshot represents a canonical commit.