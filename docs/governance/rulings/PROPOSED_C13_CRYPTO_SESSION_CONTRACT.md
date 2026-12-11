# PROPOSED_C13_CRYPTO_SESSION_CONTRACT

Status: **PROPOSED — awaiting owner ruling.** Written under RULING_R3_03.

## Conflict

`src/ag_edgelab/data/authority/session.py` declares exactly two session
contracts, both 24x5:

- `SPOT_FX_NY_1700` — Sunday 17:00 to Friday 17:00 America/New_York
- `CME_METALS_CHICAGO_1700` — Sunday 17:00 to Friday 16:00 America/Chicago,
  with a daily 16:00–17:00 halt

`contract_for(symbol)` raises for any symbol not in
`SYMBOL_SESSION_CONTRACT`, with the stated reason: *"refusing to assume a
weekly boundary, which would corrupt every coverage statistic."*

`data/authority/quality.py::assess_year` measures `expected_bars`,
`missing_bars`, `coverage_pct` and `weekend_observations` **against the declared
session windows**. BTCUSDT trades 24/7, so:

- every weekend hour would be counted as a `weekend_observation` anomaly;
- `expected_bars` would be ~28% too low;
- `coverage_pct` would be meaningless;
- the gap inventory would be dominated by a boundary that does not exist.

The module's own design note is explicit that a wrong weekly boundary
"silently corrupts every missing-bar and coverage % number downstream".

## Options

**Option A — declare a 24/7 contract (recommended).**

```python
CRYPTO_24_7 = SessionContract(
    contract_id="CRYPTO_24_7_UTC",
    venue_timezone="UTC",
    open_weekday=MONDAY, open_hour=0,
    close_weekday=MONDAY, close_hour=0,   # full 7-day span
    description="Continuous 24/7 crypto market; no weekly close, no daily halt.",
)
```

- Consequence: `expected_bars` becomes the true continuous grid, so gaps are
  real provider holes rather than a phantom weekend.
- Consequence: `weekend_observations` becomes 0 by construction for crypto,
  which is correct.
- Consequence: `resolve_session_contract` gains a third candidate; the
  data-driven resolution must still pick the right one, and a 24/7 series will
  match the 24/7 contract uniquely.

**Option B — bypass the session layer for crypto.**
Compute coverage against a naive continuous grid without a declared contract.

- Consequence: the declared-contract discipline is lost, and the module's
  fail-closed `contract_for` is worked around rather than satisfied.

**Option C — keep crypto undeclared and block the quality gate.**
No `QualityVerdict` can be produced, so WP2 cannot fail closed on gaps.

## Recommendation

**Option A.** It satisfies the existing fail-closed design instead of bypassing
it, and it makes the gap inventory meaningful. The contract must be declared
with an explicit `contract_id` so it is visible in every quality report.

## What this blocks

WP2 gap inventory, coverage percentage, and the data-quality verdict.

## Owner answer

`null`
