# NY4H authorized diagnostic: initialization failure and transport repair

The owner-authorized `MT5_DEV_PREP_20261214_R1_NY4H_DIAG` was started once after checkpoint `9b01b3fde0e5029ee0ee66cb58a1ad7b08dd1b68` (tree `f7dc09fa7d75c0b65c0104ba83982bd928fdea44`). The tester stopped at **OnInit: incorrect input parameters**. No strategy audit CSV, signal population or performance result was produced. Performance NOT_MEASURED; edge UNVERIFIED. Allowance consumed **1/1**, remaining **0**, retries **0**. No second start invocation was issued.

## Native sequence and verified settings

The initial terminal invocation handed off to MT5 LiveUpdate and exited. MT5's updater subsequently resumed the same configuration automatically. This was one agent-issued start, not a manual retry. Native MetaTester build 6410 then loaded the expected 45,232-byte v1.00 expert and rejected initialization.

Native agent log confirms BTCUSD M5 / VTMarkets-Demo, requested window 2026.08.01 00:00–2026.10.01 00:00, generating based on real ticks, USD10,000, leverage 1:100, InpDryRun=true, InpExecAuthorized=false and the exact run ID. This establishes the applied test settings, not successful strategy execution, tick-quality percentage, economic realism or historical NY alignment.

The updater changed the research terminal executable from `b647454e42cdb56fb750738f2f1497577e71cf9dd9593ac37f500048b688e67f` to `fd9bbf7214ed3583c49af6816f243ff68245c1754e054b7a3dfb7b82e544cd82`. Frozen strategy source/binaries remained unchanged. R1's old terminal pin must not be silently reused as current readiness proof.

## Root cause: pre-seeding is not file transport

Pre-start checks verified the 87-byte clock CSV in both terminal MQL5/Files and agent MQL5/Files. After initialization, the terminal copy remained hash-identical (`d61504845c555b8302ee417c4579ed48fefa6929a5bc3516fa32d05660e61434`), but the agent copy was absent and its Files directory empty. The EA has no tester_file declaration. LoadClock therefore cannot open its required input and the outer OnInit guard returns INIT_PARAMETERS_INCORRECT before opening the audit CSV.

The previous readiness implementation was insufficient: checking a pre-seeded sandbox did not establish that the input would survive tester initialization. MT5 requires the tester_file directive for transferring that file. The input must also exist in the compiler terminal's MQL5/Files **before compilation**; the compiler may not warn when it is absent. See [MQL5 tester directives](https://www.mql5.com/en/book/automation/tester/tester_directives).

The preflight has been corrected to reject a required clock without its source tester_file declaration and compile-time file binding. It no longer treats a manually populated agent sandbox as proof of transport. The historical v1.00 package now correctly fails this stronger check, in addition to the changed terminal hash.

## Preserved evidence and database

Run capture root:
`C:/Users/aungp/AppData/Local/EdgeLab/Backtests/MT5_DEV_PREP_20261214_R1/captures/MT5_DEV_PREP_20261214_R1_NY4H_DIAG/`.

Preserved: pre-run Git checkpoint, explicit owner authorization, exclusive budget consumption, fresh pre-start input/prefix snapshots, full native terminal/tester/agent logs and appended-byte slices, clock absence observation and result JSON. No report or audit was fabricated.

- Result JSON SHA-256: `6a8ecc5b51d2066d8a2c78ea9c4f2e246da3863bd4836f649138f3e12272f39d`.
- Final capture manifest SHA-256: `bb94fb35e436cf97d2d524489d9734d86c04163e9a09a33ed9433b21df438551`.
- Repository pointer: `config/research/mt5_three_candidate_batch_20261214/ny4h_diag_result_20261214.json`.
- Database ingestion receipt: `config/research/mt5_three_candidate_batch_20261214/ny4h_diag_catalog_receipt_20261214.json`.

The database records this as a **failed DRY_RUN_DIAGNOSTIC attempt**, not a completed strategy backtest. No performance, signal or trade rows were invented. Native settings are recorded; cash metrics remain NULL. With the uncompiled repair draft registered, the catalog has 13 versions and 3 run records: two previous runs plus this failed diagnostic. SQLite integrity and foreign keys passed; a pre-ingestion backup was retained.

## Source-only repair; no relaunch

New identity: `NY4H_REENTRY_EXEC_V1_01_TESTERFILE_FIX`.
Source: `config/research/ny4h_reentry/exec_v101_testerfile/NY4H_Reentry_Exec_v101_TesterFileFix.mq5`.
SHA-256: `7db2c7ab79081843cf2dd1af6d87aee3406886989b06380b579e83cd895a7f47`.
Binary: **NOT_BUILT**.

The child declares the fixed clock filename using tester_file, adds an explicit clock-open failure log and updates version/default run identifiers. Tests confirm BuildRange, Plan and OnTick bodies are unchanged from the preserved parent. Original v1.00 source/binary are untouched. Source repair status, compiler prerequisites and blocked build are recorded in `source_repair_manifest.json` beside it.

Automatic approval review rejected the combined source-preparation/MetaEditor command with only **“blocked by policy”**. That command did not execute. A safer source-only preparation was completed; no alternative compiler launch or tester retry was attempted. Compilation remains blocked/unperformed.

Updated focused warning-strict checks: **31 passed**, including native-failure regression cases for absent tester_file declaration, absent compile-time input binding, and unchanged strategy function bodies. The pre-run full suite passed with **1,606 tests collected / 94 files**, exit 0. The full suite was not repeated after this isolated transport/preflight repair; its targeted regression selection passed. This is source/engineering validation, not native validation of the repair.

Next concrete task: compile the distinct v1.01 repair through an approved path with the real declared CSV present beforehand, freeze/review its new source/binary/compiler/terminal/input hashes, and obtain a new explicit diagnostic allowance. No retry or performance launch is permitted under the consumed v1.00 allowance. SD8EMA/Pivot PERF remain blocked, the separate demo one-shot draft remains inactive, and OOS/sealed holdout boundaries are unchanged.

Implementation receipt: STATUS=FAIL (native initialization), PASS (capture/root-cause/source-only repair); BASE/PARENT_SHA=9b01b3fde0e5029ee0ee66cb58a1ad7b08dd1b68; FINAL_SHA=post-run Git checkpoint reported separately; TREE_SHA=from Git; TEST_COUNT=31 focused / 1606 pre-run collected; TESTS=PASS (engineering), FAIL (native OnInit); CHANGED_FILES=post-run result/catalog receipts, source-only repair/manifest, corrected staging preflight/tests, this report and readiness addendum; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO; TESTER_START_INVOCATIONS=1; RETRIES=0; DEMO_ORDERS=0.
