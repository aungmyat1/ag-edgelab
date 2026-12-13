# Sprint 1 closure rework — 2026-12-11

Corrected the submitted V1 closure implementation after independent review. The unchanged OR4H candidate remains UNVERIFIED; readiness INSUFFICIENT_EVIDENCE. Completing a report does not close missing execution/data evidence or authorize Sprint 2/OOS.

## Corrections

1. **Uniform tail units and stacking:** a 21.85 price-unit/BTC round-trip assumption at 0.10 lots is 2.185 USD, not 21.85 USD plus a second stop charge. A uniform buffer replaces the stop-only buffer. Corrected 1x uniform scenario: **-39.81755 USD**, excluding the withdrawn financing proxy. Keeping the old proxy would have given about -55.92; neither supports the old -1924.54 figure.
2. **Financing:** removed day-of-month subtraction, entry-price rollover valuation, omitted-multiplier claims and the unsupported lower-bound assertion. Actual rollover prices/effective terms are missing; predicted financing and extra surcharge are now null. Both V1's prose 16.06607 and code-applied 16.10614 USD additions are withdrawn. Recorded -42.95 USD stays in net exactly once. Calendar exposure diagnostics handle month/year transitions but are not fee counts.
3. **Guard evidence:** use the pinned post-correction research snapshot (trading off, Python trading blocked, DLLs off). Recorded checks pass; fresh launch checks remain required. The superseded unsafe capture is not the current evidence.
4. **Provenance:** pin all seven manifest root hashes and independent expected populations, verify 238 member files, reject duplicate/escaping paths, and pin source/binary/preset/canonical trades. A regenerated manifest cannot authorize changed inputs. Machine-local evidence is checked by the assessment command, not an unconditional portable unit test.
5. **Stress/unknowns:** publish all three requested multipliers as **partial-component sensitivities**. Do not supply missing baseline slippage as zero. No row is called an empirical execution bound or full friction pass; an extra charge matching already-embedded stop dispersion is explicitly a hypothetical additional increment.

## Conditional outcomes

| Additional assumed buffer | 1x net USD | 1.25x net USD | 1.5x net USD |
| --- | ---: | ---: | ---: |
| No imposed execution buffer, spread reference only | 318.30 | 237.46 | 156.61 |
| Baseline SL p95-sized extra buffer on SL exits | 156.57 | 35.29 | -85.99 |
| Live SL-reference-sized extra buffer on SL exits | 101.77 | -33.21 | -168.19 |
| Uniform 21.85/BTC extra round-trip buffer | -39.82 | -210.19 | -380.57 |

Higher multipliers add only the increment over the baseline effective known costs. Unknown execution/financing differences remain unavailable, so these are not qualified economic forecasts or canonical full-friction results. The outcomes demonstrate fragility under declared counterfactuals, not a production NO_EDGE verdict.

## Preservation and next gate

Eleven V1 files are preserved byte-for-byte with a manifest under `Common\Files\EdgeLab_OR4H_ClosureRework\R_20261211_V2\pre_rework`. Original sealed baseline, quote, venue and guard bundles are unchanged. Event OR4H-015 corrects rather than deletes OR4H-014.

Remaining work: justify account execution costs with suitable request/fill or bounded-scenario evidence; bind historical financing/transfer assumptions; resolve minute/tick and clock authority; register the broader DEVELOPMENT population before running it. A native delay scenario, if separately authorized and preregistered, is simulation evidence rather than a live latency measurement. No new backtest or OOS access was performed for this correction.

See the [generated assessment](SPRINT1_GATE_RECORD.md), [cost model](execution_cost_model.json), [data audit](data_qualification_audit.json) and [transfer policy](historical_cost_transfer_policy.md). Regression cases cover month/year boundaries, lot-scaled uniform stress, absent financing authority and modified-manifest rejection.

Validation: **336 focused tests passed** under explicit Python UTF-8 mode, covering the OR4H/Pivot adapters, friction framework, production verifier and append-only governance. This is a focused run, not a claim that the full repository suite ran. The known default-Windows-decoding governance-test issue is not changed by this work. No broker/terminal tools were called for this rework.
