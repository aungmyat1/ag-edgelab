# PROPOSED_C7_DAILY_PIVOT_BOUNDARY

Status: **PROPOSED — awaiting owner ruling.** Written under RULING_R3_03
(blocked-step protocol). No authority is claimed by this document.

## Conflict

The reference source computes daily pivots from the **broker's D1 bar**:

```mql5
if(CopyRates(_Symbol, PERIOD_D1, 1, 1, d1) < 1) return p;
double h = d1[0].high; double l = d1[0].low; double c = d1[0].close;
p.pp = (h + l + c) / 3.0; ...
```

The captured tester configuration records `Symbol=BTCUSD` but **no broker
server name and no D1 session boundary**. The broker's D1 bar is therefore not
reproducible from the captured evidence.

Bybit BTCUSDT is a 24/7 instrument whose natural D1 boundary is **00:00 UTC**.
That is a *different* bar from any broker's D1 bar, so the pivot levels — and
therefore every LOCATION decision — differ on identical price data.

This is not a cosmetic difference. `PassesPivotGate` and
`GetInteractedPivot` consume these levels directly, and `ComputeTakeProfit`
selects targets from the same five levels.

## Options

**Option A — UTC-day pivots, declared as a Bybit adaptation (recommended).**
Derive D1 bars by UTC floor from the Bybit M5 series. Record the strategy as a
**new versioned identity** (`..._LEGACY_M5_UTC_PIVOT_V1`) whose contract states
explicitly: *this is a declared venue adaptation, not MT5 parity.* MT5 parity
remains an open, separately-scoped question.

- Consequence: the strategy is honestly labelled; no false parity claim.
- Consequence: results are not comparable to the MT5 tester report, and must
  never be presented as a reproduction of it.

**Option B — reproduce the broker D1 bar.**
Requires the original broker server name, its D1 session boundary, and its DST
policy. None is present in the captured evidence. This option is **not
actionable** until that evidence is supplied.

**Option C — keep the boundary unresolved and block LOCATION.**
No pivot-dependent evaluation is authorized. The funnel can be built and
tested on synthetic fixtures, but no real-data LOCATION number may be produced.

## Recommendation

**Option A**, with the identity renamed to make the adaptation explicit, and
with MT5 parity recorded as an unresolved, separately-scoped objective.

Rationale: it is the only option that is both actionable today and honest. It
does not weaken any gate — it *adds* a declared limitation. Option B is
preferable on fidelity grounds but is blocked on missing evidence. Option C is
the correct fallback if the owner prefers to wait for the broker specification.

## What this blocks

`LOCATION` phase evaluation, strategy-identity finalization, and any replay.
`assert_replay_authorized()` in
`src/ag_edgelab/strategies/btcusdt_legacy_m5_binding.py` fails closed while this
is unresolved.

## Owner answer

`null`
