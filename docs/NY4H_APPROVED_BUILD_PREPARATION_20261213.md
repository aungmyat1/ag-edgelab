# NY4H approved build and MT5 preparation — 2026-12-13

The owner supplied A–E disposition, followed by an explicit request to record it and prepare the strategies for MT5. [Owner disposition](../config/governance/ny4h_owner_disposition_20261213.json) pins the submitted attachment and decision-sheet hashes. It authorizes NY4H implementation/compilation and at most one dry-run DEVELOPMENT diagnostic, zero retries, conditional on prelaunch requirements. It does not authorize performance, OOS or v1.490 launches. No old decision sheet or historical verdict was rewritten.

## Prepared and verified

New source: [NY4H_Reentry_Research_v102.mq5](../config/research/ny4h_reentry/approved_v102/NY4H_Reentry_Research_v102.mq5). It implements strict interior closed-M5 re-entry, immediate completed-range locking, 48-bar continuity, 20-point range minimum, boundary-extreme tracking, actual-entry cutoff/date check, 12-bar eligible rolling-extreme tightening at 2.5 ATR with 10-point buffer, 0.25% OrderCalcProfit risk sizing, 15% spread gate, 2R target and broker geometry/margin validation. Approved rules are pinned in initialization. There are no OrderSend/CTrade/order-submission calls; this diagnostic child cannot create tester, demo or live trades. Non-tester, optimization, forward and dry-run=false contexts are rejected.

It logs run-bound CSV events in the tester sandbox with FileFlush and refuses an existing audit file. Diagnostic qualifying plans count toward the three-plan daily cap, explicitly not accepted trades; they do not reserve margin or simulate positions/exits. Actual position management and performance are not implemented in this diagnostic-only child. These limitations preclude P/L claims from the diagnostic.

Historical clock input is a no-header CSV of `server_from_epoch,server_to_exclusive_epoch,server_minus_ny_seconds`, with sorted adjoining intervals. File and authority ID default empty; no offset 7 is guessed. Clock-transition days that cannot support the qualified 48-bar range are rejected. Qualified authority must be provided and independently checked before any run. No schedule was fabricated.

Source compiled from an isolated copy under `C:/Users/aungp/AppData/Local/EdgeLab/Backtests/NY4H_v102_build_20261213/` using the installed pre-existing MetaEditor64.exe. Output: **0 errors, 0 warnings, 2933 ms, X64 Regular**. New binary and compile log remain external; no pinned existing binary was changed. Source/dependency declaration, compiler, binary, log and draft configuration hashes are in [build_manifest.json](../config/research/ny4h_reentry/approved_v102/build_manifest.json).

- Source SHA-256: `11725fc31498c86c314da13184db4b439b63f1bd639402fabf10934422ca3684`.
- Binary SHA-256: `a2215bf7fc82469da8c74cf1a37871357da53cd3ec1ca1e1006b312c35011152`.
- Existing P1490 nominated/replacement binary hashes rechecked unchanged.
- Five preflight behavior tests pass: missing clock, changed artifact, prior budget consumption, dry-run/review enforcement, and read-only readiness behavior. These do not substitute for native strategy-rule tests.

The [preflight tool](../scripts/ny4h_diagnostic_preflight.py) returns BLOCKED for the current manifest: historical clock authority unavailable, independent review pending, native-rule validation pending, launch package not frozen. Its status metadata is engineering bookkeeping, not proof of historical facts; review must verify actual supporting records before status promotion. It never launches MT5 or consumes the allowance.

The SQLite catalog importer now adds the compiled child without a performance row, and separately appends the P1490 owner quarantine disposition. Query `dispositions` for quarantine; the original candidate inventory record is retained. Catalog records remain informational rather than the canonical candidate/OOS authority.

## Who supplies the remaining requirements

| Requirement | Implementer / evidence holder | Next concrete action |
|---|---|---|
| Historical broker clock and related contract/financing facts | VT Markets historical support or dated broker records; owner can provide existing records | Supply dated August–September 2026 clock policy/transition evidence; agent builds and hashes schedule from it. Current +2 snapshot is insufficient. |
| Native rule-boundary validation | Engineering agent | Prepare auditable offline/native test coverage without spending a tester allowance; report exact gaps. Native strategy execution has not been validated by successful compilation. |
| Independent artifact review | Separate MQL5/quant reviewer, distinct from implementing agent | Review source, approved rules, clock evidence, risk/geometry, audit semantics and build bindings; produce signed/hash-bound findings. No reviewer has been invoked in this turn. |
| Final preset, data/history/settings and capture preflight | Engineering agent | After clock/review evidence, freeze staged source/binary/clock/preset/INI and data-role bindings, verify local history and capture paths without changing account controls. Draft INI/preset currently are not deployed or launchable. |
| Diagnostic execution | Engineering agent within owner allowance | Exclusive-create consumption event immediately before Start; at most one dry-run, no retry. Not performed because prelaunch is blocked. |
| Performance/OOS clearance | Strategy owner | Separate explicit approval after diagnostic review; currently zero permitted launches. Future reservation is not proven unseen evidence or a canonical sealed holdout. |

I can implement engineering requirements. I cannot manufacture authoritative historical broker facts or act as my own independent reviewer. Recommended providers are VT Markets' historical-records/support function and a separate MQL5 quantitative auditor, respectively; no message to either has been sent.

## Completion status

Implementation and compiler receipt COMPLETE; MT5 launch readiness INCOMPLETE; edge_status UNVERIFIED; verification_stage DEVELOPMENT_PREPARATION; performance NOT_MEASURED; production verdict NOT_ISSUED. Diagnostic allowance max=1, consumed=0, remaining=1, retries=0. OOS/performance launches=0. No sealed holdout or market-data bytes were opened for this preparation, and no tester or broker action occurred. Native binary execution remains untested.

Next concrete task: obtain historical broker-clock evidence from the owner/broker while engineering prepares rule-boundary validation and an independent-review handoff. Do not consume the diagnostic to test an unqualified clock assumption.

### Validation and implementation receipt

### Pre-diagnostic staging addendum

The owner subsequently authorized rule validation, warning remediation, and staging without a launch. Source and binary below remain byte-identical to the original v1.02 compile; no recompile or rule change was performed during staging.

Staging root: `C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_NY4H_V102_PreDiagnostic_20261213/`. The same source/binary are installed under `C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/9BB124B7D418C7FB69DF2865535BA9BF/MQL5/Experts/EdgeLab_NY4H_v102/`. No EA was attached, config loaded or tester started.

| File in staging root | SHA-256 |
|---|---|
| NY4H_Reentry_Research_v102.mq5 | `11725fc31498c86c314da13184db4b439b63f1bd639402fabf10934422ca3684` |
| NY4H_Reentry_Research_v102.ex5 | `a2215bf7fc82469da8c74cf1a37871357da53cd3ec1ca1e1006b312c35011152` |
| NY4H_Reentry_Research_v102_PRE_DIAG_20261213.set | `ee9b1620dcd64ddc398910ecfab558b6153858900e7e01a983de692c839c3187` |
| NY4H_Reentry_Research_v102_PRE_DIAG_20261213.ini | `f3d4b787a116b1a7ec7abe70de103bb4b18beb66debe3931e0c95eedba1c7649` |

Preset additionally staged at terminal `MQL5/Profiles/Tester/NY4H_Reentry_Research_v102_PRE_DIAG_20261213.set`; configuration at `MQL5/Profiles/Tester/NY4H_V102_PRE_DIAGNOSTIC_20261213/NY4H_Reentry_Research_v102_PRE_DIAG_20261213.ini`. Both use UTF-16LE BOM/CRLF. Configuration fixes BTCUSD M5, Model=4, [2026-08-01, 2026-10-01), 10,000 USD, requested leverage 1:100, local-only agent, no optimization/forward/visualization. Applied settings have NOT been tested.

The versioned .set/.ini are complete pre-diagnostic staging snapshots, not launch-cleared presets: both clock inputs remain empty, intentionally failing initialization. Historical August–September 2026 broker clock status is **not available**, pending VT Markets dated records. No broker-clock CSV or guessed offset is deployed. Adding qualified clock bindings will require a new preset/package hash and reviewer approval; do not overwrite this snapshot.

`capture_plan.json` reserves native HTM/XLSX, sampled equity/deposit-load CSV, audit CSV and tester/terminal/agent log destinations, and records current log-prefix size/hash. None of these future exports is represented as produced evidence. Prefix hashes must be refreshed immediately before a later approved Start because the terminal may append unrelated activity. File-based audit is expected in the local tester-agent MQL5/Files sandbox, then copied to the reserved audit capture path. Graph remains sampled, not per-tick. Requested HTM generation may fail as observed in prior runs; preserve absence and capture native XLSX rather than fabricate it.

Source-derived validation: **20/20 Node cases passed** using three extracted, hash-pinned MQL function bodies (BuildRange, Plan, OnTick) after limited syntax translation. Synthetic fixtures exercise range lock/completeness, strict boundary/state handling, ATR threshold and 12-bar extreme selection, 10-point buffer/no-widening, risk flooring/cap, spread threshold, 2R target, diagnostic daily cap and actual-entry cutoff. Broker APIs (including OrderCalcProfit and margin), clock mapping, floating-point rounding and datetime helpers are mocks; native MT5 parity and actual broker calculations remain NOT_ESTABLISHED. This is stronger than a separately rewritten Python strategy model, but not native MQL execution. Diagnostic plans are not accepted trades.

Subprocess warning fix: the evidence-verifier test now forces UTF-8 in both the child output environment and parent strict decoding; no errors='replace'/'ignore' was added. Exit-code checking is retained and stdout success/Unicode-loss assertions added. Six preflight tests now include a guard against treating translated tests as native parity. A warning-strict full-suite attempt exposed six unrelated pre-existing unclosed-file warnings as failures. File handles in the affected legacy tests were closed with context managers/Path.read_text; every existing assertion was retained. The affected tests plus NY4H/verifier checks passed as a 21-test warning-strict selection. Full-suite final result for this stage is recorded in the staging validation receipt, not inferred from the prior run.

No independent reviewer has signed. Independent review must explicitly accept the source-derived validation limits and inspect native-runtime risks before the diagnostic; clock evidence and final launch binding also remain prerequisites. Do not promote the original native_test_status to PASS on the basis of translated tests. The authoritative stage manifest and detached checksum are at the staging root; they exclude themselves to avoid circular hashing. The original build manifest is retained unchanged.

Original build-turn validation (historical; staging validation supersedes this warning status): the full suite executed with `.venv/Scripts/python.exe -X utf8 -m pytest -q`, exit 0, skips retained; collection confirmed 1610 tests across 93 files. That original run had a subprocess-reader UnicodeDecodeError warning. The staging addendum above records its correction and links the final warning-strict validation receipt. Five initial preflight checks and 12 focused governance checks separately passed. Native EA behavior and independent audit remain unverified.

STATUS=BLOCKED_FOR_LAUNCH (engineering build complete); BASE/PARENT_SHA=61867ecab2833a721d3b205fc3229b2981485a8d; FINAL_SHA=NOT_COMMITTED; BASE_TREE_SHA=b8d411977398a26b65d22693c4c4f559cf216fe6; FINAL_TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; TESTS=PASS_WITH_WARNING; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO. New artifacts are the owner disposition, diagnostic source/preset/INI/build manifest, preflight tool/tests, preparation report and reviewer handoff. The existing catalog builder was extended for the compiled child and append-only quarantine disposition. Existing uncommitted investigation/submission files were preserved.
