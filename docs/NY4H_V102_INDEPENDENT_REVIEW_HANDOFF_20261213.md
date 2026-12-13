# NY4H v1.02 independent review handoff

Purpose: verify the approved diagnostic implementation before using its single launch allowance. Reviewer must be distinct from the implementing agent. This document is a review request package, not evidence that an independent audit occurred and not authorization to run a tester.

Read the owner disposition `config/governance/ny4h_owner_disposition_20261213.json`, decision sheet `docs/OWNER_BACKTEST_DECISION_SHEET_20261213.md`, new source `config/research/ny4h_reentry/approved_v102/NY4H_Reentry_Research_v102.mq5`, build_manifest.json beside it, preflight script/tests and build preparation report. Rehash the source, external binary/compiler/log, and draft preset/INI independently. Do not substitute the earlier supplied repair or treat it as approved implementation.

Required findings, each PASS/FAIL/NOT_ESTABLISHED with code/evidence references:

1. Tester-only/dry-run-only restriction; verify no order submission path. Diagnostic count versus actual accepted/fill count is disclosed accurately; no simulated P/L is represented as performance.
2. New-bar and restart/gap behavior: closed signal only, no replay after missed bars, no prior-day entry at midnight, actual-entry cutoff at 22:00. Include 21:55 bar closing exactly 22:00, final opening-range bar and tick gaps.
3. Range boundary cases: exactly 48 contiguous bars 00:00–03:55, immediate 04:00 lock, minimum height, missing/duplicate/invalid bars and clock-transition rejection. Validate coverage and historical offset evidence independently; it is currently `not available`.
4. Breakout/re-entry: equality at either boundary must not enter, does update excursion extreme, strict inside consumes once even when rejected, opposite breakout replaces pending side, occupancy clears state.
5. Stop selection: executable entry, approved eligible 12-bar extreme, outward 10 points, threshold equality vs greater than 2.5 ATR, no eligible tighter stop, absent ATR/history, tick rounding and non-widening. Examine gaps/non-contiguous rolling-stop history; CopyRates count alone must not be mistaken for continuity proof. Record any deviation as a blocker requiring a separately recorded correction/build.
6. Quote/stop/target: invalid bid/ask/tick values, spread/SL exactly 15 and above, direction after rounding, minimum broker stop geometry using opposite quote; 2R rounding precision.
7. Risk/margin: invalid equity or instrument facts, OrderCalcProfit failure/positive result, raw size below minimum, nondecimal broker steps, max lot cap, rounded planned risk, failed/nonfinite/insufficient margin. Broker facts require historical qualification for stronger economic claims.
8. Evidence channel: sandbox file paths and transfer/capture plan; refuse overwrite, correct headers, flushed terminals, unique run identity, summary/accounting and no assertion that dry-run models actual occupancy/margin usage/exits.
9. Build provenance and launch settings: logs prove a compile but not native rule execution. No unapproved use of the single tester launch for a unit-test harness. Do not mark native validation PASS without recording what actually ran and under which authorization.

Return signed or identity-attributed findings with review time, exact input hashes and outstanding issues. No final edge verdict is available from this diagnostic. Do not change approved source or mark preflight statuses PASS yourself without the actual supporting evidence. New performance, OOS or retries require owner authority; P1490 remains quarantined.

Engineering next step: implement an auditable offline/native validation method and address any findings under a new version/build receipt. Owner/broker next step: supply historical clock authority. Until both and independent review are complete, keep diagnostic consumption at zero.

## Staged package for this review (addendum)

Exact root: `C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_NY4H_V102_PreDiagnostic_20261213/`.

| Relative file | SHA-256 |
|---|---|
| NY4H_Reentry_Research_v102.mq5 | `11725fc31498c86c314da13184db4b439b63f1bd639402fabf10934422ca3684` |
| NY4H_Reentry_Research_v102.ex5 | `a2215bf7fc82469da8c74cf1a37871357da53cd3ec1ca1e1006b312c35011152` |
| NY4H_Reentry_Research_v102_PRE_DIAG_20261213.set | `ee9b1620dcd64ddc398910ecfab558b6153858900e7e01a983de692c839c3187` |
| NY4H_Reentry_Research_v102_PRE_DIAG_20261213.ini | `f3d4b787a116b1a7ec7abe70de103bb4b18beb66debe3931e0c95eedba1c7649` |

Review documentation/tests are under `review/`; `staging_manifest.json` pins every package member and external installed counterpart using absolute paths. Its detached SHA256 is stored as `staging_manifest.sha256`; both are self-excluded. The original immutable build manifest is included separately. Rehash all members rather than trusting a status field. Final launch approval will require new clock-bound preset hashes; these empty-clock settings must not be used to spend the allowance.

Current tests: 20 source-derived synthetic behavioral cases pass. `tests/ny4h_v102_source_harness.cjs` extracts the actual pinned BuildRange, Plan and OnTick bodies, performs limited syntax translation and runs them with mocked platform calls; `tests/test_ny4h_v102_source_behavior.py` invokes this harness. Examine the translator and mocks as part of the audit; tests are NOT native MT5 execution, full compiler parity, historical broker evidence or independent review. Native OrderCalcProfit/CopyRates behavior remains for the later explicitly approved diagnostic. Clock tests use zero-shift synthetic labels only and are never exported as a broker schedule.

Historical August–September 2026 broker clock: **not available**, pending dated VT Markets support records. No record has been inferred from current offsets. Independent review: PENDING. Source/binary unchanged; compile success retained, no new compile. Budget consumed=0, remaining=1, retries=0. P1490 quarantine and performance/OOS prohibition remain intact.

Required reviewer disposition: accept/reject each specified rule and platform-mock limitation; verify authenticated clock records and complete interval coverage when supplied; verify final clock-bound artifacts, run/capture/budget bindings; sign the exact new package hash. A recommendation to run a native test cannot itself consume this diagnostic allowance or authorize a retry.
