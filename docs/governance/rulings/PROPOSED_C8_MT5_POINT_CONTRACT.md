# PROPOSED_C8_MT5_POINT_CONTRACT

Status: **PROPOSED — awaiting owner ruling.** Written under RULING_R3_03.

## Conflict

Every monetary distance in the source is expressed in **points** and converted
with `_Point`:

```mql5
outSL = rates[1].low - (InpSlBufferPoints * _Point);   // 30 points
double tol = InpPivotTolPoints * _Point;               // 150 points
double beBuf = InpBeBufferPoints * _Point;             // 500 points
double minStep = InpTrailStepPoints * _Point;          // 30 points
trade.SetDeviationInPoints(InpSlippagePoints);         // 10 points
```

`_Point` is `1 / 10^Digits` for the **tester symbol**. The captured ini records
`Symbol=BTCUSD` but contains **no `Digits` and no `Point`**. The preparation
workspace's `config/point_mapping.json` marks every conversion
`PROVISIONAL: source point 0.01 must match tester symbol specification`, and
`config/bybit_mapping.json` states the policy:

> Preserve monetary distance before tick rounding; never substitute Bybit tick
> size for MT5 `_Point`.

The two candidate readings differ by 10x:

| Reading | `_Point` | 500 points | 30 points |
|---|---|---|---|
| 2-digit BTCUSD | 0.01 | 5.00 | 0.30 |
| 1-digit BTCUSD | 0.10 | 50.00 | 3.00 |

Bybit's tick size is 0.10. Substituting it for `_Point` would silently change
every stop, buffer and tolerance by an order of magnitude.

## Options

**Option A — supply the tester symbol specification (recommended).**
The owner provides the original tester's `Digits`/`Point` (or the MT5 symbol
specification export). The conversion becomes PROVEN and the identity is
finalized with a verified point contract.

**Option B — declare the point contract UNPROVEN and preserve source distances.**
Bind the source monetary distances as *declared, unverified* values, keep the
conversion status `UNPROVEN`, and forbid any claim of MT5 parity. Replay may
proceed only with this limitation stated in every report.

**Option C — block RISK.**
No stop geometry, spread-to-SL gate or sizing may be evaluated. The funnel can
still be built and tested on synthetic fixtures.

## Recommendation

**Option A** if the specification can be produced — it is cheap and removes the
ambiguity entirely. Otherwise **Option B**, because it preserves the source's
own arithmetic instead of inventing a tick size, and it fails closed on the
parity claim rather than on the whole funnel.

**Option C is not recommended** as a default: it blocks the RISK phase for a
reason that a declared limitation can honestly carry.

## Explicitly forbidden

Substituting Bybit's 0.10 tick size for `_Point`. That is a behaviour change
disguised as a unit conversion.

## What this blocks

`RISK` phase evaluation, stop geometry, and point-to-price conversion.
`assert_replay_authorized()` fails closed while this is unresolved.

## Owner answer

`null`
