# Offline cost checker

Applied the suitable mathematics from the two owner-supplied proposals. No EA source, preset, native binary, position sizing or execution behavior was changed. No MQL5 fallback inputs were added: zero is a valid swap rate and unavailable symbol properties must not silently become screenshot-derived defaults.

Run the deliberately hypothetical example:

```powershell
.\.venv\Scripts\python.exe config/research/or4h_fakeout/check_btcusd_costs.py config/research/or4h_fakeout/cost_sensitivity.example.json
```

Inputs are explicit. Missing contract/point/tick/rate inputs raise; live commission and slippage are never defaulted to zero. The tool is offline and contains no broker connection or order API. `source_binding` describes input provenance only; supplying text there does not confer authority.

## Corrections to supplied drafts

- The screenshot's current-price annual-interest swap mode uses a **360-day bank year**, per [MetaTrader documentation](https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants). No arbitrary 365-day default is used. A conflicting realized charge needs investigation, not a silent divisor change.
- Financing is summed over explicitly supplied rollover events, each with its own price and multiplier. Friday 3x is not used to invent an unshown weekend schedule. Zero short swap stays zero; absent short swap raises.
- At point/tick size 0.01 and tick value 0.01 USD per lot, **1,200 points = 12 price units = 1.20 USD for 0.10 lots**, not 12 USD for that position. Tick value must be expressed in USD; no account-currency conversion is invented.
- With a 150-price-unit stop the spread/stop ratio is **8%**, below 12%. This is geometry only, not an economic edge or permission to trade.
- The hypothetical long rollover at 50,000 USD, 0.10 lots, -20% annual and multiplier 3 costs **8.33333 USD**. This is not an observed new charge or authority to overwrite the baseline's recorded swap.
- Baseline net 319.66 USD already includes spread in fills and swap -42.95 USD. Only **incremental differences** above those embedded costs belong in a fixed-population adjustment. The checker does not subtract the full example spread/swap from that baseline.
- Signed cost reductions remain signed. `abs()` must not turn a financing credit or lower cost into an extra debit.
- The 3.47457 USD average cushion is a **portfolio diagnostic**, not a per-entry strategy gate. No `within_headroom` rule is added to the EA. R-expectancy has a different break-even threshold because planned risks vary; use the existing canonical adapter for R metrics.

## Optional full-population sensitivity input

`incremental_population` must contain exactly 92 rows with unique `trade_id` values and explicit signed `spread_delta_usd`, `commission_delta_usd`, `slippage_delta_usd`, and `financing_cost_delta_usd`. These mean extra costs relative to baseline; positive is a debit and negative a reduction. Unknown is null and is rejected. Identity-count validation alone is not a canonical join/provenance audit; bind these rows to `canonical_trades.jsonl` and independently verify the exact population before using an actual scenario claim.

Spread widening should reflect both entry and exit quote effects under a stated model. Delays can change fills and the strategy state path; post-hoc cash deltas cannot reproduce those effects. No 1.0x/1.25x/1.5x full live-friction pass is generated from missing components.

This tool implements sensitivity arithmetic, not Standard STP live cost evidence or production verification. The example remains HYPOTHETICAL. Sprint 2 and OOS stay paused pending the existing evidence gates.
