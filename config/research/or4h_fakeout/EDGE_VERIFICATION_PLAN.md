# OR4H: shortest defensible edge-verification plan

Prepared 2026-12-11. Planning only: no new backtest, OOS access, data acquisition, strategy mutation or verification verdict is authorized by this document.

## Objective and scope

Attempt to falsify the unchanged `OR4H_M5_FIXED0700_FAKEOUT_R1` quickly. A valid outcome is EDGE_VERIFIED, NO_EDGE or INSUFFICIENT_EVIDENCE; profitable results and a completion date cannot be guaranteed.

### Sprint 1 status as of 2026-12-11

The seven-day spread study (`601,127` updates across `56` windows) confirms the `$17.03 / $17.11` profile is tight
and stable (`$17.12` at `p99`), adding only `$1.36` across all `92` positions at `p95` and leaving `+$318.30` net
before additional execution costs (`~$3.46`/position). Sprint 2 and OOS stay paused: the `95%` expectancy interval
still crosses zero (`-0.218R` to `+0.368R`), observed stop-loss reference differences reach `$21.85` per BTC, and
`edge_status` remains `UNVERIFIED`.

| Area | Current state | Meaning for Sprint 1 exit |
| --- | --- | --- |
| Live spread stability | `$17.03` median, `$17.11` p95, `$17.12` p99 across `601,127` updates (`56` windows, 7 days); `$1.36` extra across 92 trades (`+$318.30` remaining). | Spread is characterised for the sampled window and adds minor incremental cost versus the `$319.66` baseline. |
| Tail SL reference variance | Observed stop-loss reference differences up to `$21.85/BTC` in broker history. | Real execution/reference dispersion; must be bound by explicit execution-cost assumptions, not treated as a fixed guarantee. |
| Statistical and data readiness | 95% expectancy CI spans `-0.218R` to `+0.368R`; `edge_status` is `UNVERIFIED`. | Needs a historical cost-transfer policy and DEVELOPMENT data qualification (tick/M5 coverage plus the Aug 15/29 skips) before Sprint 2. |

Sprint 1 closure artifacts: [execution_cost_model.json](execution_cost_model.json),
[historical_cost_transfer_policy.md](historical_cost_transfer_policy.md),
[data_qualification_audit.json](data_qualification_audit.json), [sprint1_gate_record.json](sprint1_gate_record.json).
The corrected V2 readiness assessment is `INSUFFICIENT_EVIDENCE`; the candidate is neither rejected nor promoted. The assessment is complete, while evidence gaps remain open. See [rework record](SPRINT1_CLOSURE_REWORK.md). The V1 guessed financing surcharge and uniform-tail cash figures are withdrawn.

### Remaining steps to a clean Sprint 1 gate

1. **Lock justified execution-cost assumptions.** Convert the `$21.85/BTC` observed SL-reference tail and any
   slippage/latency bound into a documented conservative execution-cost model rather than `$0` extra cost. Check
   how much of the remaining `+$318.30` survives justified additional execution costs. Retain recorded financing once; a historical financing difference stays unavailable until dated terms, rollover boundaries/prices and daily multipliers are bound. Current rates cannot be added again over the baseline. Requires account-specific request/fill or justified execution evidence, which does not yet exist.
2. **Apply the historical cost-transfer policy.** Use [historical_cost_transfer_policy.md](historical_cost_transfer_policy.md)
   to avoid double-counting embedded spread and to define how `1.0x`, `1.25x` and `1.5x` stress applies to
   incremental and explicit costs only.
3. **Complete DEVELOPMENT data qualification.** Audit tick and 48-bar `[07:00, 11:00)` M5 coverage for candidate
   dates, keeping the August 15 (`0/48` bars) and August 29 (`12/48` bars, `2,455` first-hour ticks) skips intact
   without synthesising bars.
4. **Take the Sprint 1 verdict.** Ready for Sprint 2 only when all three gates close with provenance and
   after-cost economics leave viable headroom; otherwise stop with `INSUFFICIENT_EVIDENCE` or `NO_EDGE`.

Primary scope: VT Markets BTCUSD CFD on MT5 M5, fixed broker-server 07:00–11:00 opening range, all broker days, existing risk/entry/exit rules. Bybit BTCUSDT perpetuals require a separate adaptation and venue-specific evidence campaign. Broker-clock semantics, spread, financing and contract sizing cannot be transferred silently.

Current DEVELOPMENT baseline: +319.66 USD, PF 1.1105, 92 closed positions, 7.74% equity DD on [2026.08.01, 2026.10.01). Net includes swap -42.95 and observed commission zero. Average net is 3.4746 USD/position. The baseline is known evidence and cannot become fresh OOS. Two incomplete opening-range sessions are disclosed. See BACKGROUND_RESULTS.md and its 52-file external evidence manifest.

## Execution architecture

Keep the three retained installations only. Use the existing isolated `C:\Users\aungp\AppData\Local\EdgeLab\MT5Research` and local agent 3301 for sequential background native MT5 jobs. Do not launch competing jobs against its mutable profile/report slots. Run read-only Python analysis on captured artifacts concurrently with the next DEVELOPMENT job. No additional terminal, cloud account or platform migration is needed for this stage.

Use unique output directories and capture each native report, orders, deals, full decoded agent log, preset, configuration and source/binary hashes immediately. Research live trading and DLL imports remain disabled. Main-terminal charts, EAs and settings remain untouched. No broker orders or automated demo execution are part of this plan.

## Sprint 1 — cheap falsification and evidence readiness

Engineering target: one working day if existing evidence and price archives suffice. This is an estimate, not a promised runtime.

Two workstreams can overlap:

1. Economics and canonical adapter
   - Reuse all 92 reconciled positions. Import native fills into canonical evidence with candidate/order/position identity, raw price PnL, commission, swap and initial planned-risk denominator. Independently recompute net R, PF and DD; never submit caller aggregates as authority.
   - Bind UTC timestamps to the broker-server calendar with a documented offset schedule. Preserve fixed 07:00 broker-clock behavior across historical offset changes. Do not infer offsets from the computer clock.
   - Obtain campaign-specific, provenance-backed spread, commission, financing and execution-cost evidence. Zero commission in this demo report alone does not establish the intended account's commission schedule.
   - Measure or conservatively bound extra slippage/latency using an explicit method. Never invent cost values. Publish the incremental round-trip cost budget: the present baseline becomes nonpositive at an average additional 3.4746 USD per position, holding trades fixed.
   - Avoid double-counting historical spread and recorded swap. Define which already-embedded costs and incremental costs each stress multiplier covers. Distinguish after-the-fact cost sensitivity from executable delayed fills and changed signals.
   - Run a diagnostic confidence interval and a day/session-block bootstrap on known DEVELOPMENT outcomes. These diagnose fragility and do not replace the canonical verifier's trade bootstrap.
2. Coverage and exposure registry
   - Inventory available tick history without inspecting reserved-window strategy outcomes. Record all prior strategy-family exposure, including the two-year MT5 research and other rule-family comparisons, conservatively.
   - Register exact DEVELOPMENT, proposed fresh OOS, walk-forward and sealed partitions before evaluating them. Absence from the OOS log alone is not proof of unseen data. Do not choose dates from their profitability.
   - Audit tick fallback, discarded/corrected minutes, missing bars and source hashes. Decode UTF-16 logs correctly. The report's 100% label is insufficient by itself.
   - For August 15/29, retain the skip evidence and investigate historical coverage. Never synthesize the missing opening range or remove losing/invalid sessions after inspecting results.

Deliver: `campaign_contract.json`, `dataset_roles.json`, `exposure_review.json`, `friction_binding.json`, canonical baseline trades and `baseline_economics.json`, with immutable input hashes.

Exit: source/binary/preset identities resolve, cash/R reconciliation closes, and costs/coverage are adequately bound for the next claim. If even the observed-window result fails realistic costs, stop this verification attempt and record a DEVELOPMENT rejection. Missing cost/data authority means INSUFFICIENT_EVIDENCE, not an invented net result.

## Sprint 2 — unchanged-rule DEVELOPMENT qualification

Engineering target: one to two further working days, dependent on history synchronization and replay time. Do not consume reserved OOS to fill a DEVELOPMENT sample shortage.

- Preregister a fixed batch of available, already-authorized DEVELOPMENT periods covering substantially more than the current two months, preferably at least 12 months across distinct conditions. Dates remain unassigned until exposure/coverage review; no historical interval is automatically fresh.
- Search budget for this first campaign: zero behavior-changing variants. Keep the 07:00 anchor, weekends, 2R exits, risk and spread gate unchanged. Do not rerun the losing Pivot arms.
- Stream each completed native export into the same adapter. Evaluate monthly/session results, net expectancy R, PF, equity DD, cost sensitivity, directional/regime dependence and concentration in a few trades or months.
- Aim for roughly 300–500 DEVELOPMENT positions for diagnosis where history allows, not as a universal proof threshold or permission to keep extending a favorable result. Sample size does not substitute for confidence or robustness. Fix the stopping schedule before running.
- Run measured/bounded execution-delay scenarios in native real-tick mode. Cost-only recalculation cannot reveal skipped fills, changed entries or state-path changes caused by latency.
- Preregister a small parameter-neighborhood diagnostic on DEVELOPMENT only, following the existing stability authority. Example axes are adjacent clock anchors and modest ATR/stop settings; every behavior-changing neighborhood is a separately identified research child. These are robustness probes, not a search for a replacement winner. Counts, values and pass rules must be frozen before results are read.
- Keep a strict native parent/control fixture to detect accidental code changes. Distinguish run-boundary effects from trade mismatches.

Deliver: `development_batch_contract.json`, per-job immutable evidence, full search/child ledger, `development_qualification.json`, and cost/delay/stability diagnostics.

Exit: sufficient reconciled data; positive after-cost expectancy; no decisive cost, concentration or regime failure; acceptable preregistered risk; and passing applicable promotion/stability checks. Do not invent PF 1.2 or 300 trades as canonical verification thresholds. A failed unchanged candidate returns to DEVELOPMENT or is parked; it does not advance merely because OR4H won the four-arm comparison.

## Sprint 3 — freeze, fresh verification and independent parity

Engineering target: several further working days only if legitimate unseen historical partitions and evidence authorities exist. Otherwise reserve future observations; calendar waiting cannot be compressed through additional backtests.

Before any OOS open:

- Freeze the exact strategy/rules, parameters, native source/binary/compiler identity, adapter, dataset partitions, cost authority, regime classifier, parameter-neighborhood evidence and statistical/evaluation policy.
- Register the candidate, exact OOS exposure event, and fixed evaluation schedule. Include related-strategy selection history. Pin the existing canonical verifier policy rather than weakening it for this strategy.
- Arrange at least three chronological walk-forward evaluation folds with clean training/evaluation separation, boundaries and position carry rules. Reuse price bytes where legitimate, never reuse DEVELOPMENT-known outcomes as unseen verification. Document any relationship between aggregate OOS and fold evidence; they are not automatically independent replications.
- Prepare the smallest independent event-driven replay adapter needed to reproduce the same rules and tick/bid-ask semantics. Follow the repository's approved adapter sequence or record an explicit audited exception. Independent implementation must not simply relabel the MT5 trade export as another engine.

Then, without strategy changes:

- Evaluate the preregistered unseen partitions once, importing native evidence immediately.
- Evaluate chronological fold stability and the frozen regimes; recompute the canonical confidence interval and friction stress evidence.
- Complete independent per-trade parity on identical designated populations, with all unexplained signal/fill/exit drift resolved. Compare rule semantics separately from venue/fill-model discrepancies.
- Resolve content-addressed evidence through EdgeLab's production verification boundary. Save the signed/hash-sealed verdict artifact and every failed gate.

If OOS fails, reject the frozen candidate under its identity. Any redesign creates a new candidate and needs new valid unseen evidence; the failed window is not reusable as fresh OOS. No repeated peeking until the confidence interval turns positive. A sample extension needs an advance-specified schedule and applicable statistical governance, not an after-the-fact stopping rule.

## Existing canonical verification requirements

Authority: `src/ag_edgelab/verification/production.py`, `EDGE_VERIFICATION_V1`, policy hash `7ca7ec59c7868bc93b4c5cf5ee58babd51ab99a18876f2cfef647445532f33b3`. This list summarizes the inspected implementation; all coherence, provenance and per-trade checks still apply.

| Gate | Current implementation requirement |
| --- | --- |
| OOS economics | At least 30 trades, expectancy R > 0, PF > 1, maximum DD <= 20R |
| Statistical evidence | Lower bound of the canonical 95% expectancy bootstrap > 0; 5,000 resamples, seed 0 |
| Friction stress | Positive expectancy at required 1.0x, 1.25x, 1.5x modeled friction; coherent evidence and nonincreasing results |
| Walk-forward | At least 3 coherent folds with >=30 trades each; positive expectancy in >=60% of folds |
| Regimes | Coherent frozen classifier/evidence; sample >=10 per evaluated regime and positive regime expectancy |
| Parameter stability | Passing authority-backed DEVELOPMENT stability evidence |
| Independent parity | Trade-count difference <=1, expectancy difference <=0.02R, plus required per-trade parity |
| Provenance | Frozen-before-open, ledger-derived unseen state, correct dataset roles and coherent evidence bindings |

Thirty trades is a software population floor, not evidence that uncertainty is adequately small. The present 7.74% drawdown cannot be compared directly with the 20R gate without canonical R accounting.

## Fastest next implementation order

1. Implement a tested OR4H native-to-canonical adapter by extending the reconciled exports, with no EA rule changes.
2. Produce current-window cost-break-even and uncertainty diagnostics while preparing the exposure/coverage and cost-authority contracts.
3. Preregister and execute one fixed broader DEVELOPMENT batch in the existing hidden terminal, auditing each completed job concurrently in Python.
4. Stop early on a decisive qualification failure. Build fresh-OOS and independent-engine evidence only for a surviving frozen candidate.

This sequence minimizes wasted computation and preserves the possibility of a valid verdict. It does not guarantee that the strategy has an edge.

## References

- Local authority: README.md; docs/ARCHITECTURE.md; docs/AGENT_IMPLEMENTATION_GUIDE.md; governance candidate/OOS/contamination records; verification/production.py.
- [MetaTrader native testing and execution delays](https://www.metatrader5.com/en/terminal/help/algotrading/testing).
- [Real versus generated ticks and variable historical spreads](https://www.metatrader5.com/en/terminal/help/algotrading/tick_generation).
- [Startup INI and execution-mode settings](https://www.metatrader5.com/en/terminal/help/start_advanced/start).
