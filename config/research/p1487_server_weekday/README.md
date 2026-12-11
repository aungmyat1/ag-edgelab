# M5 v1.487 broker-server weekday comparison

Status: PREPARATION; no new backtests launched. Edge status UNVERIFIED.
This is a new tester-only child. The prior v1.486 UTC-weekday package and all
pinned/live strategies are preserved.

## Time basis

The weekday gate reads `TimeCurrent()` directly as broker server time.
Monday 00:00 inclusive through Saturday 00:00 exclusive permits new submissions.
Saturday and Sunday block new submissions. No UTC conversion, local-PC clock,
fixed offset or DST calculation is used by this weekday gate.

24-hour eligibility is each server calendar day from 00:00 to the next 00:00.
It does not assume a 23-hour broker session. The runner must export the actual
BTCUSD quote/trading sessions by weekday before testing. Broker closures and
other strategy conditions still apply.

The separate restricted-session comparison retains the inherited 13:00?17:00
**UTC closed-bar-stamp** gate. It is explicitly not 13:00?17:00 broker time.
Only that existing session gate uses the inherited broker-to-UTC model.

| Arm | InpWeekdaysOnlyServer | InpUtcGateEnable | Eligibility |
| --- | --- | --- | --- |
| ALL_DAYS | false | true | All days; existing 13:00?17:00 UTC gate |
| WEEKDAYS | true | true | Server weekdays; existing 13:00?17:00 UTC gate |
| ALL_DAYS_24H | false | false | All server days, 24 hours |
| WEEKDAYS_24H | true | false | Server Monday?Friday, 24 hours |

All four retain VolSpread master OFF, the inherited 12% spread-to-stop cap,
0.50% risk, magic 20261266 and the same parent entry/exit logic.
The new weekday input is InpWeekdaysOnlyServer, not InpWeekdaysOnlyUtc.

Pending-order management and open-position management still run first every
tick. Existing pending orders may fill during weekends; no new weekend
cancellation or forced Friday liquidation is introduced. This tests weekday
**submissions**, not zero weekend exposure.

## Known history and limits

`weekend_attribution_server.json` describes the recovered 13-trade A capture.
It uses native server timestamps and reconciles round-trip P&L to deal rows.
It is a historical partition, not a new weekday-only simulation. The available
history contains only one weekend trade; no improvement or promotion is proven.
Spread-at-submission and equity-drawdown attribution are not inferred from
closed-trade totals. Recorded commission/swap zeros do not establish future costs.

## Build and handoff

Use the source/dependency/preset hashes and nominated AVX2 binary in
artifact_manifest.json. Compile success does not prove terminal loadability.
Four native server-calendar boundary cases and eleven inherited ATR rule cases
must pass at tester init. No claim of their runtime execution is made yet.
The preparation scripts do not launch a terminal or touch live settings.

## Execute the four-arm comparison

Follow RUN_AGENT_PROMPT.md and run_contract.json. Use unique files and current
terminal tester authorization; never restart the terminal, alter live charts,
orders, credentials or global Algo Trading. Keep the exact Model=4 DEVELOPMENT
window [2026.08.01, 2026.10.01), USD 10,000, leverage 1:500 and zero-delay assumption.

Run ALL_DAYS first and export native orders/deals immediately. Reconcile it
against recovered baseline A before continuing. Then run WEEKDAYS, ALL_DAYS_24H
and WEEKDAYS_24H, exporting each before the next launch. Compare weekends
within each schedule, and schedules within each weekday policy.

Verify actual loaded inputs, completed runs, dates, Model=4, self-tests,
weekday submission timestamps, counter/lifecycle logs and all tick-fallback
phrases. Model=4 or matching tick counts alone do not prove pure real ticks.
Retain and label any mixed-tick run; do not substitute windows based on outcomes.

Report native recorded P&L, costs, trades, win rate, PF and equity drawdown.
Initial-risk/R expectancy or economic costs without authority remain
NOT_ESTIMABLE. No tuning, OOS or sealed holdout access, promotion or live orders.
