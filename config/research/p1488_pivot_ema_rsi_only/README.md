# v1.488 Pivot / EMA / RSI only — first upgraded-EA test

Implementation compiled; FIRST BACKTEST NOT_RUN. Edge status UNVERIFIED.
This is a new research identity, not a continuation of old profit results.
All older sources, binaries, presets, evidence and live setup are preserved.

## Owner-selected rules

| Stage | This build |
| --- | --- |
| Direction | Existing H1 EMA50 check plus execution-chart EMA21/55/100 alignment |
| Location | Daily Classic Pivot PP/S1/S2/R1/R2 interaction |
| Confirmation | Required closed-bar RSI14 divergence plus RSI range checks |
| Entry | Limit order at the daily pivot; no sweep route, no market route, no non-pivot retrace fallback |
| Initial stop | Beyond the latest divergence signal candle's extreme, with the inherited 30-point buffer |
| Partial | Close exactly half of the initial position at the 1R threshold, subject to execution |
| Breakeven | Trigger at 1R; try entry plus the existing spread/point buffer, subject to broker distances |
| Runner | ATR14 × 2 trailing, only after confirmed half-volume remaining and the BE step |

The RSI divergence comparison uses closed historical swings. The new extreme
is the signal candle's low (buy) or high (sell); this precisely defines the
selected swing-invalidation stop rather than inventing a different pivot stop.
The earlier swing price no longer replaces the daily pivot as the order price.

The H1 extra three-average gate, EXP5 and prior-day quiet-market gate are OFF.
The separate candle-range/15% spread research module is not included. No Asian
session sweep strategy, immediate BE rule or 3R–5R holding rule is imported.
The inherited EA's own daily-level take-profit selection / 3R fallback remains;
that is not a new session-strategy target rule.

## First run, before schedule comparisons

- BTCUSD M5, all broker server hours, every day including weekends.
- Broker-date window `[2026.08.01 00:00, 2026.10.01 00:00)`.
- Model=4, USD 10,000 deposit, leverage 1:500, risk target/cap 0.50%.
- Research magic 20261266, optimization/forward/remote/cloud agents OFF.
- Declared zero execution delay, not measured latency.
- RSI range 35–65, ATR period 14 and trailing distance 2 ATR are inherited
  starting settings, not demonstrated optimal parameters.
- Existing spread-to-stop maximum 12%, account-capacity and broker-stop checks.

The first run has no discretionary UTC session or weekday gate. "All hours"
means eligibility, not guaranteed trades: native broker sessions still apply.
The supplied session screenshot shows Quotes/Trade 00:00–24:00 all seven days;
the runner must bind a native specification export to BTCUSD and the broker.
Do not add a hypothetical one-hour break.

## Exact-half and runner safeguards

Initial volume is floored to an even number of legal broker volume steps.
Examples at step/minimum 0.01: 0.31 becomes 0.30; 0.02 can split into two 0.01
halves; 0.01 is rejected. This can reduce actual planned risk below 0.50%.
It never rounds the position upward to force a trade.

Only the advanced management route is permitted at init. The partial request
must have a successful trade return code; the ATR runner additionally checks
observed remaining volume equals half the recorded original volume and that
the BE step is marked complete. Native history must confirm actual execution.
No partial or BE action guarantees an exact realized price or zero net loss.

`InpEnsureNetProfit=false` intentionally keeps the price-distance milestone at
1R instead of adding a spread/point offset to the trigger. It does not assert
that fees are absent; the protective BE price retains the inherited buffer.

## Identity and implementation

Parent: v1.483 source SHA-256
`750e911604a9c8ec8b5b1f56ec8bae23cdeef5b78e79aed200b24e9006453b6a`.
Child: `PivotEmaRsiScalper_v1488_PivotOnlyResearch.mq5`.
Strategy ID: `P1488_M5_PIVOT_EMA_RSI_DIV_50_ATR_V1`.

`prepare.py` reconstructs the child and explicit preset from the pinned source
and optional-M5 preset. `preset_changes.json` records every parameter override.
The sweep entry function is removed; init requires mandatory divergence and
all selected management switches. Live execution, manual entry, optimization,
forward runs, non-M5 and non-hedging account modes are rejected.

The compile log records AVX2 + FMA3 with zero errors/warnings. Five native
split-size fixtures are compiled into initialization, not yet executed here.
Python tests validate route exclusion, mandatory inputs, exact-half safeguards
and safe template encoding; they do not establish native numerical parity.
Physical indicator release cannot be proven in Strategy Tester.

## Execution blocker and handoff

No MT5 tester connector is exposed in this session. Both Windows-control
routes failed with: `failed to launch codex app-server: The system cannot
find the path specified. (os error 3)`. A browser inventory additionally
reported its access host unavailable. The terminal was not restarted and
no second terminal was launched as a workaround.

The source, compiled binary, preset, safe UTF-16LE BOM/CRLF INI template,
contract, run prompt, authority snapshots, build receipt and hash manifest are
staged together under the Common/Files handoff identified by the manifest.
Use RUN_AGENT_PROMPT.md with a working MT5 tester connector/control session,
or load the named preset manually in the current Strategy Tester. Do not attach
this research EA to a live chart. The current-terminal preference is retained.

Export native orders/deals immediately after the first run, retain complete
bounded journals, audit fallback and verify actual partial/BE/trailing behavior.
Profit, expectancy, PF, trades, drawdown and R metrics remain unmeasured here.
Do not substitute the old v1.432/v1.483/v1.487 reports for this strategy.

No schedule sweep, parameter tuning, longer-window search, OOS, sealed holdout
access or promotion is part of this first baseline test.
