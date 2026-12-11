# Standard STP live BTCUSD evidence needed

Prepared 2026-12-11. This is an evidence request/checklist, not a message sent to the broker or an authorization to trade, log in, change an account or run a backtest.

## Minimum account and instrument binding

Provide the intended **legal entity, exact MT5 server name, Standard STP tier, account currency and exact symbol**. No account number, owner name, password, investor password or API key is needed. A redacted account-tier confirmation plus a dated instrument specification can bind the claim.

| Evidence | Required fields | Current state |
| --- | --- | --- |
| Commission | Explicit BTCUSD rate; currency; per lot/side or round turn; notional basis if percentage; minimum/rounding; effective dates and applicable account/entity | Unknown; not assumed zero |
| Contract | Contract size, point/tick size, tick value/currency, volume limits/steps, stop/freeze levels, profit/margin calculation mode | Demo snapshot only |
| Financing | Long/short rates, exact swap unit/mode, day-count basis, rollover clock and daily/triple multipliers, effective dates, any swap-free administration terms | Demo raw fields only; live values unknown |
| Spread | Timestamped bid/ask observations tied to this live tier/server; active/quiet hours, rollover and weekend coverage; sample method and missing intervals | Short demo sample only |
| Execution | Existing request/fill records or a justified conservative bound; direction, requested/filled price, volume, timestamps and methodology | Not established; no trades will be placed to manufacture evidence |

Published Standard STP guidance supports a general spread-only/$0 commission model, but also says regional specifications vary. The detailed help-centre table permits product-specific charges. Resolve the exact BTCUSD/entity/account applicability rather than borrowing a Forex row or interpreting a demo zero as live authority.

## Provenance and time

Keep original document/export bytes outside git with retrieval/capture timestamp, source reference and SHA-256. Redact personal identifiers before sharing. Record broker-server and UTC clock conventions explicitly.

Current December evidence describes current conditions. It does not establish August–September historical live costs; any conservative transfer method must be stated and justified. Do not backdate a current snapshot. Historical spread and the observed -42.95 USD swap are already embedded in the baseline and must not be charged twice.

For quote exports, useful columns are `timestamp_utc`, `broker_time`, `symbol`, `bid`, `ask`, `source_server` plus a separate metadata record binding entity, account tier/currency and timestamp convention. Do not include credentials or account identifiers.

## Decision after evidence arrives

Recompute the same 92 fixed-fill outcomes first. Incremental cash break-even is 3.47457 USD/position or 19.50336 USD/entry-lot round turn. Normalized-R expectancy break-even differs: 3.59328 USD/position or 20.37744 USD/entry-lot round turn. A price-unit spread is not a per-position dollar charge; convert through the actual volume/contract.

If adequate bound costs erase the result, record a DEVELOPMENT rejection under its tested claim. Missing authority stays INSUFFICIENT_EVIDENCE readiness, not economic NO_EDGE. Full production verification still requires all frozen-policy evidence. Do not start Sprint 2 or consume OOS merely because one fee field becomes available.

## Existing capture tooling

`scripts/capture_vtmarkets_friction.py` and `scripts/build_friction_authority.py` provide the existing framework. Do not launch their generic default capture in this multi-terminal setup: its no-path initialization can select an unintended terminal, default symbols are FX-oriented, and BTCUSD compatibility/account-tier binding require review first. No new live terminal, chart EA or unattended schedule was started by this work.
