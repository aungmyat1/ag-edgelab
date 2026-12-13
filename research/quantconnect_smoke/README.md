# QuantConnect Bybit engineering smoke

Experiment status: **ON HOLD** after the owner's setup-cleanup request on
2026-12-10. Current files: [spec.yaml](spec.yaml) and [bootstrap.md](bootstrap.md),
moved from the repository root. Cloud upload/compile/runtime remain unverified;
the recorded blocker is the cloud editor's ENOSPC/502 failure. Historical local
connection observations below are not a fresh cloud-session inventory.

`main.py` is a standalone cloud-backtest harness, not the H1OFF port. It refuses
live mode and uses no exchange credentials. Upload only this file into a new
Python QC project. Do not attach it to live trading.

Default declared exposure: [2024-06-03T00:00:00Z, 2024-06-10T00:00:00Z).
It is a mechanical probe, not DEVELOPMENT selection, OOS or evidence of edge.
`smoke-start` can select a different declared start date before a run;
`smoke-resolution` accepts `minute` or `tick`. One run verifies only its chosen
resolution/window, not all history. No H1OFF warm-up is claimed by this stub.

The probe uses one QC lot, a deliberately marketable limit and a protective stop
and target. It updates both protections and checks ticket state on a subsequent
data event. Exit siblings are cancelled on a fill; this is simulated OCO, not an
atomic exchange bracket. A collision or incomplete update fails mechanics. Open
positions/orders at end are disclosed without forced liquidation. Partial entry
fills are not sufficient for a pass. Time-based entry cancellation is an explicit
stub behavior, not a change to H1OFF's GTC/1R-runaway semantics.

The stub retains QC default cost/fill models; it does NOT implement the proposed
fee/slippage assumptions in spec.yaml. No economic interpretation is supported.
No raw candles, quotes, indicator values or prices are written to output.

At end, a bounded JSON status/event payload is base64-encoded into one
`SMOKE_EXPORT_V1` backtest log record and hashed. Download the log through the
backtest results **Logs > Download Logs** route, then validate the embedded
artifact byte count, SHA-256 and event sequence with `verify_export.py`. This
uses only derived event/status fields, not market prices or raw licensed data.
Object Store is not used: QuantConnect documents that Free organizations cannot
write to it and only Institution organizations with the derived-data agreement
can download from it. Record project, compile/backtest IDs, LEAN version and
uploaded source SHA-256. Cloud compilation and platform behavior remain
unverified until actually run.

After downloading `backtest-logs.txt`, run (replace placeholders with the
`SMOKE_EXPORT_V1` values from that file):

```powershell
.venv/Scripts/python.exe research/quantconnect_smoke/verify_export.py backtest-logs.txt --sha256 EXPECTED_HASH --bytes EXPECTED_COUNT
```

The verifier checks byte integrity, event ordering and consistency of the mechanics
claim. It does not authenticate QC, admit data, establish strategy parity or grant
economic authority. Keep downloaded evidence outside git.

Sources consulted 2026-12-10:

- https://www.quantconnect.com/docs/v2/writing-algorithms/datasets/quantconnect/bybit-crypto-future-price-data
- https://www.quantconnect.com/docs/v2/writing-algorithms/trading-and-orders/order-types/limit-orders
- https://www.quantconnect.com/docs/v2/writing-algorithms/object-store

Initial local browser attempts: Opera connector disconnected; in-app browser host
unavailable. Later work in a separate connected agent session created project
40763549 and attempted an upload. See spec.yaml and bootstrap.md for the later
checkpoint; no successful cloud compile or backtest was established.

Coverage caution: QC's dataset page currently gives differing dataset-wide start
dates in its introduction and summary table. Neither establishes exact BTCUSDT
coverage. Record actual requested-window subscription results during the probe.
