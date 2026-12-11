# Historical cost-transfer policy V2

Strategy-local research policy for OR4H_M5_FIXED0700_FAKEOUT_R1, 2026-12-11. Not an execution authorization, historical account-cost authority, OOS preregistration or production verdict. V1 is preserved in the external pre_rework backup and superseded where corrected below.

## Cost accounting

Original 92-position net 319.66 USD already includes spread inside fills and recorded swap -42.95 USD. Keep both once. Conditional half-entry plus half-exit spread reconstruction totals 279.07750 USD. Same-second matching has no native exit milliseconds; retain that qualification.

December Live 5 observations support a current sampled-window reference, not a stationarity guarantee. For a **conditional fixed-fill scenario**, use max(embedded round-trip spread, target round-trip spread), cash-converted at actual lots and one BTC/lot. Only the positive difference is additional cost. No cheaper-spread credit is taken. A 17.11 price-unit reference adds 1.35605 USD, leaving 318.30395 USD **before unmodeled execution/financing differences**.

Commission/fee zero is observed on captured live histories. It is not a universal future schedule. Financing credits/rebates are not converted into debits with abs().

## Execution stress and units

All execution references are price units per BTC; multiply by actual lots and 1 BTC/lot exactly once to get cash. An explicit uniform round-trip buffer replaces a stop-only buffer, not stacks with it. Baseline adverse SL dispersion is already embedded: adding an equal buffer is a new hypothetical adverse increment, not newly measured cost or an empirical bound.

Observed Live 5 SL-reference maximum 21.85 is not a guaranteed cap or average. No arbitrary fraction is promoted to realistic execution authority. Market, stop, limit, client and server reference clocks must remain distinguished. Native delay replay measures behavior under its chosen engine delay, not actual client/network latency.

## Financing

Historical expected financing and any additional financing adjustment remain **NOT_ESTIMABLE/null** without dated applicable terms, actual rollover boundaries/prices and daily multipliers. Do not use entry price as current rollover valuation, subtract day-of-month numbers, infer weekend multipliers or label an incomplete proxy a lower bound. Calendar-midnight counts are exposure diagnostics only. Current -20% long/0% short interest information uses a 360-day bank year under its stated mode, but it does not establish historical effective rates or cash charges.

The V1 claimed 16.06607/16.10614 USD financing surcharge is withdrawn. No guessed surcharge or credit replaces the recorded -42.95 USD.

## Multiplier grid

Publish 1.0x, 1.25x, 1.5x **partial-component sensitivity** separately from full friction qualification. At 1x subtract only the positive spread difference and explicitly imposed extra execution buffer. At k>1 subtract a further (k-1) times the effective known debit components: embedded spread plus floor difference, recorded financing/commission debits and the imposed execution buffer. This increment intentionally stresses those costs; the baseline amount is not charged twice.

Unknown embedded execution cost and historical live financing differences are null, not zero. Therefore these partial grids cannot satisfy the canonical full-friction gate, even if positive. No production policy or implementation hash is changed.

## Data and decision boundary

Retain August 15/29 fail-closed skips without synthesizing bars or excluding adverse outcomes. Sampled Live 5 quote windows do not certify complete historical tick/minute coverage. Clock and broader population qualification remain separate. No future OOS window is assigned or opened here.

Use the latest pinned post-correction research control record; preserve superseded records as history. That record does not replace fresh checks before a future launch. A documentation/generator assessment may finish while evidence gaps remain open: it must not call that READY_FOR_SPRINT_2.

Only justified, provenance-backed economic evidence can support a DEVELOPMENT rejection; missing evidence stays INSUFFICIENT_EVIDENCE readiness. Only the canonical production verification boundary can issue its policy-defined edge verdict. See [gate record](SPRINT1_GATE_RECORD.md), [model](execution_cost_model.json) and [data audit](data_qualification_audit.json).
