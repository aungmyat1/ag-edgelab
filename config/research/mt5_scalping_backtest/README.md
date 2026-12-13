# MT5 scalping backtest requirements

Prepared 2026-12-10 (Asia/Rangoon). Research preparation only.
edge_status=UNVERIFIED; verification_stage=TESTER_REQUIREMENTS_PREPARATION.

This folder contains small requirement records, explicit tester presets and
disabled INI templates. It contains no terminal launcher, account credentials,
market history or executable binaries. MT5 runs EX5 + SET; it does not execute YAML.

## Packages

| Folder | EA / timeframe | Candidate vs same-build control | Preserved risk / management |
| --- | --- | --- | --- |
| `m5_v1432/` | v1.432, M5 | UTC gate ON vs OFF | 0.5%; cash-based management; no partial |
| `m15_v1483/` | v1.483, M15 | EXP5 ON vs OFF | 0.25%; 50% partial; BE and ATR trail |
| `optional_m5_v1483/` | v1.483, M5 | EXP5 ON vs OFF | 0.25%; inherited M15 settings, new timeframe experiment |

The optional folder covers testing the same v1.483 EA on both M5 and M15. It does
not inherit the v1.432 M5 results. Do not silently substitute these M5 packages.
Each arm has a complete SET and separate smoke/DEVELOPMENT INI templates.
`package_manifest.json` pins sources, binaries, reference presets, generated
presets, templates, recursive source-visible includes and observed installed
engine files. Engine-file hashes are not source-to-binary build provenance.

Generated SETs explicitly resolve PERIOD_CURRENT to 5 or 15. The v1.483 SETs also
make the four inherited EXP5 defaults explicit. Other values preserve the selected
saved preset; the control changes only its named toggle. Source and reference SETs
remain in their original locations unchanged.

For v1.483, EXP5 applies only to the confluence fallback; sweeps bypass it. Its H1
RSI dead-zone is nondirectional. Preserve pivot-first entry, GTC limits and 1.5R
runaway cancellation. The v1.432 package instead retains its 1R cancellation and
UTC-gate semantics, whose broker-time/DST conversion still requires evidence.

## Before any tester launch

1. Establish a new isolated portable terminal and local tester-agent scope outside
   this repository. Never pass these templates to the current running terminal.
   Do not copy saved accounts, passwords, existing charts or trading profiles.
   Confirm no broker login, auto-login, shared agent state or existing orders.
2. Copy only the pinned source, EX5 and all include dependencies into that isolated
   environment. Pin terminal, MetaEditor and metatester versions/hashes. Rebuild
   in isolation and retain the compile log. A current source/binary hash does not
   prove they were produced together. A changed EX5 needs a new recorded build
   identity and fixture comparison before an economic run.
3. Supply and review the missing evidence in `requirements.yaml`: symbol contract,
   Point/Digits, tick values, quantity grids, clock/DST, sessions, historical bid/ask
   ticks, costs, history identities and authorized date partitions. Reuse the same
   evidence within each control/candidate comparison. Do not invent broker values.
4. Pin a clean custom research symbol and import admitted history into the isolated
   instance, or document an equivalently isolated admitted broker-history route.
   A new custom-symbol name is unresolved until compatibility is checked. Model 4
   alone does not establish genuine real-tick coverage or absence of fallback.
5. Confirm the intended interval and sufficient prehistory. Current draft smoke
   and DEVELOPMENT dates deliberately lie within previously inspected periods.
   Commit the applicable run/candidate contract before evaluating research data.
6. Copy a `.ini.template` to a new run-specific external `.ini`; fill every
   `__REQUIRED_...__` placeholder only from reviewed records. Copy that arm's SET
   under the isolated terminal's MQL5/Profiles/Tester and the EX5 under MQL5/Experts.
   Resolve ExpertParameters lookup in a smoke test; do not assume another terminal's
   file path or profile selection carries over. Keep DLLs, remote agents, MQL5 Cloud,
   optimization and forward testing disabled. No real/Demo orders are authorized.
7. Run engineering smoke fixtures before the full declared DEVELOPMENT window.
   Confirm entry/fill/cancel, stop/target, BE, trail, partials where enabled,
   unavailable-history behavior, retries, end-of-data and pending-order states.
   A quiet/no-trade smoke does not prove unexercised branches.
8. Export the native HTML/XML tester report, effective inputs, terminal/tester logs,
   order/deal/position records, modification events and per-fill charges. Reconcile
   native position IDs and partial volumes; headline trade counts are not always
   closed-position counts. R uses each position's recorded initial risk, not a
   constant initial $25/$50 budget. Preserve failed and no-trade runs too.

The original EAs can operate outside the tester. These documentation templates
do not add a code-level tester-only guard or authorize attaching an EA to a chart.
The `[Experts]` settings are defense in depth, not proof of isolation. Do not use
the old P148 or LSR staging scripts for these builds without a separate review:
they pin different strategies and may impose different symbols or model settings.

## Comparison rules

- Compare a feature ON/OFF using the same compiled build and identical inputs
  except the declared toggle. Preserve historical parent reports separately.
- M5 and M15 have different risk/management settings when using their existing
  saved versions. Do not rank them by raw dollars, nominal R or sample size alone.
- A run named OOS in an old report does not establish fresh-OOS authority. No OOS
  template is supplied here. No optimization, promotion or freeze occurs here.
- Preserve the retired H1OFF parent's disposition and the separate descriptive
  v1.483 specification. No preset is written back into the active MT5 directory.

## Readiness

Recovery update: [recovery_v2/README.md](recovery_v2/README.md) separates launch
requirements from post-run acceptance. Existing agent proposal files are archived
observations and do not override this separation. In particular, results cannot
be required to be reconciled or reproducible before the first run exists.

`validation.json` records local artifact checks, not a tester run. Completion of
this package does not clear its missing-evidence gates. Templates must remain
blocked while required fields are null or contain placeholders. Large runtime
files and captured evidence belong outside git with hashes in a later run manifest.
