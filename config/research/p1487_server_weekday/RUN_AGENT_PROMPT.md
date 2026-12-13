# Execute v1.487 broker-server calendar comparison

Continue the owner's requested current-terminal DEVELOPMENT backtests.
Read repository AGENTS.md, README, architecture, implementation guide, branching
policy, candidate ledger/OOS log, then this package README and run_contract.json.
If repository access is unavailable, use the staged authority_snapshot and
report that limitation. Never claim a post-hoc contract was preregistered.

Use v1.487, not v1.486. The correction is a broker-server weekday calendar:
InpWeekdaysOnlyServer=true blocks fresh submissions from Saturday 00:00 through
Monday 00:00 server time. No UTC conversion is involved in this weekday gate.
24-hour arms use InpUtcGateEnable=false. The separate restricted arms retain
the existing 13:00–17:00 UTC closed-bar-stamp session gate.

1. Verify artifact_manifest.json and protected_parents.json. Commit the exact
   research artifacts/contract before market evaluation and record the commit.
   Preserve unrelated changes and historical evidence. Verify terminal loadability;
   compile success alone is insufficient. If a rebuild is needed, preserve its
   predecessor, record target/compiler/dependency hashes, require 0 errors/warnings.
2. Record the owner's current-terminal testing instruction in an additive receipt.
   Ensure the tester is idle, preserve tester settings and use only local agents.
   Never restart/close the terminal, change account/global Algo Trading, touch
   chart EAs, place live orders or overwrite existing experts/presets/evidence.
3. Capture the selected symbol's exact identity and native daily quote/trade
   sessions. The supplied screenshot shows both 00:00–24:00 all seven days but
   omits the symbol name; bind the session export to BTCUSD and the broker/server.
   Do not invent a one-hour break or modify the symbol's sessions/history.
4. Install only the new v1_487 child and dependencies into its own research folder.
   Install the four supplied presets under their p1487_ filenames. Resolve the
   matching UTF-16LE BOM/CRLF INI templates with unique output paths. Preserve
   ShutdownTerminal=0; use no optimization, forward, remote or cloud runs.
5. Fixed settings: BTCUSD M5, Model=4, [2026.08.01,2026.10.01) broker dates,
   USD 10,000, leverage 1:500, risk 0.50%, magic 20261266, declared zero delay.
   VolSpread master remains OFF and inherited spread cap remains 12% in all arms.
6. Run ALL_DAYS first (existing UTC session enabled). Immediately export native
   XLSX plus machine-readable orders/deals and complete bounded journals before
   another launch. Reconcile its 13-trade recovered A baseline by actual trade
   fields, not aggregate totals or generated ticket numbers. Stop if parity drifts.
7. Then run ALL_DAYS_24H, WEEKDAYS_24H, and WEEKDAYS sequentially. Export native
   tables immediately after each run. No tuning, alternative-window search,
   additional optimization, OOS, holdout access or promotion is authorized.
8. Verify each actual input dump, dates/model, completion, WEEKDAY_SELFTEST PASS
   cases=4, inherited self-test PASS cases=11, zero evaluation errors and logical
   lifecycle closure. Audit actual new order submission timestamps in server time.
   Pending orders already placed may fill over weekends; existing position and
   pending-order management must continue. No forced Friday liquidation is added.
9. Decode logs by BOM and inspect complete run sections for real ticks absent,
   real ticks discarded, every tick generation used and no real ticks. Preserve
   and label mixed-tick evidence if found; do not claim Model=4 proves pure ticks.
10. Compare weekend exclusion within each schedule, then schedules within each
    weekday policy. Reconcile actual native P&L/costs, counts, PF, win rate and
    equity DD. Report R metrics only with initial-risk evidence. Unknown costs
    remain NOT_ESTIMABLE; don't subtract the old Sunday loss to invent a new result.
11. Preserve all raw exports, receipts, hashes, comparisons and before/after
    protected-file checks in a new timestamped evidence directory. Restore only
    tester settings actually changed. Keep DEVELOPMENT / NON-CANONICAL /
    edge_status=UNVERIFIED. Report runs actually completed and remaining gaps.

If tester controls/export are unavailable, report that exact capability gap;
do not launch a second terminal or manufacture execution receipts. No new market
run has been performed by the package-preparation session.
