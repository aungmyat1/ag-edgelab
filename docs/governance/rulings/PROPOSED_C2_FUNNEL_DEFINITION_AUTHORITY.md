# PROPOSED_C2_FUNNEL_DEFINITION_AUTHORITY

Status: **PROPOSED — awaiting owner ruling.** Written under RULING_R3_03.

## Conflict

Two different classes are both named `FunnelDefinition`:

| Module | Shape | Consumers |
|---|---|---|
| `src/ag_edgelab/contracts/definition.py` | ordered `stages: tuple[StageSpec, ...]`, each with `mode` (ALL/ANY/SEQUENCE) and `rules: tuple[RuleRef, ...]` | `funnels/compiler.py`, `funnels/runner.py`, `tests/test_r0_foundation.py` |
| `src/ag_edgelab/contracts/branching.py` | `entry_node_id` + `nodes: tuple[RuleNode, ...]` with `DecisionEdge` routing and a `sha256` identity | `funnels/graph.py`, `strategies/reference_branching.py`, `tests/test_branching_contracts.py`, `tests/test_branching_analytics.py` |

`config/governance/canonical_subsystems.json` selects an authority for the
*funnel analyzer* but names **no authority for the strategy graph**. Both
classes are live, both are tested, and neither is marked superseded.

The BTCUSDT legacy strategy **branches**: `OnTick` tries the sweep path first
and falls back to the confluence path. It therefore needs the node/edge shape,
not the linear stage shape. But the linear shape is what carries the
`FunnelStage` enum and the `StageMode` semantics that the diagnostics layer
consumes.

## Options

**Option A — `contracts/branching.py` is the strategy-graph authority
(recommended).** It already has deterministic `sha256` identity, parent/child
lineage (`FunnelVariant.parent_sha256`), freeze semantics, and per-node
`RuleVersion` hashing. The linear `contracts/definition.py` stays frozen for
its existing consumers and is not extended.

- Consequence: WP3 builds on `RuleNode`/`DecisionEdge`; the six semantic phases
  are carried as node metadata (as `contracts/diagnostic.py` already does with
  `DiagnosticRuleBinding`).
- Consequence: `contracts/definition.py` gains no new capability.

**Option B — `contracts/definition.py` is the authority.**
Requires adding branching to a linear stage model, which is a larger change and
would duplicate `DecisionEdge` routing that already exists and is tested.

**Option C — keep both, declare no authority.**
WP3 cannot proceed without inventing a third shape. Not recommended.

## Recommendation

**Option A.** It reuses the more capable, already-hashed contract, keeps the
frozen linear contract untouched, and matches the existing precedent in
`contracts/diagnostic.py` where a versioned mapping layer carries semantic
grouping without renaming anything.

## What this blocks

WP3 funnel instrumentation and candidate accounting.

## Owner answer

`null`
