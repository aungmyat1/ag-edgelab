# PROPOSED_C4_CRYPTO_PRICE_DECIMALS

Status: **PROPOSED — awaiting owner ruling.** Written under RULING_R3_03.

## Conflict

`src/ag_edgelab/data/authority/schema.py` declares price precision for exactly
four FX/metals symbols:

```python
PRICE_DECIMALS: dict[str, int] = {
    "EURUSD": 5, "GBPUSD": 5, "USDJPY": 3, "XAUUSD": 3,
}
```

`CanonicalBar` fails closed on any undeclared symbol:

```python
if self.symbol not in PRICE_DECIMALS:
    raise SchemaViolation(f"symbol {self.symbol!r} has no declared price precision")
```

So **no BTCUSDT bar can be represented in the canonical schema**, and
`canonical_dataset_hash` — the dataset identity used by every downstream
contract — cannot be computed for crypto.

The module's own docstring states the rule: *"A quote carrying MORE decimals
than this is a PRICE_PRECISION_ANOMALY and is classified, never silently
rounded."* Adding a symbol is therefore a declared contract change, not a
convenience.

Bybit's published BTCUSDT contract (`reference/bybit_btcusdt_instrument.json`,
`retCode 0`) states `priceScale: "2"` and `tickSize: "0.10"`, i.e. **1 decimal
place** of price precision.

## Options

**Option A — extend `PRICE_DECIMALS` with `"BTCUSDT": 1` (recommended).**
One line, one declared value, sourced from the exchange's own instrument
metadata. `tick_size("BTCUSDT")` then returns `0.1`, matching
`contracts/instrument.py::BYBIT_BTCUSDT_LINEAR_PERP`.

- Consequence: the FX authority's behaviour is unchanged (its four symbols keep
  their values); the module gains one entry.
- Consequence: `PRICE_DECIMALS` becomes a mixed-asset-class table, which is a
  semantic widening of a module currently scoped to FX/metals.
- Risk: `tests/test_data_authority_r1.py` and the FX quality gates iterate
  declared symbols; a new entry must not change any FX number. This is
  verifiable by running the full suite.

**Option B — add a separate crypto schema module.**
`data/authority/crypto_schema.py` with its own `PRICE_DECIMALS` and its own
`CanonicalBar`-equivalent. Zero risk to the FX authority.

- Consequence: two canonical bar schemas exist, and `canonical_dataset_hash`
  must be duplicated or parameterized.
- Consequence: more code, and a second place for the schema banner/column
  contract to drift.

**Option C — keep BTCUSDT undeclared and block acquisition.**
No crypto dataset identity can be produced. WP2 cannot start.

## Recommendation

**Option A**, because the value is exchange-sourced and unambiguous, the change
is one declared entry, and the full suite verifies that no FX number moved.
Option B is the correct fallback if the owner wants the FX authority's symbol
table to remain FX-only.

## What this blocks

WP2 data acquisition and `canonical_dataset_hash` for crypto.

## Owner answer

`null`
