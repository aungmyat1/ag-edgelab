# LiquiditySweepReclaim v010: focused verification checklist

Prepared 2026-12-10 (Asia/Rangoon). Applies to `0.10.0-draft.4` and the source,
settings, compiler and EX5 pins in
`config/research/liquidity_sweep_reclaim_v010/manifest.json`.

The candidate has compiled with **0 errors and 0 warnings**. Runtime tests and
economic replay have not run. This checklist supplies engineering acceptance
requirements, not a completed preregistration or an edge verdict. The retired
pivot parent and the prior inspected evidence retain their existing statuses.

## Reference selection

Use primary platform documentation for tester mechanics:

- [MT5 Strategy Testing](https://www.metatrader5.com/en/terminal/help/algotrading/testing)
  for model, execution-delay, account and commission settings.
- [MQL5 tick generation](https://www.mql5.com/en/book/automation/tester/tester_ticks)
  for real versus generated ticks and missing-minute fallback.
- [Trade transaction callback](https://www.mql5.com/en/docs/event_handlers/ontradetransaction)
  for event fields, native identifiers and the absence of guaranteed event order.

Secondary resources inspected:

- [MQL5 user blog: MT5 Tick Data](https://www.mql5.com/en/blogs/post/771687)
  and [FXNX tester guide](https://fxnx.com/en/blog/mt5-strategy-tester-how-backtest-forex-strategies):
  supplementary material, not this venue's data/cost authority.
- [TradingBotExperts tester vetting](https://www.tradingbotexperts.com/blog/how-to-vet-mt5-trading-bot-strategy-tester):
  supplementary report-review guidance; not evidence about this EA.
- [ITI sweep discussion](https://internationaltradinginstitute.com/blog/after-the-liquidity-sweep-confirm-reversal-continuation-or-no-trade/)
  and [Scribd strategy document](https://www.scribd.com/document/961716482/Strategy-1):
  conceptual context only. No session levels, reclaim-hold requirement,
  continuation classification or new entry/exit rule is imported into v010.
- [ThinkMarkets link](https://www.thinkmarkets.com/en/trading-academy/forex/liquidity-sweep-trading-smart-money-guide/):
  the fetched page did not expose the substantive guide text; its contents were
  not adopted as a rule or evidence source.

Educational descriptions of liquidity collection do not prove that an OHLC
pattern measures actual stop liquidity or that this candidate has an edge.

## Stage A: identity and readiness

- [x] Separate strategy namespace; retain inspected ancestry and prior exposure.
- [x] Compile exact current source cleanly; retain both earlier build attempts.
- [x] Hash source, EX5, set, compiler, includes and compilation log.
- [ ] Freeze the remaining numerical/accounting definitions and trial budget.
- [ ] Pin exact per-job INI, model, dates, deposit, leverage and account mode.
- [ ] Pin full warm-up and evaluation history, broker clock/DST/session rules,
      contract values, dated commission/swap and execution-cost authority.
- [ ] Create/select/reopen `BTCUSD_PINNED` and reconcile imported/re-exported data.
- [ ] Demonstrate portable runtime and agent isolation without account/chart state.

No tester job is enabled by this checklist. All existing pinning gates still apply.
The draft.4 combined startup guard deliberately rejects incomplete pinning;
see [startup integration](LSR_V010_STARTUP_GUARDS.md). Example symbol/cost values
are not accepted as evidence. Runtime acceptance remains pending.

## Stage B: engineering fixtures, before unseen evidence

Use separately identified synthetic fixtures or explicitly authorized, already
exposed engineering slices after environment/data gates pass. Do not spend an
unseen window debugging instrumentation. A fixture is not economic evidence.

| ID | Required case | Acceptance evidence |
| --- | --- | --- |
| E01 | Exact hashes, inputs and initialization | Matching pins; correct custom symbol/M5/regime ON/partial OFF; wrong core configuration rejected |
| E02 | Closed-bar sweep geometry | Exact strict sweep/reclaim inequalities, body floor and additional candle geometry match source; no added hold-confirmation rule |
| E03 | Entry/cancel lifecycle | Pivot-first versus fractional fallback attributed; intended entry/SL/TP logged; cancellation threshold and broker rejection distinguishable |
| E04 | Price/points/money | Registration-time spread and fallback, point conversion, broker distances and monetary conversion independently reconciled |
| E05 | BE/trail ordering | Cost-adjusted activation, step and stop changes match source; unsuccessful modifications remain visible |
| E06 | Entire-position close | Multiple fill records aggregate by native position ID; only full completion counts as a streak outcome |
| E07 | Three net losses | At third completed net loss halt all new submissions for the rest of the job; no day/session reset; management remains active |
| E08 | Profit and zero reset | Positive net and exact net zero reset a pre-halt streak; near-zero precision policy independently tested |
| E09 | Rejected orders | No streak increment; rejection/error logged separately from a completed loss |
| E10 | Completion ordering | Sort by completed-position timestamp and declared tie-break; reordered callback delivery does not change the result |
| E11 | State loss/reinitialization | History failure, missing position/volume, truncated history, reinitialization and corrupted state cannot reopen entries after a halt |
| E12 | Costs and delayed charges | Entry/exit commission, fee and swap counted once; missing/unallocated or late charges block unverifiable streak decisions |
| E13 | Missing market/indicator data | Exercise daily, regime, pivot, H1 and M5 failures, including failures after an earlier cached PASS; no silent permissive path |
| E14 | Block assignment | Entry-time broker timestamps map to immutable half-open Y1-Y4/B1-B6 buckets; ambiguous/outside timestamps fail closed |
| E15 | Model/report consistency | Distinguish real, generated and M1-OHLC ticks; reconcile real-tick percentage, missing intervals and fallback with imported source |

The previous zero-default pivot gap has a declared static fix in draft.3:
`D1PivotGuard.mqh` validates the prior completed D1 bar, derives the exact classic
five levels, and returns explicit validity/status. All four pivot consumers
check that validity before proceeding; failures log context and stop the caller.
Both EA and calculation-fixture source compile cleanly. The ten calculation
fixture cases have **not run**; CopyRates failure/partial-history injection,
completion-time validation and refusal of actual submissions are also untested.
E13 remains **runtime-unresolved**, not passed. This fix does not establish
universal fail-closed behavior in every other indicator/history path.

## Stage C: tick and friction realism

- [ ] Use actual pinned bid/ask records and preserve sequence/time/flags. A
      `.tkc` filename alone does not establish coverage or provenance.
- [ ] For a claim of fully real-tick replay, require observed 100% real ticks
      over the evaluated interval and no unclassified fallback. MT5 can generate
      ticks for minutes missing real data, even when real-tick mode is selected.
      Otherwise classify the run as mixed/generated or stop the real-tick claim.
- [ ] Audit M1 consistency, duplicates versus valid same-millisecond ticks,
      nondecreasing time, session gaps, outliers and warm-up coverage.
- [ ] Keep modeling comparisons on development/engineering evidence. If the
      underlying completed bars are identical, their closed-bar candle geometry
      is unchanged; intrabar fills, spread gates and BE/trail/cancellation paths
      can still differ substantially.
- [ ] Pin contemporaneous spread, commission and swap applicability. Avoid
      profit-in-pips mode for net-economic claims because it omits cost handling.
- [ ] Define measured/bounded delay and slippage stress before results. MT5
      request delay applies to EA submissions/modifications, not the server-side
      triggering of an already accepted pending order. It does not establish
      queue priority, market impact or realistic pending-fill slippage.
- [ ] Random delay is sensitivity evidence, not a measured latency distribution.
      It must not become an undeclared optimization dimension or best-seed search.

## Stage D: development, then separately authorized unseen verification

1. After engineering acceptance, run only the preregistered development scope.
   The inspected 2025/2026 windows remain DEVELOPMENT_ALREADY_INSPECTED. Changing
   model, symbol namespace or broker does not erase exposure.
2. Apply the existing proposed sample, net expectancy/PF, concentration and
   equity-DD gates once their remaining definitions are frozen. A 3-loss halt
   may leave too little evidence; report starvation/insufficiency rather than
   relaxing the halt. Define campaign behavior across independently reset jobs
   before replay. Never discard the negative prefix or resume to rescue a pass.
3. Review provenance, coverage/model quality, fills and costs first; then equity
   DD, margin, sample/uncertainty, net economics and block concentration. Report
   balance DD separately. Never combine separate deposit resets into one curve.
4. Only a development survivor is eligible for an immutable freeze and separate
   unseen preregistration/exposure checks. Y1-Y4/B1-B6 apply only to their defined
   historical windows; do not force future dates into old buckets. New windows
   need their own fixed partition map before access, without altering old blocks.
5. A forward split is not automatically unseen. Walk-forward folds, costs,
   confidence/robustness policy and independent reproduction must satisfy the
   existing governance before any production-verifier verdict is possible.

## Stop, version and reporting discipline

- An observed permissive missing-data path, wrong streak increment, post-halt
  submission, source/binary mismatch, unreconciled fee/fill or exposure violation
  is an engineering/process failure. It is not automatically a NO_EDGE finding.
- A code defect can be corrected only in a declared source revision with its
  failed evidence retained. Do not tune strategy parameters against the failure.
- Daily/session cooldown, new sweep references, extra reclaim confirmation,
  altered exits, or changed block conventions require a separate v011+ design
  under the owner's version discipline. Keep v010's no-reset halt intact.
- Passing this checklist does not promote a strategy. Only the existing
  production verification authority can issue EDGE_VERIFIED from policy-complete
  evidence. Current status remains UNVERIFIED with no replay performed.
