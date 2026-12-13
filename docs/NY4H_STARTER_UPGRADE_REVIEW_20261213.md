# NY4H starter upgrade: owner rule comparison

Status: OWNER CONFIRMED retaining existing v1.02 rules; decision applied. Related approved candidate: NY4H_REENTRY_RESEARCH_V1_02. The starter proposal is NOT_SELECTED, and does not inherit P1491 performance. Historical intake manifests below remain preserved snapshots of the earlier pending state.

The owner asked to compare rules before confirmation. No rule selection below is approval. Source comparison uses the preserved submission and `config/research/ny4h_reentry/approved_v102/NY4H_Reentry_Research_v102.mq5`.

| Rule | Approved v1.02 behavior | New starter behavior | Recommended owner choice |
|---|---|---|---|
| NY opening range | Exactly 48 contiguous closed M5 bars spanning 00:00–04:00 NY; lock once; incomplete day rejected | Requests broker H4 bars and takes first returned candle; does not establish exact NY alignment or 48-bar completeness | Keep v1.02 construction |
| Clock | Explicit dated server-minus-NY schedule and authority ID; missing mapping rejects | Fixed broker +2 / NY -5 defaults; no transition schedule | Keep explicit schedule. Any exploratory assumption needs its own label and clearance |
| Minimum range | 20 points | None | Keep 20 points |
| Breakout | Closed M5 below low arms long; above high arms short | Same direction and closed-bar concept | Keep |
| Re-entry | Strictly RangeLow < close < RangeHigh | Code allows equality; prose says inside | Keep strict interior |
| Breakout extreme | Reset when switching sides; include re-entry bar high/low | Reuses old extreme on a side switch; excludes re-entry-bar extreme | Keep reset and re-entry-bar inclusion |
| Stop buffer | 10 symbol points | 5 symbol points | Keep 10 |
| Wide stop | If entry-to-buffered-stop distance > 2.5 ATR(14), consider eligible extreme from last 12 completed M5 bars plus buffer; accept only a strictly tighter correctly sided stop | 400-point default cap; skip if exceeded, optionally clamp; ATR cap only mentioned in prose | Keep 2.5 ATR / 12-bar structural tightening; no arbitrary clamp |
| Persistent wide stop | Existing code can retain wide structural stop if no eligible tighter replacement; does not enforce a hard ATR maximum after tightening | Skip above 400 points by default | Retain current behavior unless owner explicitly approves a new hard rejection rule |
| Risk | 0.25% equity via OrderCalcProfit | 0.25% via tick size/value approximation | Keep OrderCalcProfit |
| Volume | Step-floor; reject below minimum or excess risk | Raises to minimum lot; rounds to 2 decimals | Keep rejection and broker-step precision |
| Spread | Current coherent tick spread / executable-entry SL distance <= 15% | Same intended 15% ratio; separate bid/ask reads | Keep coherent tick implementation |
| Target | 2R from finalized stop, tick-grid normalized | 2R; optional manual manager mentioned but absent | Keep fixed 2R |
| Daily limit | 3 qualified diagnostic plans; not executed trades | 4 accepted CTrade-boolean successes; dry-run plans do not increment | Keep 3 plans in diagnostics; future performance child counts confirmed entries |
| Cutoff | No new entry at/after 22:00 NY | None | Keep 22:00 |
| Rejection lifecycle | Re-entry consumes arm before gates, including failed gates | Spread rejection retains arm and can retry on a later inside bar | Keep consume-on-signal |
| Occupancy | Same-symbol/magic position or pending order resets arm/rejects | No occupancy guard | Keep guard |
| Sequence | Startup/gap/stale and date/clock continuity guards | No equivalent safeguards; may process the pre-04:00 final range bar | Keep guards |
| Geometry/margin | Tick-grid, broker stop distance, volume/risk and OrderCalcMargin checks | No equivalent preflight checks | Keep checks |
| Execution | Tester-only, dry-run-only; no order submission code | Dry-run defaults true but false permits CTrade on a chart; no tester-only lock | Keep tester-only diagnostic scope; performance child requires separate clearance |

Stop tightening here means **initial stop selection before entry**, not trailing an open position. ATR threshold is a tightening trigger, not a guaranteed maximum stop distance. Diagnostic plans do not simulate fills, P/L, margin reservation or exits.

Recommended disposition: retain the v1.02 rules above, reject the starter regressions, and treat the attachment as a proposed reference rather than a replacement binary. If the owner wants the new numeric defaults or execution behavior, record each selected change as a separate child identity before implementation.

## Preserved identities and next action

- Submitted attachment SHA-256: `636edd9ad6cebf30c147f42a56de48411f0e772f9a35bf83eb6e59501fd1d0be`.
- Extracted starter source SHA-256: `ee5cbbb63aeb1ac2f1cd848b9eb9f010914c2bceed8fe961b239ee92d1e8bcaf`.
- Intake and database paths/hashes: `config/research/ny4h_upgrade_intake_20261213_result.json`.
- New binary: NOT_BUILT. No compilation, tester launch, orders, holdout access or performance claim.
- Frozen v1.02 source/binary unchanged: source `11725fc31498c86c314da13184db4b439b63f1bd639402fabf10934422ca3684`; binary `a2215bf7fc82469da8c74cf1a37871357da53cd3ec1ca1e1006b312c35011152`.

AGENTS.md states: “If code and documentation disagree, stop and report the conflict rather than reinterpreting authority.” The supplied strict-interior prose versus boundary-accepting code and prose ATR option versus points-only implementation require owner resolution before dependent implementation.

## Owner confirmation applied

The owner subsequently said “apply this” and supplied the keep-v1.02 recommendations with rationale. The authoritative current disposition is [ny4h_rule_retention_owner_decision_20261213.json](../config/governance/ny4h_rule_retention_owner_decision_20261213.json). It resolves the starter comparison by retaining the existing v1.02 implementation. No behavior change or new child binary is required. Earlier proposal/source snapshots remain intact, with the later owner decision appended to the database journal_meta table under `owner_decision:NY4H_KEEP_V102_RULES_20261213`.

The rationale expresses engineering design intent, not measured effectiveness. OrderCalcProfit estimates profit/loss; OrderCalcMargin separately checks margin. Ten points, the 15% spread gate and 22:00 cutoff are selected rules, not verified performance improvements or a bound on all trading costs. Qualified diagnostic plans remain distinct from confirmed entries, and no live execution is authorized.

Rechecked source and binary SHA-256 against the identities above: both match. Seven targeted warning-strict pytest checks passed, including the source-derived behavior harness (20 internal synthetic cases); these use mocked platform APIs and do not establish native execution parity. Preflight still blocks missing historical clock authority, independent review, reviewer acceptance of source-derived validation, and the final frozen launch package. Current performance is NOT_MEASURED and edge status UNVERIFIED. No compile or launch occurred; the existing diagnostic allowance remains 1 / 0 retries, subject to those gates.

Application paths, decision/database/backup hashes and SQLite checks: [ny4h_rule_retention_application_20261213.json](../config/research/ny4h_rule_retention_application_20261213.json).

Next concrete task: obtain qualified historical clock records from the broker/owner and have a separate reviewer audit the frozen package; engineering then binds the qualified clock inputs and final launch package without spending the diagnostic allowance during preparation.

Implementation receipt: STATUS=PASS (rule-retention application); BASE/PARENT_SHA=b224b857cad7b078772768f17437ecd6edccda2a; FINAL_SHA=NOT_COMMITTED; TREE_SHA=NOT_COMMITTED; WORKTREE_CLEAN=NO; TEST_COUNT=7 targeted; TESTS=PASS; CHANGED_FILES=owner decision, application receipt, this comparison; SEALED_HOLDOUT_ACCESSED=NO; EXECUTION_CAPABILITY_ADDED=NO. SQLite database journal updated with a backed-up append-only decision. Original source and binary unchanged.
