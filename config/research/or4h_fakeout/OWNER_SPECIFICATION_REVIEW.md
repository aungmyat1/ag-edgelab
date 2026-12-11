# Owner specification screenshot — 2026-12-11

The [transcription](owner_specification_observation.json) records visible fields without replacing earlier evidence. The original screenshot is in the conversation; an original-file checksum and capture timestamp are unavailable. Symbol, server and account tier are not shown, so its Live 5 / Standard STP / BTCUSD association rests on owner context, not independent screenshot identity.

Visible: contract size 1 BTC; floating spread; 0.01 minimum/step lots, 100 maximum; USD profit currency; BTC margin currency; market execution; IOC filling; stop level zero; bid chart mode. The calculation label is Forex No Leverage; it is not evidence of account-wide leverage. Truncated margin-rate figures are not transcribed as precise rates.

Swap type is explicitly percentage using current price: long -20, short 0. In MetaTrader's [current-price interest swap mode](https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants), those are annual percentages with a 360-day bank year. They are not a flat 20 USD charge or 20 points. Visible multipliers are Monday–Thursday 1 and Friday 3. Weekend swap multipliers are not displayed and remain unknown. Cash financing requires rollover price/notional, dates and the applicable multipliers; no new cash cost is fabricated.

Quotes and trading show 00:00–24:00 for all seven broker days. This supports scheduled weekend eligibility; it does not invalidate the August 15/29 historical gaps or guarantee uninterrupted ticks.

No commission rate, numerical spread distribution, latency/slippage bound, tick size/digits or historical effective date is visible. Commission remains null, not assumed zero. The existing -42.95 USD baseline financing is not recalculated from this current specification or charged again.

**Decision:** partial specification evidence received; live cost qualification remains incomplete. Next evidence: confirm screenshot identity/date with the BTCUSD symbol and Live 5/Standard STP context, then provide the BTCUSD commission terms and representative bid/ask evidence. Preserve the research guard settings. No new backtest, strategy change, account switch or OOS access occurred.
