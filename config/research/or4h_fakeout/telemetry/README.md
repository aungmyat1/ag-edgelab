# Optional Live 5 quote telemetry

`BTCUSD_Spread_Session_Logger.mq5` v1.10 is an observation-only indicator, prepared from the supplied v1.00 idea with the corrections below. It compiled cleanly with the retained research MetaEditor (X64 Regular). [Build receipt](build_receipt.json) pins source, EX5 and log outside git. **Not installed, not attached, no runtime capture claimed.** Compilation and source checks do not establish runtime CSV correctness or coverage.

The main OR4H EA, its preset and its binary remain unchanged. No chart EA or live permission was changed for this preparation.

## Preconditions and meaning

- Exact BTCUSD chart, expected server VTMarkets-Live 5, real account, USD account/profit currency. Context is checked on init and each calculation callback. It refuses Strategy Tester context and never invents historical ticks from chart bars.
- No trading calls, trade library, symbol selection, network/DLL call or account identifier/name export. It does not need Algo Trading enabled; do not change live trading permissions to run telemetry.
- OnCalculate reads the current SymbolInfoTick snapshot. The default minimum write interval is 1,000 ms, with millisecond/quote deduplication. Even interval zero cannot guarantee every quote update: callbacks can coalesce and disconnects lose observations. Resulting distributions are sampled observations, not a complete or necessarily time-weighted tick archive.
- Each row records observed TimeGMT as an explicitly named observation label alongside raw native quote/server timestamps. TimeGMT is not an independently attested UTC conversion of quote epochs. Preserve both clocks; derive UTC/session offsets only from separately bound clock evidence.
- Session start is fixed 07:00 broker clock. Midnight–07:00 belongs to the **previous** session's POST_RANGE phase; it is not a new day's pre-range trading blackout. No UTC or New York session assumptions are introduced.
- Actual point, tick size, loss tick value and contract size must be finite/positive. Missing properties skip the sample, without `_Point`, one-BTC or other fallback assumptions. USD valuation uses the explicitly checked USD account/profit context.

## Files and lifecycle

CSV files go into the attached terminal's MQL5/Files, not the repository. A per-instance capture ID, quote-date rotation and collision suffix avoid reusing an earlier filename under the intended single-terminal lifecycle. Existing logs are not appended to or repaired. Failed opens/writes are reported. No weekend or market-open filter silently discards wide spreads.

CSV schema: OR4H_QUOTE_SAMPLE_V1. Includes capture ID, observed GMT label, quote timestamp/milliseconds, broker session start/phase, server, real/demo mode, account currency, symbol, point/tick/value/contract, bid/ask and spread in points, price units, USD per lot and USD per 0.10 lot. Log gaps remain unknown, not zero-spread observations.

Before any optional deployment, use a deliberate manual or separately authorized attachment workflow on a clearly identified chart, without replacing its EA. Verify first rows, date rotation, disconnect/reconnect behavior and file hashes; record the actual sample coverage. Do not leave a machine unattended merely to meet coverage targets. Nothing was attached by this implementation task.

## Live binding and stress adapter

The strategy-local [friction_binding.live5.json](../friction_binding.live5.json) derives from the four hash-verified native Live 5 artifacts. Observed zero fee/commission is scoped to the captured account/deals; future commission schedule remains null. The 8,900-update, 30-minute spread distribution is a total-spread reference, not a historically representative live model.

`live5_friction.py` optionally evaluates complete explicit per-position assumptions against `canonical_trades.jsonl`. The assumptions JSON must map every exact trade_id to contract_size_btc, live_entry_spread_per_btc, live_exit_spread_per_btc, embedded_roundtrip_spread_usd, embedded_slippage_usd, extra_slippage_usd, target_commission_roundtrip_usd and extra_financing_cost_usd. Unknown values raise instead of becoming zero. Its CLI requires the full 92-position baseline.

Round-trip target spread uses **half the spread at entry plus half at exit**, relative to a common mid-price benchmark, times actual lots/contract. Embedded-spread measurement must use the same benchmark. The declared conservative diagnostic gives no credit for cheaper spreads/commission. At 1x, it subtracts only positive spread/commission differences and explicitly additional slippage/financing costs. At 1.25x/1.5x it adds the multiplier increment on the full effective modeled debit components, including commission, and preserves already-embedded baseline costs once. Financing credits/rebates are not converted to debits with abs().

Results are conditional fixed-fill DEVELOPMENT sensitivity. They are not canonical production friction evidence, not proof of slippage, not a native execution-delay replay and not an OOS evaluation. No actual stress result is emitted while required inputs are missing. A canonical authority-backed adapter still must resolve provenance and recompute evidence before verification.

Source attachments remain external and their hashes are in the build receipt. Corrections include daily file rotation, provenance, explicit valuation failures, no SymbolSelect mutation, consistent session ownership, safer duplicates and no historical-tick claim.
