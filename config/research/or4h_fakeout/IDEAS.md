# Deferred ideas — not preregistered or authorized experiments

These are design suggestions supplied by the owner, not locked specifications or completed candidates. Current priority remains unchanged-R1 cost/data qualification. No code, preset or new backtest is created by this list.

| Idea | Proposed mechanism | Required decisions before a child spec can lock |
| --- | --- | --- |
| H1 EMA50 directional bias | Entry filter only; preserve existing full SL/2R exit | Exact completed-H1 sampling, price/EMA comparison, long/short rules, equality handling, warm-up/missing data behavior, budget and falsification thresholds |
| Half at 1R plus breakeven | Exit-management child, separate from EMA filter | Partial-volume rounding, minimum-volume fallback, confirmation of partial fill, BE buffer/cost treatment, remaining target/management and failure states |

Do not use the combined `EMA50_1RPARTIAL` label for an EMA-only test. Combining mechanisms would require an explicitly declared bundle identity and attribution limits. A result-dependent redesign is a new hypothesis, not a retrospective correction to the parent.
