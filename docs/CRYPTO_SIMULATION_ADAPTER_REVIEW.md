# Crypto simulation adapter capability review

Reviewed: 2026-12-09. Status: OFFLINE_DESIGN_ONLY; no candidate selected.
This is a proposed adapter acceptance boundary, not a new strategy or cost policy.

## Existing reference behavior

Source: src/ag_edgelab/engines/reference/replay.py (AG_REFERENCE_REPLAY 1.1.0).
Existing tests cover reference replay, edge cases and break-even semantics.

| Behavior | Existing reference | Adapter requirement |
| --- | --- | --- |
| Entry types | MARKET, LIMIT, STOP; expiry counted in eligible bars | Preserve specified behavior or reject that configuration explicitly |
| Order availability | Bars timestamped at/after created_at are eligible | Establish completed-bar availability from source conventions before mapping signals |
| Collision | Stop wins when stop and target are both touched | Match the versioned contract; do not depend on undocumented package defaults |
| Partial targets | Fixed allocations sum to one; realized R weighted by allocation | Retain individual fill quantities/prices and reconcile aggregate R |
| Break-even | Target-requested stop change takes effect on later bars | Include regression fixture for target/entry crossing on the same bar |
| Data end | OPEN_AT_END, remaining allocation retained; realized R only | Do not silently convert to a closed trade or add unrealized R |
| Market gaps | No separate spread, liquidity or gap-fill model | Explicit supported policy required before realistic net claims |
| Costs and funding | ExecutionResult contains gross_r, no per-fill costs/funding | Add linked evidence through a reviewed interchange extension; preserve gross result semantics |
| Portfolio | Each intent simulated independently | No overlapping capital, margin or liquidation claims without a reviewed portfolio model |

Reference behavior is an oracle for its supported subset, not measured execution
truth. Existing result contracts and frozen engines must not be reinterpreted.

## Proposed canonical interchange extension

Reuse OrderIntent and ExecutionResult without changing their existing meanings.
Before implementing, review whether existing evidence contracts can supply the
following linked records rather than introducing duplicate schemas:

- Run identity: strategy/funnel, dataset, engine version, code and simulation-policy hashes.
- Fill: run/candidate linkage, deterministic sequence, UTC time, side, quantity,
  price, entry/exit reason and source observation identity.
- Cost: fill linkage where applicable, cost type, signed cash amount, currency,
  evidence/model identity and conversion rule to R.
- Funding: position linkage, funding-event identity, timestamp, signed amount,
  notional/price basis and historical rate provenance.
- Outcome: linked fill/cost identities, realized gross/net R, remaining quantity,
  terminal status and explicit unavailable-evidence reasons.

Initial risk denominator must be frozen by the strategy/simulation contract.
Do not renormalize partial exits using a later break-even stop. Funding and rebates
can have either sign; missing evidence is not a zero cost. Do not add friction twice
when importing an engine result that already includes fees.

## Package evaluation gate

Backtesting.py is recommended by the existing roadmap, but is not installed or
declared compatible by this review. Assess a pinned release offline first using:

1. Equivalent long/short market and pending-order fixtures.
2. Partial targets and delayed break-even behavior.
3. Same-bar stop/target and entry/stop ambiguity.
4. No-fill/expiry and end-of-data open positions.
5. Quantity precision, independent-intent versus portfolio semantics.
6. Separate gross, fees, slippage and funding accounting without double counting.
7. Strategy clock/closed higher-timeframe availability and deterministic evidence.

Any unsupported required case blocks that strategy/adapter combination. Do not
silently round quantities, omit funding, flatten open trades or rewrite strategy
timing merely to fit an engine. Package substitution requires documenting the
specific mismatch against the project implementation sequence.

## Hand-calculated accounting fixture proposal

Synthetic arithmetic only; these values are not strategy parameters or market evidence.
Entry 100, initial stop 90, initial risk 10 per unit, quantity 1:

- Exit 0.5 at 110 and 0.5 at 100 => gross +0.5R.
- Total signed trading cost 0.20 cash units => net +0.48R before funding.
- Additional funding debit 0.10 => net +0.47R.
- Mirrored short: entry 100, stop 110, exits 0.5 at 90 and 0.5 at 100
  => the same gross +0.5R.

Fixture values validate formulas only. Fee schedules, spread/slippage bounds and
funding-event rules for real runs still require provenance and a versioned policy.

## Remaining decisions

Select one complete versioned strategy; specify quantity/capital and timing;
review the interchange extension and fill policies; then evaluate the package.
No acquisition, research dataset admission, performance evaluation or verification
authority is created by this review.
