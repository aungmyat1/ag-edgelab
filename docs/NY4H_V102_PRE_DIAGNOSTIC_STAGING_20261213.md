# NY4H v1.02 pre-diagnostic staging result — 2026-12-13

Status: source-derived validation and staging COMPLETE; launch BLOCKED; edge_status UNVERIFIED; performance NOT_MEASURED. No tester launch, recompile, order submission, OOS access or pinned-binary edit occurred during this staging task. Diagnostic max=1, consumed=0, remaining=1, retries=0; performance and OOS launch allowance=0. P1490 remains NON_PROMOTABLE under the unresolved historical-authority quarantine.

## Rule-validation evidence

Twenty Node source-derived behavioral cases pass. They execute the pinned BuildRange, Plan and OnTick bodies extracted from the actual v1.02 source, after limited MQL-to-JavaScript syntax translation. This avoids a separate strategy rewrite but remains a mock-platform test, not native MQL execution. Hash-pinned input prevents testing a different source under the same label.

| Approved behavior | Exercised result / scope |
|---|---|
| 00:00–04:00 NY range | 48 bars lock at 04:00; before-04:00, missing/duplicate/invalid bars and insufficient height reject |
| Strict interior re-entry | Both exact boundaries retain state/update extreme without signal; interior consumes once; opposite breakout replaces side; occupied state resets |
| 2.5 ATR excursion | Equality retains base; greater distance invokes conditional tightening |
| 12 bars / 10-point buffer | Twelfth-bar extreme affects stop; long lowest eligible low / short highest eligible high, outward 10 points; no widening in tested fixtures; missing ATR or fewer bars reject |
| 0.25% equity sizing | Flow through mocked OrderCalcProfit loss; broker step floors, below-minimum rejects, rounded planned risk <=budget; real broker calculation not established |
| 15% spread | Exactly 15% accepted, greater rejected |
| 2R | Target from final stop/entry distance validated on representable tick fixtures; native tie rounding not established |
| Three entries/day | Diagnostic analog allows three qualifying plans and rejects fourth; no actual entry/fill semantics or position occupancy simulation claimed |
| 22:00 NY cutoff | A 21:55 bar cannot enter at 22:00; preceding-date state cannot enter next day |
| Risk/margin failure | Positive profit-as-loss and insufficient margin rejected under mocked platform facts |

The harness uses synthetic zero-shift clock labels only; it is not a deployed broker schedule or evidence about broker offsets. Native CopyRates/OrderCalcProfit/margin/fill behavior, MQL datetime/rounding parity and runtime sandbox behavior require independent review and later approved native diagnostics. No unit-test harness consumed a Strategy Tester launch.

## Decoding and resource handling

The evidence-verifier test subprocess now explicitly emits UTF-8 and is strictly decoded as UTF-8 by its parent. Return-code and success-output assertions remain, and a Unicode round-trip assertion was added; no replacement decoding, skipped assertions or warning filters were introduced. The focused checks passed with `-W error`.

The first whole-suite `-W error` attempt exposed six failures caused by unclosed source/report file handles in older tests, separate from the repaired subprocess warning. Those reads now use context managers or Path.read_text with explicit UTF-8; original assertions remain unchanged. A 21-test affected/NY4H/verifier selection passed after correction. The final full-suite rerun (`.venv/Scripts/python.exe -X utf8 -m pytest -q -W error`) exited 0 with no failures or warnings; 1613 tests collected across 94 files, existing skips retained. This result is pinned in `validation_receipt.json` inside the staged package.

## Exact staged paths and hashes

Package root (P): `C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_NY4H_V102_PreDiagnostic_20261213/`.

| Relative to P | SHA-256 |
|---|---|
| NY4H_Reentry_Research_v102.mq5 | `11725fc31498c86c314da13184db4b439b63f1bd639402fabf10934422ca3684` |
| NY4H_Reentry_Research_v102.ex5 | `a2215bf7fc82469da8c74cf1a37871357da53cd3ec1ca1e1006b312c35011152` |
| NY4H_Reentry_Research_v102_PRE_DIAG_20261213.set | `ee9b1620dcd64ddc398910ecfab558b6153858900e7e01a983de692c839c3187` |
| NY4H_Reentry_Research_v102_PRE_DIAG_20261213.ini | `f3d4b787a116b1a7ec7abe70de103bb4b18beb66debe3931e0c95eedba1c7649` |

Exact terminal copies are listed with their hashes in `staging_manifest.json`, alongside review documentation and capture plans. The final stage manifest hash is detached in `staging_manifest.sha256` to avoid self-reference. Repository copies are `config/research/ny4h_reentry/approved_v102/staging_manifest_20261213.json` and its checksum. Original build_manifest.json remains unchanged.

The .set/.ini are final files for this **blocked staging snapshot**. They fix BTCUSD M5, Model=4, exposed DEVELOPMENT [2026-08-01,2026-10-01), 10,000 USD, requested 1:100 and dry-run=true; actual applied settings are NOT established. Clock input fields remain unset, intentionally causing initialization rejection. Qualified clock bindings require a new versioned preset/package and review; these files must not be launched speculatively.

Capture folders under P: `native/` for requested HTM and manual XLSX; `graph/` for native sampled balance/equity/deposit-load CSV; `logs/` for full tester/terminal/agent logs; `audit/` for the run-bound diagnostic CSV. None is claimed to contain a result yet. `capture_plan.json` pins exact sources/destinations and prestaging log-prefix hashes, which must be refreshed immediately before Start. Requested automatic report generation is not guaranteed; preserve missing output explicitly. No per-tick equity claim is made.

## Remaining gate and responsible holder

Historical August–September 2026 broker-clock authority is **not available**. No dated VT Markets record was supplied or inferred, and no support message was sent. The next single input needed is dated broker-clock evidence from VT Markets or the owner's historical records. That input alone is not launch clearance: engineering must derive and verify the schedule/final clock-bound package, and a separate reviewer must sign that exact package, accepting the source-derived/native-runtime limitations. Independent review is currently PENDING; no independent audit is represented as complete.

The engineering agent can perform schedule conversion, manifests, staging, rule checks and budgeted tester operation. Only the broker/historical records supply missing clock facts; only the owner authorizes changed rules/budgets, and only the independent reviewer can supply independent sign-off. Performance and prospective 2027-01-01–2027-04-01 OOS remain blocked.

Implementation receipt: BASE/PARENT_SHA=61867ecab2833a721d3b205fc3229b2981485a8d; FINAL_SHA=NOT_COMMITTED; BASE_TREE_SHA=b8d411977398a26b65d22693c4c4f559cf216fe6; FINAL_TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO. Changed items are validation tests and file-handle/encoding fixes, preflight scope reporting, staging receipts/manifests, and review documentation; EA source/binary are unchanged. Exact check counts and status are in the validation receipt. Native strategy performance is NOT_MEASURED and production verdict NOT_ISSUED.
