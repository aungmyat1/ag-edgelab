# AG EdgeLab Project Charter

**Status:** Canonical owner objective and development method, confirmed
2026-12-12. Detailed engineering contracts remain in the architecture,
implementation guide, and roadmap linked below.

## Owner objective

> “I want to get a verified edge strategy to run on FX and crypto.”

Develop and independently verify one strategy candidate intended to run across
both FX and crypto. The candidate uses one shared, versioned strategy/funnel
identity. Any market-specific symbols, timeframes, parameters, sessions,
execution assumptions, data partitions, and friction bindings must be explicit,
preregistered, and included in that frozen identity. There are no hidden
per-market adjustments.

Each market must satisfy its own preregistered evidence and verification gates.
Evidence may not be pooled to hide failure in either market. The candidate is
cross-market verified only when the policy-defined requirements pass for both.
This is the program ambition, not a promised result or permission to keep
searching until a positive result appears.

EdgeLab is research and verification software, not an execution service. A
verified candidate may be considered by a separately governed downstream
system, including a demo-validation process. EdgeLab itself does not connect to
broker accounts or place, modify, or cancel orders.

## What counts as a valid result

The product succeeds by producing the evidence-supported terminal verdict for
the frozen claim:

- `EDGE_VERIFIED` only when all required identity, data, exposure, economic,
  friction, uncertainty, robustness, and provenance gates pass.
- `NO_EDGE` only when coherent evidence supports a negative conclusion at the
  tested claim level.
- `INSUFFICIENT_EVIDENCE` when evidence is missing, invalid, underpowered, or
  authority is unresolved.

The program aims to find a cross-market survivor; the verification system must
not manufacture one. An honest negative or inconclusive result is preferable
to a false positive.

## Current evidence and implementation status

As of 2026-12-12:

- The candidate ledger records prior rejected, blocked, and research-only work;
  it does not establish an `EDGE_VERIFIED` FX-and-crypto candidate.
- Multi-year FX data authority is recorded as established. The real crypto data
  authority remains insufficient; synthetic crypto data is not edge evidence.
- Repository-level friction authority remains missing. Strategy-level economic
  claims therefore remain blocked wherever required friction is not established.
- OR4H Fakeout v1.00 is recorded as `UNVERIFIED` / `DEV_SCREENED` in the
  authoritative candidate ledger; no
  production edge verdict exists. A BTCUSD CFD DEVELOPMENT baseline is
  recorded, but its uncertainty and unresolved cost/data/exposure authority
  leave Sprint 1 at `INSUFFICIENT_EVIDENCE`; no OOS has been opened.
- Generic funnel, identity, ledger, analytics, and verification foundations
  exist. The real-strategy Funnel MVP is still incomplete: authoritative
  candidate generation, event/run identity and complete accounting, and a
  defensible downstream outcome policy for rejected candidates remain required.

These are implementation/evidence states, not candidate verdicts. The
authoritative registries and their tests govern any later status change.

The immediate OR4H campaign objective is to determine whether governed
backtests establish an edge for the unchanged owner-supplied OR4H Fakeout
v1.00. Existing results are from a known BTCUSD CFD DEVELOPMENT window; they
are not unseen verification evidence and do not establish an edge. Sprint 1
is `INSUFFICIENT_EVIDENCE`, OOS has not been opened, and the prior replay
budget is consumed. The campaign plan defines the evidence-gated next steps.
This single-market campaign does not by itself satisfy the broader FX-and-
crypto owner objective; other markets need independent bindings and evidence.
See the [OR4H edge-determination plan](OR4H_VALIDATION_PLAN.md).

## Development method

1. **Specify the claim before testing.** Define the strategy rules, shared
   behavior, market bindings, evaluation population, outcome model, metrics,
   acceptance gates, and search budget. Resolve ambiguous semantics rather than
   infer them from names or code.
2. **Admit and partition evidence.** Bind source, timestamps, quality, hashes,
   market/session conventions, and exposure status. Separate DEVELOPMENT from
   unseen/OOS and sealed holdout. Unknown exposure is not fresh.
3. **Establish a deterministic baseline.** Evaluate chronologically with no
   future-data access. Record every candidate, including rejects, routes,
   no-trade terminals, and failure reasons; reconcile populations and outcomes.
4. **Diagnose before changing rules.** Use flow and economic measures to locate
   hypotheses for investigation. A weak-funnel label is not causal proof. Do
   not invent trades or outcomes for rejected candidates; use counterfactual
   attribution only under an explicit, validated methodology.
5. **Run controlled DEVELOPMENT experiments.** Preregister each mutation,
   parameter/binding, comparison, trial budget, stopping rule, and decision
   policy. Give behavior changes new immutable identities; preserve parents,
   failed children, and the complete search ledger. Compare on the same
   authorized DEVELOPMENT population.
6. **Judge economic quality and uncertainty.** Use canonical outcomes,
   justified friction, expectancy/R, drawdown, sample uncertainty,
   concentration, temporal/regime robustness, and multiple-testing controls.
   Win rate and isolated best results are diagnostics, not optimization proof.
7. **Promote and freeze only a survivor.** Pass the declared DEVELOPMENT
   promotion gates, then freeze exact code, rules, market bindings, data,
   engine, ledger, and outcome hashes. No rule or binding changes after freeze.
8. **Verify behind a separate authority boundary.** Only the verifier may open
   authorized unseen evidence and recompute the final claim. OOS and sealed
   holdouts are never tuning data; external engines are evidence producers, not
   verdict authorities.
9. **Keep release authority separate.** A verified result does not itself
   authorize demo or live execution. Any downstream operational validation
   requires its own owner approval and controls.

## Prioritized implementation plan

1. **WP-F0 — scope and lineage.** Protect the mainline, canonical subsystem
   selections, append-only ledgers, consumed OOS history, and no-execution
   boundary. Define the cross-market claim contract before candidate evaluation.
2. **Data and friction authority.** Implement and qualify a real crypto data
   adapter against the governance contract, and establish applicable,
   component-level friction authority for both market tracks. The current crypto
   data and repository friction gaps block a valid cross-market economic claim.
3. **WP-F1–F4 — real-strategy funnel MVP.** Complete canonical market inputs,
   immutable rule/funnel contracts, chronological candidate generation and
   ledgering, then auditable phase/rule diagnostics with explicit limits on
   counterfactual outcomes.
4. **WP-F5–F8 — economic experiments.** Add a minimal simulation adapter,
   economic metrics, immutable parent/child comparisons, and branching with
   complete accounting. Keep DEVELOPMENT experiments preregistered and bounded.
5. **WP-F9 — frozen handoff.** Produce a content-addressed cross-market
   candidate manifest containing shared rules and all per-market bindings.
6. **WP-F10–F12 — optional scale and parity.** Add vectorbt development
   experiments, Freqtrade diagnostics, and LEAN independent parity only when
   their contracts and the candidate's evidence needs justify them.
7. **Verification and downstream release.** Complete PRE-OOS and each
   authorized market-specific verification gate under the governing registries.
   Do not expose OOS or holdout to development. Consider demo validation only
   after a verified candidate and separate authorization.

The immediate strategy-specific objective is to determine whether existing
and, only after gates and authorization, future governed backtests support a
verified edge for OR4H Fakeout v1.00. The existing BTCUSD CFD baseline is
DEVELOPMENT-known and remains inconclusive; the consumed replay budget and
open Sprint 1 evidence gaps block further runs. Follow the upgraded
[OR4H campaign plan](OR4H_VALIDATION_PLAN.md). This does not replace or bypass
the generic Funnel MVP, data, friction, exposure, or verification work packages
above, and it does not establish the overall FX-and-crypto objective.

Detailed package acceptance criteria are in
[the implementation roadmap](FUNNEL_DEVELOPMENT_AND_EDGE_VERIFICATION_ROADMAP.md);
architecture boundaries are in [ARCHITECTURE.md](ARCHITECTURE.md), and
implementation-agent requirements are in
[AGENT_IMPLEMENTATION_GUIDE.md](AGENT_IMPLEMENTATION_GUIDE.md).

## Authority and change control

This charter defines the owner objective and development method. It does not
override candidate, data, friction, exposure, OOS, or subsystem governance.
Those registries remain authoritative and append-only. The detailed roadmap
defines implementation sequencing; the architecture and implementation guide
define system contracts. The 2026-10-06
[Master Implementation Plan](MASTER_IMPLEMENTATION_PLAN.md) is retained as a
historical record, not current status or launch authorization.
