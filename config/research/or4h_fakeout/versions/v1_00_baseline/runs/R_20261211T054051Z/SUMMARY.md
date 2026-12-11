# Baseline run and subsequent Sprint 1 analysis

Retrospective documentation recorded 2026-12-11. One OR4H native run; Sprint 1 reanalyzes the same 92 positions and is not independent replication.

- Candidate: OR4H_M5_FIXED0700_FAKEOUT_R1, native v1.00.
- Pins: [source/binary/preset references](../../artifact_refs.json).
- BTCUSD M5, DEVELOPMENT [2026.08.01,2026.10.01), Model 4, USD 10,000, 1:500, risk 0.5%, zero delay, all broker days.
- Engine route: isolated background startup INI, agent 3301. Native API run ID not exposed by this route; folder ID identifies the evidence bundle.
- Observed commission 0.00 USD; swap -42.95 USD; historical spread embedded in fills. Intended live account: Standard STP; live cost authority incomplete.

| Metric | Observed / recomputed result |
| --- | ---: |
| Closed positions / trading deals | 92 / 184 |
| Winning positions / win rate | 33 / 35.8696% |
| Net cash / total net R | +319.66 USD / +6.80510R |
| Average net expectancy | +0.07397R |
| Cash PF / normalized-R PF | 1.11051 / 1.11461 |
| Native maximum equity DD | 7.74% |
| Closed-position cumulative-R DD | 15.00880R |
| Longest losing streak | 12 positions |
| Canonical 95% expectancy CI | [-0.21765,+0.36829]R |
| Extra flat cash cost break-even | 3.47457 USD per position |

R DD is based on closed-position outcomes, not floating equity. Cash and R cost-break-even thresholds differ; R expectancy reaches zero at 3.59328 USD extra per position with fixed fills. No complete 1.0x/1.25x/1.5x live friction result exists.

## Data and execution audit

Native report label: 100% real ticks, 8,081,506 ticks, 17,225 bars; not independent completeness certification. Strict funnel: 127 candidates = 35 spread rejections + 92 accepted requests; all accepted orders bind to positions. Nine native self-tests pass. Sixty ready opening ranges match the later M5 crosscheck.

August 15: NOT_48_BARS observed=-1, 168 retries; later M5 range has 0/48 bars, first missing 07:00. August 29: NOT_48_BARS observed=12, 144 retries; later range has 12/48 bars, first missing 08:00. These are two skipped sessions, not 312. Tick calls failed and out-of-request-range M1 responses were rejected. Cause remains undetermined; maintenance notices are contextual evidence only. No historical bars or days were patched/removed.

## Decision

**PARK/HOLD broader execution; edge_status UNVERIFIED.** Baseline remains profitable under observed demo costs, but its confidence interval crosses zero and Standard STP live costs are not bound. No OOS opened, no candidate frozen, no parameter change made.

Evidence bundles (raw reports/logs remain outside git):

- Background: `Common\Files\EdgeLab_OR4H_Isolated_Execution\R_20261211T054051Z`, FINAL_MANIFEST.json, 52 files verified.
- Sprint 1: `Common\Files\EdgeLab_OR4H_Sprint1\R_20261211_COST_DATA_V1`, MANIFEST.json, 18 files verified.

Detailed records: [background comparison](../../../../BACKGROUND_RESULTS.md), [Sprint 1 findings](../../../../SPRINT1_FINDINGS.md), [machine summary](../../../../sprint1_result.json). The Pivot comparison differs in entry and exits simultaneously; it is a family comparison, not a causal filter test.
