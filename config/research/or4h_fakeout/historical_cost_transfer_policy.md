# OR4H historical cost-transfer policy

Record version `OR4H_SPRINT1_HISTORICAL_COST_TRANSFER_POLICY_V1`. Candidate `OR4H_M5_FIXED0700_FAKEOUT_R1`.
Planning and policy only: this document authorizes no backtest, OOS access, strategy change or verdict.
It exists so that venue costs observed now can be applied to historical fills without double-counting,
without silently transferring a December regime onto August–September sessions, and without letting a
stress multiplier amplify costs that are already inside the baseline net.

Authority for the vocabulary used here: [edge_status_vocabulary.json](../../governance/edge_status_vocabulary.json),
[friction_authority_gap.json](../../governance/friction_authority_gap.json) and
[data_authority_gap.json](../../governance/data_authority_gap.json).

## 1. Cost layers and where each one already lives

| Layer | Where it is already accounted | Transfer rule |
| --- | --- | --- |
| Historical spread inside tester fills | Inside the original `gross_price_pnl_usd` of the 92 baseline positions | Never charged again. Reconstructed value `279.07750 USD` is a decomposition of existing cost, not an extra debit. |
| Recorded financing (`swap`) | Inside baseline `net_pnl_usd` (`-42.95 USD` total) | Retained once. Never re-added, never credited, never replaced retroactively by the current schedule. |
| Observed commission | Baseline records `0.00`; the live account also shows zero commission rows | Treated as an observed value for the observation window only, never projected forward as a schedule. |
| Live spread delta | Not in baseline | Charged as `max(0, live_spread_i − embedded_spread_i)` per side, cash-converted. |
| Extra slippage / latency | Not in baseline | Charged only from a declared tier, with its authority class stated. |
| Extra financing | Not in baseline | Charged only from a dated, account-bound schedule. |

## 2. No double-counting of embedded spread

Native real-tick MT5 (`Model 4`) fills execute at historical bid/ask, so the historical spread is already
paid inside the fill price. The transfer rule is therefore a **floor-and-delta** rule, applied per side and
per position:

$$
\text{extra spread}_i = \max\left(0,\ \tfrac{1}{2}\,(\text{live entry spread}_i - \text{embedded entry spread}_i)\right) \cdot v_i \cdot c
\;+\; \max\left(0,\ \tfrac{1}{2}\,(\text{live exit spread}_i - \text{embedded exit spread}_i)\right) \cdot v_i \cdot c
$$

with $v_i$ the position volume in lots and $c = 1$ BTC per lot. Half-spread per side is used because the
mid-price benchmark is common to both sides. A narrower live spread therefore produces **no credit** — the
delta floors at zero, which is the conservative direction required by the friction authority contract.
This rule is exactly what `live5_friction.evaluate_scenario` already implements; the repository code is the
authority, and this document only fixes its semantics.

## 3. Stationarity and regime caveat

The `601,127` quote updates across `56` windows establish **current** `VTMarkets-Live 5` behaviour over raw
date labels `2026.12.04–2026.12.10`. They do not establish the spread that applied to the August–September
2026 baseline, and they are sampled windows rather than continuous coverage.

- A historical window whose embedded spread is **narrower** than the live anchor is floored up to the anchor
  for stress purposes, and the resulting delta is labelled an assumption, not a measurement.
- A historical window whose embedded spread is **wider** retains its wider empirical value. No better-spread
  credit is ever taken.
- No anchor may be transferred across a DST boundary, a venue migration or an account-tier change without new
  contemporaneous evidence.
- The anchor is a quantile of a distribution, not a per-trade value. Per-trade historical spreads are recovered
  from the logged spread/stop percentages on the verified `0.01` price grid, and the recovered entry range
  `16.94–17.12` per BTC already brackets the live anchor.

## 4. Swap and financing transfer rule

Recorded tester swap is retained exactly as recorded and is never recomputed into the baseline. An independent
recomputation exists only as a sanity check and follows the visible specification:

$$
\text{financing per overnight} = \frac{\text{annual percent}}{100} \cdot \frac{P_{\text{entry}} \cdot v_i \cdot c}{360}
$$

- Bank-year basis `360` days and long-only charging (`-20%` annual long, `0%` short) are used, matching the
  visible specification text and the MQL5 `SYMBOL_SWAP_MODE_INTEREST_CURRENT` reference.
- The `3×` Friday rollover multiplier and any weekend multiplier are **not** applied in the check, so the
  recomputation is a lower bound on financing magnitude and cannot flatter the candidate.
- Day-count basis (`360` vs `365`) and the rollover timestamp convention must be flagged and reconciled before
  any multi-month aggregate is published. A mismatch is a disclosure, not a silent adjustment.
- The current schedule has **no established historical effective date**. It must not be substituted
  retroactively for the financing recorded inside the baseline.
- Any financing delta that is charged as an extra cost must come from a dated, account-bound schedule. Absent
  that, extra financing stays `null`, never `0`.

## 5. Stress multiplier semantics

The canonical verifier requires nonincreasing results across `1.0x`, `1.25x` and `1.5x` modeled friction.
The multiplier applies to **incremental and explicit cost components only**:

- Amplified: the live-spread delta, declared extra slippage, any extra commission, any extra financing.
- Never amplified: the embedded historical spread and the recorded swap, because they are already inside the
  baseline `net_pnl_usd`. Amplifying them would charge the same historical cost two or three times.
- Existing rebates or credits already inside baseline net are not stress-amplified in either direction.
- Unknown components are `null`, and a `null` component makes the full-friction result **not estimable**. It is
  never filled with `0` to produce a PASS.

## 6. Fixed-fill cost arithmetic versus native path execution

Python cost transfer is a **fixed-fill** operation: it re-prices known fills and leaves trade identity,
trigger prices and trade count untouched. It therefore cannot detect:

- fills that would be skipped under latency,
- entries that the `12%` spread gate would reject when the live spread is wider than the tester spread,
- stop distances, break-even modifications or trailing behaviour that change when execution is delayed,
- any state-path change in the EA's own decision sequence.

Any claim about those effects requires **native real-tick execution-delay runs** with `Fixed` and `Random`
delays, preregistered as an explicit DEVELOPMENT execution scenario. Delay runs can measure tester-side delay
sensitivity; they cannot measure live client or network latency. No delay run is authorized by this policy, and
no delay run was launched.

## 7. Units and benchmark discipline

- Spread, stop-reference gaps and adverse dispersion are **price units per BTC**, not cash. Cash requires
  `volume × contract size` (`1 BTC` per lot for BTCUSD).
- The generic capture framework's `*_points` fields must be converted through the symbol point (`0.01`) before
  use. Raw price differences must never stand in for point counts.
- A spread quantile is a property of a distribution over quote updates; a per-trade cost is a property of one
  fill. The two are only related through an explicit stated assumption.
- Every transferred value carries provenance: source name, URL or artifact path, retrieval or measurement date,
  and a hash of the raw bytes.

## 8. Authority precedence and conservative direction

1. Measured, contemporaneous-with-the-window evidence from the execution venue.
2. Measured venue evidence from a different, disclosed window — explicitly regime-limited.
3. Broker-stored reference drift — a reference observation, never a slippage measurement or a cap.
4. Published schedules and general product guidance — advisory only, and only after account-tier binding.
5. Never: invented values, retrofitted current quotes, or zero-filled unknowns.

When two candidates for a value exist, the one less favourable to the candidate is used.

## 9. Worked measurements under this policy

These values are produced by [sprint1_closure.py](sprint1_closure.py) from the pinned artifacts and are the
inputs to [execution_cost_model.json](execution_cost_model.json).

| Measurement | Value | Interpretation |
| --- | --- | --- |
| Embedded round-trip spread across 92 positions | `279.07750 USD` | Already inside baseline fills; charged once. |
| Adverse SL dispersion in the pinned baseline (fill vs planned SL) | p95 `16.3205`, max `34.55` price units per BTC, 58/58 stop exits nonzero | These own baseline fills already contain stop dispersion **larger** than the Live 5 observed maximum of `21.85`. |
| Adverse TP dispersion | max `-0.10` (none adverse) | Target exits were not adversely displaced in the baseline. |
| Single-rate long financing recomputation | `-59.01607 USD` over 10 long overnights | Excludes the `3x` Friday and weekend multipliers, so it is a lower bound on magnitude. |
| Recorded swap | `-42.95 USD` | Retained as recorded; no credit taken. |
| Conservative financing gap carried as extra cost | `16.06607 USD` | `max(0, recorded − expected)` per position, so only the two positions whose recorded financing was smaller than the recomputation are charged. |
| Tier 0 spread-only cross-check | `+318.30395 USD` | Exact reproduction of the existing baseline scenario, confirming engine agreement. |
| Tier 1 baseline empirical bound | `+302.19781 USD` | Spread floor plus financing gap, zero slippage authority. |
| Tier 2a p95 baseline dispersion on stop exits | `+140.46166 USD` | Still positive. |
| Tier 2b full observed Live 5 tail on stop exits | `+85.66431 USD` | Still positive even at the largest observed venue reference gap. |
| Tier 2c same tail on every position including targets | `-1924.53569 USD` | Decisive, but this envelope is not a forecast. |

The financing gap is deliberately one-directional: a position whose recorded financing was **more** negative
than the recomputation is never credited. The observable rollover convention in the baseline shows that
positions held over midnight often record no swap at all, which is why the recomputation is carried as an extra
cost rather than used to reduce the recorded value.

## 10. What this policy does not establish

- It does not supply an account-specific execution-cost bound. The observed `21.85` per BTC maximum adverse
  stop-loss reference gap is broker-stored reference drift with no captured client request price or latency, so
  it is a stress reference and not a defensible future slippage cap.
- It does not transfer the December 2026 sampled spread onto August–September 2026 sessions.
- It does not make the full `1.0x / 1.25x / 1.5x` friction stress estimable. That stress remains
  `NOT_ESTIMABLE` until every component carries provenance.
- It does not license Sprint 2 or Sprint 3, and it issues no economic PASS or rejection.

Consumers: [execution_cost_model.json](execution_cost_model.json),
[data_qualification_audit.json](data_qualification_audit.json), [sprint1_gate_record.json](sprint1_gate_record.json).
