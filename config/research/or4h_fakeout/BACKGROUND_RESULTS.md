# Completed background comparison

DEVELOPMENT / OWNER-AUTHORIZED ISOLATED TERMINAL / NON-CANONICAL / edge_status=UNVERIFIED.

BTCUSD M5, [2026.08.01, 2026.10.01), USD 10,000, leverage 1:500, risk 0.5%, Model 4, zero execution delay, all broker days. OR4H uses the fixed broker-server 07:00 opening-range clock. No NY/DST conversion.

| Arm | Net USD | PF | Closed positions | Equity DD |
| --- | ---: | ---: | ---: | ---: |
| P1489 pivot-limit control | -41.22 | 0.73 | 5 | 2.01% |
| P1490 divergence market | -132.83 | 0.60 | 12 | 2.77% |
| P1491 RSI recovery market | -164.36 | 0.34 | 8 | 2.50% |
| OR4H fixed-clock fakeout | +319.66 | 1.11 | 92 | 7.74% |

Control and OR4H completed through native startup INI execution in the retained isolated terminal, with hidden launches and automatic shutdown. The control reproduces the sealed baseline's full trade sequence, entry plans and metrics. P1490/P1491 results reuse the independently hash-verified 36-file previous comparison; they were not rerun in this batch. Native API run IDs are unavailable through this execution route.

OR4H cash and volume reconcile: 184 trading deals, 92 closed positions, raw price PnL +362.61, swap -42.95, commission 0.00, net +319.66. All 92 accepted order IDs bind to native positions; logged planned risk stays within budget and spread/stop stays within 12%. Nine native self-tests pass. The strict funnel closes at 127 candidates = 35 spread rejections + 92 accepted requests. Ten entries occurred on weekends.

All 60 recorded opening ranges match a later read-only native M5 high/low crosscheck across 48 contiguous bars. Two additional sessions failed closed on unavailable range history: August 15 and August 29. The later read also has incomplete ranges (0 and 12 bars respectively). The 312 retry messages represent two sessions, not 312 skipped days; their underlying cause is undetermined.

Native reports label history 100% real ticks and both new runs report 8,081,506 ticks / 17,225 bars. The bounded decoded OR4H audit matches no fallback disclosure. This is not independent certification of tick completeness: the missing opening-range bars remain disclosed.

OR4H has the highest net profit on this window and substantially higher drawdown. Entry and exit rules differ simultaneously from the Pivot family, so this is a strategy-family comparison. This short DEVELOPMENT result establishes no durable edge, promotion eligibility, or Bybit-perpetual performance. Observed zero commission is not a measured Bybit fee model.

Runtime repair moved the existing installation out of MT5's Common/Files execution sandbox to `C:\Users\aungp\AppData\Local\EdgeLab\MT5Research`, verifying all 816 files unchanged. No fourth terminal was created. Main-terminal charts and settings were not changed. Research execution allowed tester EAs while live trading and DLL imports remained disabled. The control short-name EX5 is an exact binary copy, not a rebuild.

Evidence: `C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\EdgeLab_OR4H_Isolated_Execution\R_20261211T054051Z`. Final manifest independently reverified 52 files. Machine-readable result: [background_execution_final.json](background_execution_final.json). Original failed-start and staging receipts remain historical; final status supersedes them for execution outcome only.
