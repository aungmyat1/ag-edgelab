# Sprint 1 continuation — spread decomposition and live coverage

2026-12-11. R1 EA source/binary/preset unchanged. No strategy backtest, optimization or OOS evaluation. Broker calls are readers only; the live trade manager, charts, settings and orders were not modified. Live 5 was initially closed and was not launched by this work; the owner reopened it before live sampling.

## Baseline spread decomposition

Preregistered [baseline audit contract](BASELINE_QUOTE_AUDIT_CONTRACT.json), commit `94ee2d7`, before archival quote queries. All 92 known baseline positions were retained; no winning/losing subset selected.

- Entry spreads recovered uniquely on the verified 0.01 price grid by inverting the logged 8-decimal spread/stop percentage and its rounding interval: **16.94–17.12 price units per BTC**.
- Requested and filled entry prices match on all 92 positions in this zero-delay native baseline. This does not establish a live slippage bound.
- Every exit has same-second archive quotes matching its executable-side fill price. In each of the 92 cases, all matching quotes have the same spread. Native deal timestamps lack milliseconds, so the archive matching remains a **conditional reference reconstruction**, not a uniquely identified tester tick.
- July/August/September original tick-cache hashes match their staging pins both before and after all 92 queries. Original baseline manifest files were verified before reading.
- Under the common mid-price benchmark, half the entry spread plus half the exit spread, times actual volume/one-BTC contract, reconstructs **279.07750 USD** of embedded spread. It is already in the original fills and must not be subtracted again.

| Total-spread reference per BTC | Extra spread debit across 92 positions | Remaining net before additional execution costs |
| --- | ---: | ---: |
| 17.03 | 0.24810 USD | +319.41190 USD |
| 17.11 | 1.35605 USD | +318.30395 USD |
| 17.12 | 1.51930 USD | +318.14070 USD |

These fixed-fill scenarios give no cheaper-spread credit and retain original financing/commission once. They do not assume a zero live execution cost. At the 17.11 reference, additional uniform round-trip adverse price movement reaches cash break-even at **19.42062 price units per BTC**; the R-expectancy threshold is **20.29484**, reflecting variable planned risk. These are thresholds, not measured execution bounds or per-entry gates.

## Live spread coverage

Preregistered [fixed sampling contract](LIVE5_SPREAD_COVERAGE_CONTRACT.json), commit `a39d726`, before history requests; exact numeric bounds were written before the first query. Native real Live 5 / USD / BTCUSD identity was verified.

All **56 nominal 20-minute windows** returned successfully over raw native date labels **December 4–10, 2026**. Daily starts: 00:00, 04:00, 07:00, 10:40, 11:00, 14:00, 18:00 and 23:40. This covers post-range and rollover-adjacent times, 40 weekday windows and 16 weekend windows.

| Sample | Quote updates | Median | p95 | p99 / max |
| --- | ---: | ---: | ---: | ---: |
| All windows | 601,127 | 17.03 | 17.11 | 17.12 |
| Weekdays | 406,685 | 17.03 | 17.11 | 17.12 |
| Weekend | 194,442 | 17.03 | 17.11 | 17.12 |

Spread units are USD price units per BTC, not cash per trade. Quantiles are quote-update weighted within the selected windows. This is **sampled multi-session evidence**, not a continuous-week tick certificate, all-news-regime coverage or August–September live-spread authority. Raw SDK epochs are preserved with explicit clock limitations. No dates were replaced after observing results.

## Broker execution reference

Read-only BTCUSD order/deal history for the fixed October 23–December 8 cost window matched all **1,546 deals** to broker-stored order references. It excludes trading PnL and unredacted identifiers. This is cost-only evidence from other account activity, not an OR4H outcome evaluation or claimed independent strategy replication.

Using native [DEAL_REASON_SL](https://www.mql5.com/en/docs/constants/tradingconstants/dealproperties), 34 exits were stop-loss activations; 16 had nonzero price differences against the broker-stored order price. Largest adverse difference: **21.85 price units/BTC**; p95 of adverse-only clipped differences across the 34 SL exits: **7.667**; largest favorable difference: **13.35**. Order reasons/types remain separate in the raw record.

These are observed broker-reference differences. Server history may not preserve the original client quote/submit state, and setup-to-fill server clocks omit client/network latency. Do not convert the other zero differences into zero live slippage authority, use an observed maximum as a guaranteed future cap, or apply one extreme to every position as though measured average cost. The generic capture framework's slippage adapter also needs a unit/benchmark review before using its `*_points` fields: its raw price differences cannot silently stand in for native point counts.

## Gate decision and next work

Spread arithmetic and current multi-session spread evidence materially advanced; sampled spread alone does not erase the baseline result. Existing 95% expectancy interval still crosses zero. No economic rejection or production verdict is issued from these diagnostics.

**Remaining before a full qualification:** documented historical transfer/cost policy, an independently justified market-entry/exit execution-cost bound or actual client request/fill receipts, and unresolved M1/data authority/population review. Native fixed/random-delay replay can be proposed as a preregistered DEVELOPMENT execution scenario, but cannot itself measure live client latency. No delay replay was launched in this task.

Readiness **INSUFFICIENT_EVIDENCE**, edge_status **UNVERIFIED**; Sprint 2/3 remain on hold. Optional indicator remains compiled but unattached; no unattended sampling schedule was started.

## Evidence

- `Common\Files\EdgeLab_OR4H_BaselineQuoteAudit\R_20261211_V1`: 95 hash-verified files.
- `Common\Files\EdgeLab_OR4H_Live5_SpreadWeek\R_20261211_V1`: 60 hash-verified files.
- `Common\Files\EdgeLab_OR4H_Live5_ExecutionReference\R_20261211_V1`: 3 hash-verified files.

Raw arrays and account cost references remain external. Small [baseline summary](baseline_quote_audit_summary.json) and [continuation receipt](sprint1_continuation_summary.json) link the new evidence. No prior sealed manifest or verdict was rewritten.
