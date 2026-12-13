# Read-only blocker diagnostics — 2026-12-11

**Full-verification readiness: INSUFFICIENT_EVIDENCE. edge_status remains UNVERIFIED.** This is a readiness assessment, not a production verifier verdict. Sprint 2 and Sprint 3 stay on hold. No new strategy backtest, optimization, OOS open, EA change, broker order, account switch, terminal restart or cache deletion occurred.

## Tick retrieval recovered; exact gaps remain

Official SDK 5.0.6231 attached explicitly to the retained research runtime, native build 6380. Connection was active, BTCUSD selected/visible, maxbars 100,000; disk had approximately 22 GB free. These observations do not prove all server retention or cache-write permissions.

| Probe, in the original SDK numeric/model labels | API result |
| --- | --- |
| Recent one-minute BTCUSD quote window | 165 valid-range ticks |
| 2026.08.02 04:15–04:16 control | 125 ticks; integer and UTC-aware datetime requests produce identical underlying arrays |
| 2026.08.15 [07:00,11:00) | Successful empty response, 0 ticks returned |
| 2026.08.29 [07:00,11:00) | 2,455 valid-range ticks, all confined to 07:00–07:59:59; 12 nonempty M5 bins |
| M1 control, integer and datetime bounds | Both return an out-of-request-range October timestamp; both rejected |

Raw compressed arrays and request bounds are retained. August 29's tick bins agree with its twelve available opening-range M5 bars; August 15's empty response agrees with its zero available opening-range M5 bars. Gap behavior is now directly observed through successful bounded tick requests, not inferred from an API failure. A successful empty response is not proof of permanent broker archive deletion or the exact cause of the feed gap.

The earlier full-day `Terminal: Call failed` is **not reproduced by these bounded requests**. Root cause remains undetermined. Integer timestamp conversion is not proved to be the fix: the paired datetime request succeeds too. No SDK upgrade, cache rewrite or synthetic replacement was needed. Do not extrapolate these two windows to complete baseline tick certification.

Future queries should be small, explicitly bounded, validate every returned timestamp and persist each response before continuing. The diagnostic runner timeboxes each independent worker at 40 seconds and refuses to overwrite a probe capture. Workers do not issue trading or symbol-selection calls. Native history synchronization can continue after a timed-out worker.

## Standard STP live costs remain unverified

The observed account is **VTMarkets-Demo**, trade_mode=0. This does not establish a Standard STP live product tier. The existing live installation was not launched: opening it could activate pre-existing chart EAs. No account was switched or signed in by this work.

Current **demo-only** BTCUSD snapshot: contract size 1 BTC, point/tick size 0.01, tick value 0.01, volume min/step 0.01, max 100, floating spread, stop/freeze level 0, raw swap mode 5, long swap -20, short 0, rollover3days 5. These raw swap fields are not translated into annual-percent, points or cash units without matching terminal-mode authority. They are not historical or live-cost evidence, and per-day rollover multipliers were unavailable in this SDK snapshot.

Recent demo quote-update-weighted spread over one minute: median 17.04 price units, p95 17.11, max 17.12. This is not a representative live Standard STP distribution across sessions, weekends and rollover. Spread price units must be converted through volume and contract size; they cannot be compared directly with a 3.47 USD-per-position cushion.

The [published VT Markets commission guidance](https://get.vtmarkets.help/hc/en-us/articles/37317570987545-How-are-trading-commissions-charged-on-VT-Markets) does not resolve the account-specific BTCUSD commission gap from the inspected product table. No generic FX zero-commission row is substituted. Pending live commission, swap, representative spread and measured/bounded slippage values are explicitly **null**, not zero, in `standard_stp_live_cost_binding.pending.json`.

## Execution-guard correction

Current native research snapshot reports `trade_allowed=true` and `tradeapi_disabled=false`. It therefore does **not** confirm previous blanket statements that research live trading was disabled. Earlier startup INI requests are not proof of platform-wide enforcement. This observation describes current state; it does not establish the flags at the time of earlier runs.

No trading API call occurred, no chart EA was attached, and the research EA's tester-only source guard remains unchanged. No terminal settings were changed to conceal or repair this discrepancy. Any future execution step must first establish its intended safeguards independently; read-only diagnostics do not grant broker execution authority.

## Decision and required evidence

Hold broader replay, delay backtests and OOS. The existing 95% interval crosses zero and remains a DEVELOPMENT diagnostic. Missing live costs cannot justify either EDGE_VERIFIED or an economic NO_EDGE finding.

To unblock cost qualification, obtain an account-tier/venue-bound BTCUSD specification, explicit commission terms, swap unit/multipliers, representative bid/ask data and a justified latency/slippage bound. Existing historical demo financing remains recorded once; no current swap schedule is retrofitted over it. Resolve invalid M1 responses before relying on them, and verify the research execution guard before future execution.

Evidence: `Common\Files\EdgeLab_OR4H_Blocker_Diagnostics\R_20261211_READONLY_V1`; 24 files independently hash-verified. Original Sprint 1 and baseline bundles remain unchanged. [Machine-readable status](blocker_status.json). Validation: 48 targeted checks pass, including failed/empty/out-of-range tick distinctions, quote sanitation and a read-only API-surface check.
