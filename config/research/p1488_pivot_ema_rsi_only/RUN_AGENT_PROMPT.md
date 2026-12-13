# Run the upgraded PivotEmaRsiScalper first

The owner selected ONLY the PivotEmaRsiScalper rules: Daily Classic Pivots,
EMA alignment, mandatory RSI divergence, 50% at 1R, BE at 1R and ATR runner.
Run the new v1.488 baseline first. Do not run the older cash-trailing EA,
session-sweep strategy or four-arm calendar experiment instead.

Read AGENTS.md, repository README, architecture, implementation guide, branching
policy and governance ledger/OOS log. Read this package README, run_contract.json,
build receipt, preset changes and manifest. If repository access is unavailable,
use the staged authority_snapshot and disclose its snapshot identity.

1. Verify every artifact hash and protected-parent hash. Commit the exact new
   source, preset and preregistration before market evaluation and pin its commit
   in the run receipt. Preserve unrelated worktree changes; do not push.
2. Use the current MT5 terminal's Strategy Tester, consistent with owner direction.
   Record this first-run authorization as an additive exception receipt. Verify
   no unrelated tester job is active. Preserve tester settings before changes.
   Never restart/close the terminal, change account/global Algo Trading, attach
   chart EAs, touch live orders/positions or overwrite historical evidence.
3. Install only this new child in Experts/Research_Releases/P148_SpecA/v1_488.
   Install the preset as p1488_FIRST_M5_ALL_HOURS.set. Verify loadability.
   If recompilation is needed, preserve the packaged binary, record the exact
   compiler/target/dependencies/new hash and require zero errors and warnings.
4. Run BTCUSD M5, Model=4, broker dates [2026.08.01,2026.10.01), deposit USD
   10,000, leverage 1:500, risk target 0.50%, magic 20261266, declared zero delay.
   Optimization, forward, remote/cloud agents OFF; ShutdownTerminal=0.
   Use the exact supplied preset. No weekday exclusion or discretionary session
   window applies to this first run. Confirm the actual native BTCUSD sessions.
5. Capture the actual full input dump and PIVOT_ONLY_SELFTEST PASS cases=5.
   Confirm only AUTO_PIVOT_EMA_RSI_DIV entry tags. The sweep route was removed;
   EXP5 and the prior-day quiet-market gate are disabled. Source/preset identity
   must match this build, not an older similarly named expert.
6. Preserve the complete bounded tester/agent journals and audit real ticks
   absent/discarded, every tick generation used and no real ticks. Decode BOM
   correctly. Model=4 alone is not pure-real-tick proof. If fallback occurs,
   retain and label the run; don't silently substitute a different date window.
7. Export the native report and all order/deal tables IMMEDIATELY after completion.
   Keep the original XLSX and machine-readable conversion, hashes and timestamps.
   Count closed positions separately from deals because partial exits add deals.
8. Verify entry orders are at Daily Classic Pivot levels and stops beyond the
   signal divergence extreme. Audit initial risk per position. Verify initial
   sizes permit equal halves, actual first reduction is 50%, triggers correspond
   to 1R, BE attempts and remaining-half ATR trailing. Distinguish thresholds
   from actual execution prices, failures, broker constraints and gaps. Fewer
   than 30 closed positions is a sample limitation, not an engineering failure.
9. Report P&L, costs, win rate, PF, equity DD, order/position/deal counts, signal
   and modification diagnostics. Reconcile native deals/cash movements. R metrics
   need actual initial cash risk; undocumented costs remain NOT_ESTIMABLE.
10. Write a new timestamped evidence folder and manifest, verify protected files
    after the run and restore only tester settings actually changed. Keep
    DEVELOPMENT / OWNER-AUTHORIZED CURRENT-TERMINAL / NON-CANONICAL /
    edge_status=UNVERIFIED. No optimization, schedules sweep, OOS or promotion.

If controls are unavailable, stop before launch and report the concrete error.
Do not launch a separate terminal, repair security settings or invent results.
