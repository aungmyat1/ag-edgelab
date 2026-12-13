# Sprint 1: baseline reconciled; qualification remains incomplete

2026-12-11. DEVELOPMENT / edge_status=UNVERIFIED. Intended account: **VT Markets Standard STP live**, selected by the owner. No new backtest, optimization, OOS evaluation or broker order was executed. EA rules, binaries and the sealed baseline were not changed.

## Economics

All 92 full-exit positions bind to pre-request candidate plans and native entry/exit deal IDs. The native HTML does not expose POSITION_ID: the adapter explicitly uses an entry-order surrogate and never invents a native position ID. Entry and exit cash components are included once.

| Measure | Recomputed result |
| --- | ---: |
| Price PnL, including spread embedded in fills | +362.61 USD |
| Commission observed in demo evidence | 0.00 USD |
| Recorded swap | -42.95 USD |
| Net | +319.66 USD |
| Cash PF / normalized-R PF | 1.11051 / 1.11461 |
| Total / average net R | +6.80510R / +0.07397R |
| Closed-position R drawdown | 15.00880R |
| Canonical 95% trade-bootstrap interval | [-0.21765R, +0.36829R] |
| Diagnostic 95% entry-session block-bootstrap interval | [-0.22806R, +0.36272R] |
| Entry lots / total entry-plus-exit fill lots | 16.39 / 32.78 |

The confidence intervals cross zero. Positive expectancy is **not established on this known sample**. This is a DEVELOPMENT diagnostic, not a production NO_EDGE verdict. Closed-position R drawdown is different from native floating-equity drawdown (7.74%); no floating R-equity series or intratrade MAE was reconstructed.

The canonical existing bootstrap implementation is used directly (5,000 resamples, seed 0). Session blocks include zero-trade sessions and preserve multiple trades in the same fixed-clock session. A new NumPy RNG implementation would not reproduce the canonical bootstrap exactly.

## Incremental cost headroom

These thresholds hold the observed fills and trades fixed. They do not model latency-induced entry/exit/state changes.

| Additional cost model | Cash break-even | Normalized-R expectancy break-even |
| --- | ---: | ---: |
| Flat USD per completed position | 3.47457 | 3.59328 |
| USD per entry lot, quoted round turn | 19.50336 | 20.37744 |

At a **hypothetical** extra 4 USD per position: net becomes -48.34 USD and average R becomes -0.00837R. This is not an estimate of Standard STP live costs. Since planned risk varies between trades, cash break-even and average-R break-even differ; neither may be substituted for the other. A round-turn fee is multiplied by 16.39 entry lots, not 32.78 fill lots.

Historical spread and recorded swap are already included and are not subtracted twice. Price PnL is not labeled frictionless gross R. Unknown spread decomposition, commission authority and slippage are not filled with zero; the full 1.0x/1.25x/1.5x friction gate remains NOT_ESTIMABLE.

[VT Markets' published commission table](https://get.vtmarkets.help/hc/en-us/articles/37317570987545-How-are-trading-commissions-charged-on-VT-Markets) lists several account/product classes but does not explicitly identify BTCUSD/cryptocurrency in the inspected table. Its zero-commission Standard STP rows cannot establish a BTCUSD-specific fee. Web-tool inspection succeeded; direct raw-page capture received HTTP 403, which is preserved. No generic FX/metal fee was applied to BTCUSD.

Still needed for an account-cost verdict: the intended Standard STP entity/account's BTCUSD commission specification; contemporaneous applicable bid/ask spread comparison; and measured or justified conservative execution slippage/latency bounds. No account login, credential collection, support message or live trade was attempted.

## August 15 / August 29 data audit

The decoded bounded log passes the existing strict audit: 127 candidates, 127 terminal outcomes, 92 requests/acceptances and 60 ready ranges. All original 52 sealed manifest entries were independently reverified.

| Broker session | Original rejection | Retry messages | M5 bars in [07:00,11:00) | First missing M5 label |
| --- | --- | ---: | ---: | --- |
| Saturday 2026.08.15 | NOT_48_BARS, observed=-1 | 168 | 0 of 48 | 07:00 |
| Saturday 2026.08.29 | NOT_48_BARS, observed=12 | 144 | 12 of 48 | 08:00 |

The captured baseline M5 export and a new isolated-terminal M5 read agree on these counts. The 312 messages represent **two skipped sessions**. CopyRates -1 is an unavailable-series/API result, not a measured bar count. All expected missing timestamps are retained in `coverage_audit.json`. No bars were synthesized or sessions removed.

Both new historical tick requests failed with `Terminal: Call failed`. M1 reads returned a timestamp outside the requested dates; these responses were rejected as unusable and preserved as raw evidence. Tick availability is therefore **UNVERIFIED**, not zero. There is no basis to certify these windows as complete real-tick coverage.

Official [August 13 maintenance notice](https://www.vtmarkets.com/en-asia/notification/v2026081301/) and [August 27 maintenance notice](https://www.vtmarkets.com/en-asia/notification/v2026082701/) provide relevant context. Their HTML bytes were captured and hashed. They do not by themselves prove the exact VTMarkets-Demo BTCUSD outage times or explain the tester's CopyRates state. Cause remains NOT_DETERMINED.

UTC conversion is scoped to the published summer +03:00 broker schedule for this baseline, supported by captured [March transition](https://www.vtmarkets.com/en-asia/notification/v2026030601/), [summer-clock publication](https://www.vtmarkets.com/en-eu/faq/vt-markets-server-time-gmt-offset-all-you-need-to-know/) and [November transition](https://www.vtmarkets.com/kr-asia/notification/v2026102903/) notices. It is disclosed as a published schedule, not server-specific historical attestation. Raw SDK epoch labels are not used to infer this offset.

## Handoff and decision

**Hold the broader DEVELOPMENT batch.** Current statistical evidence is inconclusive, and the live-cost/data authority gates remain incomplete. There is no new freeze, promotion or EDGE_VERIFIED claim. OOS and walk-forward dates remain unassigned; no unseen interval was consumed. Exposure records explicitly disclose the four-arm selection and earlier overlapping BTCUSD research.

The adapter validates `TradeListRecord`/`TradeOutcome` for DEVELOPMENT interchange. Its composite native-evidence dataset identity, unclassified regimes, incomplete cost decomposition and published-only clock binding do not qualify it for production verification. The production verifier was not called.

External evidence: `C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\EdgeLab_OR4H_Sprint1\R_20261211_COST_DATA_V1`.

Deliverables include `canonical_trades.jsonl`, `canonical_trade_list.development.json`, `baseline_economics.json`, `campaign_contract.json`, `friction_binding.json`, `dataset_roles.json`, `exposure_review.json`, `coverage_audit.json`, raw read-only coverage results, public-source captures and hash manifests. Small summary: [sprint1_result.json](sprint1_result.json).

Validation: 44 targeted checks pass, covering cash costs, exact UTC conversion under an explicit offset, identity/volume/time/geometry failures, separate cash/R break-even, duplicate order rejection, and unusable history responses. Research live trading remains disabled; the existing main terminal was not modified.
