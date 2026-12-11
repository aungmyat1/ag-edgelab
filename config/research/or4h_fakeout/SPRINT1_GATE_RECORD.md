# OR4H Sprint 1 gate record

Candidate `OR4H_M5_FIXED0700_FAKEOUT_R1`. Recorded 2026-12-11. Sprint 1 only.

**Verdict: `INSUFFICIENT_EVIDENCE`. Readiness `INSUFFICIENT_EVIDENCE`. `edge_status` `UNVERIFIED`.
Decision `HOLD_SPRINT2_AND_SPRINT3`. The candidate is neither rejected nor promoted.**

This is a readiness assessment, not a production verifier verdict. No new backtest, optimization, OOS open,
strategy mutation, EA change, broker order or terminal restart occurred. Sprint 2 and Sprint 3 stay paused.

Machine-readable companion: [sprint1_gate_record.json](sprint1_gate_record.json).

## 1. What this gate consumed

| Artifact | Role |
| --- | --- |
| [execution_cost_model.json](execution_cost_model.json) | Five explicit cost tiers plus the break-even ceiling. |
| [historical_cost_transfer_policy.md](historical_cost_transfer_policy.md) | Transfer, double-counting, financing and stress-multiplier rules. |
| [data_qualification_audit.json](data_qualification_audit.json) | `DQ-1`…`DQ-5` gate outcomes with fail-closed handling. |
| [sprint1_closure.py](sprint1_closure.py) | Read-only generator; re-verifies every pin before emitting. |
| [sprint1_continuation_summary.json](sprint1_continuation_summary.json) | Prior spread decomposition and venue binding. |
| [baseline_quote_audit_summary.json](baseline_quote_audit_summary.json) | Per-position embedded spread reconstruction. |

Pins re-verified by the generator before any number was produced: strategy source
`c5cf9f54…b7549`, tested binary `5b393b60…d3141`, canonical trades `892bed02…7688a5`. The 52-file baseline
manifest, the 95-file quote-audit manifest, the 60-file spread-week manifest, the 3-file execution-reference
manifest and the 4-file Live 5 cost manifest all re-hash clean.

## 2. Closed gates

| Gate | Status | Basis |
| --- | --- | --- |
| Baseline spread decomposition | **CLOSED** | All 92 positions decomposed; embedded round-trip spread `279.07750 USD` charged once, never twice. |
| Observed venue cost binding | **CLOSED for observation only** | `VTMarkets-Live 5`, real account mode, USD, BTCUSD; zero commission and fee rows across 1,546 deals. |
| Live spread characterisation | **CLOSED for the sampled window** | 601,127 quote updates over 56 windows; median `17.03`, p95 `17.11`, p99 `17.12` per BTC. |
| Explicit execution-cost tiers | **PUBLISHED with authority disclosure** | `execution_cost_model.json`. |
| Historical cost-transfer policy | **CLOSED as policy** | `historical_cost_transfer_policy.md`. |

## 3. Economics under the published tiers

Baseline: `+319.66 USD`, PF `1.1105`, 92 positions, `7.74%` equity DD. Remaining after the p95 spread anchor:
`+318.30395 USD`, or `3.45983 USD` per position and `19.42062` price units per BTC round-turn at cash
break-even.

| Tier | Authority | Adjusted net | Positive |
| --- | --- | ---: | --- |
| Tier 0 spread-only cross-check | none (reconciliation) | `+318.30395` | yes |
| Tier 1 baseline empirical bound | spread + financing only | `+302.19781` | yes |
| Tier 2a p95 baseline dispersion on stop exits | baseline observed | `+140.46166` | yes |
| Tier 2b full observed Live 5 tail on stop exits | observed venue reference | `+85.66431` | yes |
| Tier 2c same tail on every position | observed venue reference | `-1924.53569` | no |

Tier 0 reproduces the pre-existing `318.30395` scenario to the cent, so the new generator agrees with the
already-committed decomposition. Every tier that carries an authority class stays positive; only the absolute
upper envelope, which charges the largest observed tail gap to target exits as well, turns negative.

## 4. Blocked gates

| Gate | Blocker | Required evidence | If unavailable |
| --- | --- | --- | --- |
| Account-specific execution-cost authority | No client request/fill receipt and no measured latency bound exist. The observed `21.85` per BTC stop-reference gap is broker-stored reference drift, so it is a stress reference, not a defensible future slippage cap. | Account-bound client request-to-fill receipts, or a preregistered native execution-delay scenario with stated units and benchmark. | `INSUFFICIENT_EVIDENCE` |
| Historical financing authority | Recorded swap is retained, but the visible `-20%` annual long / `0%` short / `3x` Friday schedule has no established historical effective date. | A dated account financing schedule covering the evaluation window. | `INSUFFICIENT_EVIDENCE` |
| Historical spread transfer authority | The December 2026 sampled spread establishes current venue behaviour only and cannot be transferred onto August–September 2026 fills. | Spread evidence contemporaneous with each evaluated window, or a preregistered conservative floor policy. | `INSUFFICIENT_EVIDENCE` |
| Data qualification `DQ-1`/`DQ-3`/`DQ-4`/`DQ-5` | Tick authority, DST offset integrity, broader-batch partition registration and a confirmed execution guard are unresolved. | `data_qualification_audit.json` gates moved to `PASS`. | `INSUFFICIENT_EVIDENCE` |
| Statistical sufficiency | The canonical 95% expectancy interval still spans `-0.21765R` to `+0.36829R`. | A larger preregistered DEVELOPMENT population. | `INSUFFICIENT_EVIDENCE` |

## 5. Observed execution differences versus assumed stress costs

Kept deliberately separate, as required:

- **Observed.** Adverse stop dispersion inside the pinned baseline: p95 `16.3205`, max `34.55` price units per
  BTC across 58/58 nonzero stop exits. The Live 5 observed maximum adverse stop reference gap is `21.85`, which
  is *smaller* than what these own baseline fills already contain. Target exits show no adverse displacement
  (max `-0.10`). Sampled Live 5 spread quantiles are observed. Recorded swap is observed.
- **Assumed.** The Tier 2b and Tier 2c tail charges, and the financing gap of `16.06607 USD`, are declared
  assumptions applied adversarially. They are never presented as measurements and never as caps.

## 6. Financing already in the baseline

Baseline net already contains `-42.95 USD` of recorded swap and `0.00` commission, and the fills already contain
`279.07750 USD` of embedded spread. None of these is re-charged or stress-amplified. The single-rate long
financing recomputation (`-59.01607 USD` over 10 long overnights, excluding the `3x` Friday multiplier) is
carried only as a one-directional extra cost of `16.06607 USD` on the two positions where recorded financing was
smaller. A position whose recorded financing was more negative than the recomputation is never credited.

## 7. Risk, governance and safety findings

- **Sprint 2 and Sprint 3 remain paused.** No reserved OOS or walk-forward window was assigned, opened or
  inspected. `oos_windows` and `walk_forward_windows` remain empty.
- **The research execution guard is unresolved.** A read-only capture reports native `trade_allowed=true` and
  `tradeapi_disabled=false`, contradicting earlier blanket claims that research trading was disabled. `DQ-5`
  stays blocked, and no execution step may proceed on the earlier assumption.
- **The candidate is not rejected.** The same missing execution-cost authority that prevents a `READY_FOR_SPRINT_2`
  verdict is also what would be needed to justify a `NO_EDGE` rejection. Issuing `NO_EDGE` here would substitute
  an assumption for evidence.
- **No unknown was filled with zero.** Unknown commission, slippage and latency remain `null`; the full
  `1.0x / 1.25x / 1.5x` friction stress therefore remains `NOT_ESTIMABLE`, which is why `EDGE_VERIFIED` is
  unreachable for an economic claim under [edge_status_vocabulary.json](../../governance/edge_status_vocabulary.json).
- **August 15/29 skips are retained as ground truth.** `0/48` and `12/48` M5 bars respectively, with no
  synthesised bars and no session dropped after inspection.
- **The observed account is a live real-mode account**, but Standard STP remains the owner's tier declaration
  rather than an API-derived fact, and the Live 5 deal history postdates the baseline window.

## 8. Next action

Obtain one of: (a) account-bound client request/fill receipts for BTCUSD entries and stops, (b) a dated account
financing schedule for the evaluation window, or (c) contemporaneous per-window spread evidence. Any one of these
moves exactly one blocked gate and can be completed without opening Sprint 2. Until then the correct action is to
hold.
