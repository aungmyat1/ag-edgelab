# v1.491 exploratory DEVELOPMENT backtest — 2026-12-13

**Completed normally; native result is a loss. PRELIMINARY_EXPLORATORY / UNVERIFIED / NON_PROMOTABLE.** This is an exposed-window research observation, not an edge verdict. One launch consumed, zero remaining, zero retries. No rerun occurred.

## Native observed metrics

| Metric | Result |
|---|---:|
| Initial / final native-reported USD balance | 10,000.00 / 9,835.64 |
| Native-reported net profit | -164.36 (-1.6436%) |
| Native rounded profit factor | 0.34 |
| Native UI gross profit / gross loss | 85.97 / -250.33 |
| Maximum balance drawdown | 225.37 (2.24%) |
| Maximum equity drawdown | 252.00 (2.50%) |
| Accepted entries in full agent log | 8 |
| Unique native trading deal-done lines | 19: 8 entries and 11 exits, including partial closures |
| Signal / attempt counts | 16 / 16 |
| Partial-close requests done | 3 |
| Native history quality / ticks / bars | 100% / 8,081,506 / 17,225 |
| Native test time / synchronization-inclusive time | 11.740 s / 25.642 s |

The UI Total Trades field was not directly exported/read; do not substitute entry count, exit-deal count or a derived value for that field. Deal JSON is an extraction of native log events, not a native XLSX Deals table and not an independent cash/position reconciliation. Native USD labels are preserved without asserting historical economic accuracy.

## Applied settings and execution

Existing `PivotEmaRsiScalper_v1491_IndicatorMarketResearch.ex5`, existing r2 preset and existing P1491.ini were used unchanged. No compile occurred. Settings: VTMarkets-Demo, BTCUSD M5, [2026-08-01 00:00,2026-10-01 00:00) broker-server, real ticks, USD 10,000, **requested and log-observed leverage 1:500**, zero configured execution delay, no optimization/forward/cloud/remote agents. The unchanged INI requested 1:500; no silent substitution to 1:100 was made.

The interactive terminal repeatedly stopped responding during configuration loading. The single native /config launch therefore used the already-existing dedicated research installation `C:/Users/aungp/AppData/Local/EdgeLab/MT5Research/terminal64.exe`, portable mode and its inspected empty `SCALPING_RESEARCH_EMPTY` profile, already configured for the same VTMarkets-Demo account. The exact original inputs were copied into its expected relative directories with equality checks. No restart or chart/account trading-control change was made to the interactive installation. `execution_binding.json` pins this environment change and executable hash. This is an environment-disclosed exploratory run, not parity with the earlier terminal campaign.

An exclusive-create `launch_consumption.json` was recorded immediately before the sole process launch. Native journal confirms the exact expert, dates, real ticks, 1:500, final balance, test passed and thread finished. Full tester, terminal and agent logs and new-run slices are preserved. Prestart prefixes were rehashed unchanged. The complete agent log contains all 16 attempt events, unlike the truncated forwarded journal lines; 8 accepted request deal IDs bind to the extracted native deal events. This does not independently certify every EA management claim.

## Limitations and explicit assumptions

- **UNVERIFIED_ASSUMPTION:** historical UTC/NY clock authority is `not available`; these are broker-server dates, with no verified NY alignment claim.
- **UNVERIFIED_ASSUMPTION:** historical effective crypto leverage/margin tiers are `not available`; tester account leverage observation is not effective instrument margin authority.
- **UNVERIFIED_ASSUMPTION:** historical spread/commission/swap applicability is `not available`. Fee columns were not exported; no zero-cost claim is manufactured.
- Post-run native config records `PipsCalculation=0`, while a post-run UI snapshot appeared to show the checkbox checked. Persisted settings and that UI observation are retained as an unresolved post-run-state discrepancy. No inference about an unrecorded applied cache flag, no economic verification claim and no corrective rerun is made.
- Native HTM/XLSX and sampled equity/deposit-load CSV exports are **not available**. Export UI repeatedly froze; final recovery reported `computer-use request timed out: activate_window`. Native `.tst` cache, full logs, preserved statistics image and log-extracted deal JSON remain available. The cache has not been decoded as a native report table. No equity series was reconstructed.
- Account-specific historical specs and independent broker economic authority were not reconstructed or fabricated. Best-effort exploratory scope explicitly permits these limitations; the result is not promotable.

## Evidence locations and pins

Bundle root: `C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_P1491_Exploratory/P1491_EXP_DEV_20261213T160433Z/`.

| Input file snapshot in bundle | SHA-256 |
|---|---|
| PivotEmaRsiScalper_v1491_IndicatorMarketResearch.mq5 | `1f784e5164e58e7f4b2f4ddecde30e58aed82469096ebeb66befdda5ff22ea28` |
| PivotEmaRsiScalper_v1491_IndicatorMarketResearch.ex5 | `3d1d4a40687aaa2d72404ccdf23812f7e4d8778c6b871dcd91932606653f9f77` |
| P1489_AttemptTrace.mqh | `55d495963f36fed51d76d9961fefcf6703bd871a1f57470ce5d8dfbb44480d8d` |
| p1491_M5_MARKET_r2.set | `301c7e0b1667659f9c72807b16b004f4b25edc6032a2bb30ce88c246e390525f` |
| P1491.ini | `b5667aca27beea0d211c847e8dcfb68b437527ddc52bc6459305fe7f8ed34c0c` |

`result.json` records metrics/limitations. `FINAL_MANIFEST.json` and detached `FINAL_MANIFEST.sha256` pin all inputs, logs, cache, extracted deal events, screenshot and reporting receipts, excluding only the manifest/checksum themselves. `research_full_0.log`, `research_full_1.log`, `research_full_2.log` are tester/terminal/agent logs respectively. `native_statistics_observed.png` is an unedited prior native UI capture, not a generated report. `native_deal_events_from_agent_log.json` retains raw source lines and their source hash. `applied_tester_section.ini` is the extracted post-run native Tester section, not a rewritten input file.

The local SQLite catalog receives a run-bound preliminary observation with explicit metric definitions and evidence pins, without altering earlier inventory or authoritative candidate/OOS verdicts.

## Completion and next task

Authorized exploratory run COMPLETE; capture COMPLETE WITH DECLARED EXPORT LIMITATIONS. Source/binary/helper/preset/config hashes rechecked unchanged. NY4H was not launched; P1490 remains quarantined; prospective 2027 OOS, live/STP promotion and new performance launches remain blocked. No broker order action was taken by the agent; native tester simulations are separate from account orders.

Next task: review the preserved negative DEVELOPMENT result offline, particularly the 8 accepted entries/11 exit events and cost/configuration limitations. No next run, optimization or OOS is authorized by this result. Objective remains UNVERIFIED, production verdict NOT_ISSUED; this negative small sample is not a production NO_EDGE verdict.
