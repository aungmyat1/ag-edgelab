# Live 5 read-only cost capture — 2026-12-11

**Native connection confirmed:** VTMarkets-Live 5, real account mode, company reported as VT Markets (Pty) Ltd, account currency USD, exact symbol BTCUSD. Account number/name are not exported. Standard STP remains the owner's account-tier declaration; MT5 account_info does not expose that product tier. The reported company is not a substitute for a legal account agreement.

The owner opened the terminal. This work attached to that already-running installation only, without login credentials, account switching, chart/EA changes or trading-setting changes. The attached live trade manager was left untouched. All API calls are readers; no broker orders or new backtests occurred.

## Current native contract

Contract size 1 BTC; digits 2; point/tick size 0.01; tick value 0.01 USD per lot; profit currency USD, margin currency BTC. Lot min/step 0.01, max 100. Floating spread; stop/freeze levels 0. Raw calculation mode 5, swap mode 5, long swap -20, short swap 0, triple-day code 5. The raw snapshot is retained without guessing enum changes. The earlier owner screenshot supplies the displayed current-price percentage description and Friday 3x multiplier; its original capture date remains unknown. New native capture time is independently recorded.

## Observed costs and quotes

| Observation | Result |
| --- | ---: |
| BTCUSD cost-history deal rows | 1,546 |
| Entry / exit deals | 773 / 773 |
| Volume-closed positions | 773 |
| Nonzero commission rows | 0 |
| Nonzero separate-fee rows | 0 |
| Nonzero recorded swap rows | 0 |
| Valid quote updates in a 30-minute sample | 8,900 |
| Median quoted spread, price units per BTC | 17.03 |
| 75th / 95th percentile spread | 17.08 / 17.11 |
| Maximum sampled spread | 17.12 |

Commission and fee fields are present and zero on every captured BTCUSD deal. Position volume closure was independently checked using hashed position references. This supports **observed zero explicit charges on this account during these records**, not a universal or future commission schedule. The query selected only BTCUSD cost fields; no trading PnL/balances or raw identifiers were exported.

Returned raw SDK date labels span 2026.10.23–2026.12.07; request bounds and original epochs are preserved. They postdate the baseline [2026.08.01,2026.10.01). Their timestamp rendering is not an independent broker/UTC clock attestation. No candidate signal/outcome evaluation was performed on these dates; this is venue-cost evidence only. Future data-role review must disclose this exposure rather than assuming all later market information is unseen.

Zero realized swap in these histories does not establish a swap-free account or replace the nonzero long-rate specification. No overnight waiver or financing bound is inferred without holding/rollover evidence. Current financing terms are not retroactively substituted for baseline financing.

Spread statistics are quote-update weighted and describe one 30-minute window only. They do not establish quiet/active/rollover/weekend coverage or a historical distribution. At an illustrative 0.10 lot, 17.03 price units corresponds to **1.703 USD** total quoted spread. This is not extra cost above the baseline and must not be subtracted again from its net profit. No order was placed to measure latency/slippage.

## Progress and remaining gates

Closed or materially advanced: native Live 5 identity, real-account mode, USD account currency, exact live BTCUSD contract and direct observed commission/fee evidence. The previous demo-only limitation is resolved for this new capture; original demo evidence remains unchanged.

Remaining: representative live spread coverage and a declared conservative historical-transfer policy, measured or justified slippage/latency bound, unresolved M1/data-authority issues, and preregistered DEVELOPMENT population/qualification. Product tier remains owner-declared. The confidence interval from the 92-position baseline still crosses zero.

**Decision: hold Sprint 2/3.** Readiness remains INSUFFICIENT_EVIDENCE, edge_status UNVERIFIED. No production verification verdict was issued.

Evidence: `Common\Files\EdgeLab_OR4H_Live5_Costs\R_20261211_READONLY_V1`, four hash-verified artifacts (native snapshot, compressed tick array, cost-only deal history, summary). [Small machine summary](live_cost_summary.json). Tests: 67 targeted checks pass, including read-only API and sensitive-field export restrictions.
