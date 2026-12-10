# Accepted trade-management workflow — v1.488

Owner acceptance: “I accept your recommendations”, December 11, 2026
(Asia/Rangoon). This records the workflow and experiment order; it does not
change the existing baseline, authorize live trading or establish an edge.

## First: run the unchanged upgraded-EA baseline

Pinned preparation commit: `74fe55604178f42b785dc09bccddaf42ebf83815`.
Package: `config/research/p1488_pivot_ema_rsi_only/`.

- BTCUSD M5, all broker-server hours and days, under native broker sessions.
- Fixed existing DEVELOPMENT window: `[2026.08.01, 2026.10.01)` broker dates.
- USD 10,000, leverage 1:500, 0.50% risk target; actual planned risk can be lower
  after rounding volume down to permit an exact legal half-close.
- Daily pivot, price-average alignment and required RSI divergence entries.
- Define the protective exit before entry; never widen it to rescue a loss.
- One automatic position or waiting order at a time; no adding to a loser.
- Close half at the 1R threshold, attempt the planned BE adjustment, then trail
  the confirmed remaining half using ATR14 × 2 after the protection step.
- Keep the existing minimum improvement between stop updates. Record attempted
  and confirmed actions separately; costs and execution can change realized loss.
- Existing pending-order cancellation is the inherited 1.5R-away rule. A broader
  setup-invalidation rule or fixed expiry has NOT been added to this baseline.

Use the committed run contract and RUN_AGENT_PROMPT.md. Export native orders,
deals and report immediately after the run, with complete bounded journals.
Verify initial risk, partial volumes, actual BE/trail changes, costs, tick
fallback and protected-file identity. Keep DEVELOPMENT / NON-CANONICAL /
edge_status=UNVERIFIED. No old report substitutes for the new strategy's run.

## Second: separate follow-up experiments, after baseline evidence

1. **Daily loss control:** test a proposed -3R limit for stopping fresh entries.
   This is a research setting, not an established optimum or an account-loss
   guarantee. Before implementation, preregister how initial R, net costs,
   partial exits, broker-day attribution, realized/floating losses and outstanding
   pending orders are handled. Continue managing existing positions; do not add
   an unrequested forced liquidation. Compare against the immutable baseline.
2. **Stalled-trade exit:** measure how winners and losers develop over time.
   Then preregister one time-exit hypothesis, its threshold and permitted evidence
   window before evaluating that child. No minute threshold is selected yet.
3. Investigate fixed pending-order expiry or stronger setup invalidation as a
   separately declared change; do not silently combine it with either experiment.

Do not add all changes before measuring the baseline. A modification creates a
new strategy identity and its own fixed comparison. Schedule comparisons remain
separate from these trade-management experiments.

## Current execution state

The baseline compiled with zero errors/warnings and its recorded regression run
passed 1,974 tests with 23 skips. Those are implementation checks, not measured
trading performance. No baseline backtest has been launched by this session.

The last execution attempts found no MT5 tester connector, and both Windows
control routes reported a missing `codex app-server` path (os error 3). Execution
needs working tester controls or a manual Strategy Tester run; the owner is not
being asked to reauthorize the already requested backtest.

This acceptance changes no source, EX5, preset, initial run contract or historical
manifest. The companion JSON records their identities for verification.
