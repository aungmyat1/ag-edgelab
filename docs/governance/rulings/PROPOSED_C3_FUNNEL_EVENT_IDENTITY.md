# PROPOSED_C3_FUNNEL_EVENT_IDENTITY

Status: **PROPOSED — awaiting owner ruling.** Written under RULING_R3_03.

This proposal covers **two** related blocked decisions: the opportunity unit
and the funnel-event identity. They are combined because the second cannot be
settled without the first.

## Conflict 1 — opportunity unit

The source evaluates **once per new closed M5 bar**:

```mql5
if(g_autoEnabled && IsNewBar() && !HasOpenPositionOrOrder(InpMagicAuto))
```

and suppresses a repeat signal on the same bar via `g_lastDivTime`. So the
natural denominator is *closed M5 bars*, while the natural numerator is
*emitted signals*. The two differ by a large factor, and the choice sets every
`input_n`, `flow_pct` and `pass_n` in the funnel.

`docs/AGENT_IMPLEMENTATION_GUIDE.md` section 6 requires
`input_n = pass_n + fail_n + routed_or_terminal_n` and forbids any candidate
disappearing. A denominator of "emitted signals only" would make every
suppressed candidate vanish, which is exactly what the guide forbids.

## Conflict 2 — funnel event identity

`contracts/branching.py::FunnelEvent` carries
`event_id, timestamp, symbol, dataset_sha256, funnel_sha256, node_id,
rule_version, input_json, output, outcome, measurements_json, trade_id`.

It has **no `run_id`, no `candidate_id`, and no `sequence_no`**. This is
recorded as an explicit Arena gap in `docs/ARCHITECTURE.md` section 11 and in
`docs/FUNNEL_DEVELOPMENT_AND_EDGE_VERIFICATION_ROADMAP.md` ("Arena integration
gaps"). Without them, per-candidate funnel accounting and parent/child lineage
cannot be expressed.

## Options

**Option A — one opportunity per closed M5 bar; add a new event contract
(recommended).**

- Denominator: every closed M5 bar in the evaluated window, after warmup.
- Suppressed signals are recorded as explicit terminal dispositions
  (`SUPPRESSED_DUPLICATE_SIGNAL`, `SUPPRESSED_POSITION_OPEN`), never dropped.
- A **new** contract (e.g. `contracts/funnel_event_v2.py`) adds `run_id`,
  `candidate_id`, `sequence_no`, `parent_candidate_id` and `disposition`.
  `contracts/branching.py::FunnelEvent` is left byte-identical so its existing
  hashes and tests are unaffected.

**Option B — one opportunity per emitted signal.**
Simpler, but violates the no-disappearing-candidate invariant and makes
`flow_pct` incomparable to any bar-based denominator. Not recommended.

**Option C — reuse `optimization/funnel_optimizer.EventRow`.**
It already has `sequence_no`, tri-state `RuleState` (PASS/FAIL/NOT_EVALUABLE),
`candidate_id`, `event_id`, and a content-addressed `EventTable.sha256`. It is
DEVELOPMENT-only by construction and its `RelaxedReplay` already implements
"unreached is not failed".

- Consequence: no new contract is needed; WP3 becomes an adapter.
- Consequence: `EventRow` is shaped for the optimizer's reference-outcome
  model, so the OUTCOME phase would need a separate outcome record (which the
  six-phase mapping already requires).

## Recommendation

**Option A** for the denominator (it is the only reading that satisfies the
no-disappearing-candidate invariant), and **Option C** for the event contract
(reuse `EventRow` rather than adding a third event shape), with a separate
outcome record for the OUTCOME phase.

If the owner prefers a dedicated funnel-event contract over `EventRow`,
Option A's new-contract variant is the fallback.

## What this blocks

WP3 funnel instrumentation, candidate accounting, and every funnel denominator.

## Owner answer

`null`
