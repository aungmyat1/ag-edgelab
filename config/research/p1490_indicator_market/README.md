# Indicator market-entry research comparison

Two tester-only children of P1489; backtests NOT_RUN. edge_status=UNVERIFIED.

| Arm | Identity | Change |
| --- | --- | --- |
| Control | P1489_M5_OBSERVATION_CHILD_OF_P1488_V1 | Unchanged pivot-limit/divergence parent |
| Execution | P1490_M5_DIV_MARKET_V1 | Original signal detector; market entry on first available tick after detection, one attempt, current-entry stop geometry and TP |
| Recovery | P1491_M5_RSI_RECOVERY_MARKET_V1 | P1490 execution; replaces divergence plus RSI band with RSI14 recovery and strict pivot touch/reclaim |

P1491 buys when shift-2 RSI <=40 and shift-1 RSI >40; sells when shift-2 RSI >=60 and shift-1 RSI <60. The completed signal candle must span a positive daily Classic pivot and close strictly above it for buys, below it for sells. If several qualify, select nearest to close; ties use S2,S1,PP,R1,R2 order. No bullish/bearish candle-colour requirement is added. H1 closed price versus EMA50 and M5 EMA21/55/100 alignment remain. The inherited 35–65 band is disabled only for P1491: applying it would be an additional unrequested rule. Thresholds are hypotheses, not optimized settings.

P1490 intentionally preserves the old detector exactly, including its tolerant pivot interaction and divergence conditions. Thus recovery versus execution is a declared trigger/location bundle, not an isolated causal estimate of RSI. Control versus execution includes removal of delayed retries and market-price-based TP; report the execution bundle honestly.

Both children preserve risk sizing, 12% spread-to-stop check, legal 50/50 sizing, 50% partial at1R, buffered BE, ATR14x2 runner and management ordering. Initial stop remains signal-candle extreme plus30 points. Market stop geometry is checked against the first available quote; invalid geometry is rejected, never widened to force entry. TP uses the same nearest qualifying pivot/min1.5R/3R fallback algorithm, recalculated from requested market entry. Actual fills can change realized risk; no exact fill or risk guarantee is asserted.

All broker-server hours and days, including weekends where tradable. No added time gate. Common magic20261266 is deliberately retained for comparison; arms run sequentially inside Strategy Tester only, never on charts. M5 only, hedge-mode tester, no optimization/forward/live/demo route. Parents are never rebuilt/replaced for this package.

`prepare.py` verifies the pinned parent, builds complete sources/presets/UTF-16LE BOM CRLF INIs under ignored `generated/`, and verifies exact parent equality of risk, open-position management, pending management and OnTick. Generated sources/binaries are externalized into the Common handoff named in `preparation_receipt.json`; source_manifest.json pins reproducible outputs. Build receipt pins compiler and binaries. Twelve native threshold/pivot boundary checks run at child initialization; compilation does not mean these native checks have run. Python regression tests check isolation, closed-bar indexing and execution safeguards.

Run only the existing DEVELOPMENT window BTCUSD M5 [2026.08.01,2026.10.01), Model4, USD10000, 1:500, declared zero execution delay. No new window or threshold search. Three arms maximum, with one conditional identical repeat only if operational capture fails; record all failures. Commit contract before evaluation. See RUN_AGENT_PROMPT.md.

Native full tester-agent logs must be captured, not only forwarded terminal journals. Existing P1489 trace auditor can check trace closure for all arms; its parent trade-parity option applies only to control. Child trade equality is not expected. Native orders/deals and actual positions remain fill evidence, not the API Boolean alone. Keep zero commission/swap observations distinct from independently established real trading costs. No promotion or profitability claim from this short DEVELOPMENT comparison.
