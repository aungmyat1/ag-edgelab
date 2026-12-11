# Sprint 1 corrected readiness assessment (V2)

**INSUFFICIENT_EVIDENCE — HOLD Sprint 2/3; edge_status UNVERIFIED.** Assessment complete; evidence gaps remain open. No native replay, OOS evaluation or strategy change.

V1 artifacts are preserved externally under EdgeLab_OR4H_ClosureRework/R_20261211_V2/pre_rework. V1 financing and uniform-tail figures are withdrawn.

| Additional hypothetical buffer | 1x net USD | 1.25x net USD | 1.5x net USD |
| --- | ---: | ---: | ---: |
| spread_only_reference | 318.30 | 237.46 | 156.61 |
| additional_baseline_SL_p95_buffer | 156.57 | 35.29 | -85.99 |
| additional_live_SL_reference_buffer | 101.77 | -33.21 | -168.19 |
| uniform_roundtrip_reference_buffer | -39.82 | -210.19 | -380.57 |

These are partial-cost counterfactuals, not full friction passes. Baseline slippage and live financing differences are unavailable, not zero. Uniform price buffers are multiplied by lots once; stop and uniform scenarios do not stack.

Recorded swap -42.95 USD is preserved. Historical rollover prices, effective terms and daily multipliers are missing, so predicted financing and extra financing remain null. Calendar-midnight diagnostics are not fee counts.

DQ-1/3/4 remain blocked; DQ-2 is partial. DQ-5 recorded log/control evidence passes after correction, with fresh launch checks still required. No older unsafe snapshot is presented as the latest state.

All seven independently pinned manifest roots and their 238 files are verified, together with source, binary, preset and canonical-trade hashes. See [machine gate](sprint1_gate_record.json), [cost model](execution_cost_model.json), [data audit](data_qualification_audit.json) and [transfer policy](historical_cost_transfer_policy.md).
