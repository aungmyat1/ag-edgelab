# Adopted review and pre-run checkpoint — 2026-12-14

Owner direction: adopt the supplied per-candidate review, checkpoint the preparation on `research/mt5-three-candidate-readiness`, and execute only a specifically authorized diagnostic. The owner subsequently stated “I am authorizing a specific run” in the context of the offered single NY4H dry-run diagnostic / zero retries / provisional-clock acceptance. The exact binding is recorded in `config/governance/ny4h_diag_single_run_owner_authorization_20261214.json`.

## Current scope supersedes the earlier three-PERF proposal

- NY4H Exec v1.00: APPROVE_WITH_CONDITIONS; only the bound DIAG run is authorized, once, zero retries. Keep provisional-clock / non-promotable labels and refresh agent/clock checks immediately before Start. Performance allowance remains zero.
- SD8EMA v1.01: diagnostic only; PERF BLOCKED. Do not use this binary as a performance-evidence build. Occupancy and per-attempt telemetry repairs require a new version and review.
- Pivot Policy A v1.01: controlled diagnostic only. Keep Policy A, single-position guard, 0.25% risk, 15% spread gate and initial InpDryRun=true. PERF remains blocked under the adopted scope.

The original six prepared files remain frozen historical artifacts; presence of PERF settings is not authorization. `scripts/prepare_mt5_batch.py --check ... --run-id <id>` now applies the adopted per-candidate scope, rejects unapproved PERF selections, verifies the reviewed staging-manifest pin and still never grants launch authority. The separately bound owner authorization and consumption receipt control the one diagnostic.

Review source: byte-exact `config/research/mt5_three_candidate_batch_20261214/review_20261214/owner_supplied_audit.txt`. Owner-adopted scope: `config/governance/mt5_three_candidate_review_scope_20261214.json`. Reviewer identity/independence claims are preserved as supplied, not newly certified by the implementing agent.

## Checkpoint provenance and held demo work

The main base is `85f50a64d2c2524a929a96656e13925fda9109b6`. The existing strategy sources, binaries and earlier test fixes were restored from `feat/or4h-validation-contract` at `64574c6`; batch staging, scope enforcement, preparation receipts and new tests were implemented on this preparation branch. The checkpoint records that mixed provenance explicitly. No source-to-binary relationship was inferred from filenames, and the three reviewed binaries were not rebuilt or altered.

Git attributes preserve `config/research` artifacts byte-for-byte, including CRLF and submitted trailing spaces; those cannot be trimmed without breaking their SHA-256 bindings. Editable source elsewhere retains normal whitespace checks with CRLF recognition. No hooks are bypassed.

Before this review direction arrived, the owner requested a separate one-trade demo experiment, approximately USD10 required margin and USD10 planned stop loss. A new demo-only draft was compiled cleanly, but **never deployed, attached, activated or used to place an order**. The owner then directed the diagnostic/commit sequence. That draft is held and unreviewed in `config/research/demo_one_shot_20261214/`, with a held build receipt. It is not one of the three reviewed tester candidates and must not be activated under this diagnostic approval. The current demo account funding was performed by the owner; no account balance/control changes were made by this agent.

## Validation and run boundary

The last baseline was 1,601 collected tests / 94 files with warning-strict exit 0. Updated focused checks pass 28 tests, including new assertions that adopted review scope blocks every unapproved PERF selection and cannot authorize a launch. Current complete validation is recorded in `config/research/mt5_three_candidate_batch_20261214/review_checkpoint_validation.json`.

Before the one Start: verify the selected DIAG preset is dry-run true / execution authorization false, recheck current local agents and identical clock CSV, ensure unique audit/report destinations are unused, refresh log-prefix hashes, confirm no research-terminal instance is running, and exclusively create the consumption record. A failure consumes the attempt; no retry is allowed. Capture available audit CSV/native report/logs and hashes afterward. Diagnostic plans and zero native orders are not strategy P/L.

Source/binary/preset/INI/clock hashes remain those in the reviewed staging manifest `acddccadefe62e1976b73d893d7d3a40a78f83b9f6439fa1a373fd6aae46a41f`. NY4H source is `626ef2259665c0cd3a5d8667cbb5880ff118085cf56397face3d7b84e50b59e7`; binary is `8b49de27b9e2ab78e82723252f0fc09148a53fd814ccbb169cc638ab69087c5c`.

Native history/modeling quality, applied settings, PipsCalculation, financing and historical NY alignment remain unverified until applicable evidence is captured. Clock mapping remains provisional regardless of diagnostic success. OOS/sealed holdout access and chart/demo/live activation remain outside this run. P1490 quarantine, P1491's exhausted allowance and NY4H v1.02's distinct allowance remain unchanged.

The immutable Git checkpoint SHA/tree will be reported from Git and written to a machine-local `pre_run_checkpoint.json` in the diagnostic capture directory after committing. Keeping that receipt outside the commit avoids a self-referential commit hash. The post-run report will reference it.

Next concrete task: engineering completes checkpoint validation/commit, performs the bound single diagnostic and preserves its outputs; the owner/reviewer then evaluates diagnostic findings before any additional run or demo activation.
