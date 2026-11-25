# MT5 Research EAs — quick setup

## Package layout

- `MQL5/Experts/` — three Strategy Tester research EAs.
- `Presets/` — all three `.set` files together for easy selection.
- `MQL5/Scripts/` — `ExportHistory.mq5`, a separate read-only history-export utility (not an EA).

## Install EAs

In MT5, choose **File → Open Data Folder**, then copy this package's `MQL5/Experts/` contents into the terminal's `MQL5/Experts/` folder. Copy `MQL5/Scripts/ExportHistory.mq5` only if you have an explicitly authorized history-export task. Restart MT5 or refresh Navigator, then compile the EA you need in MetaEditor.

## Load a preset

Open **Strategy Tester → Inputs → Load**, then select a preset from this package's `Presets/` folder. Use the matching EA/preset pair:

| Strategy Tester EA | Preset filename |
| --- | --- |
| `Crypto_SweepRetest_Research` | `Crypto_SweepRetest.set` |
| `FX_SweepRetest_Research` | `FX_SweepRetest.set` |
| `LSMC_SignalProxy_Research` | `LSMC_SignalProxy.set` |

Presets are stored separately from `MQL5` because they are loaded manually in Strategy Tester. The `.set` contents are unchanged; only their package location and filenames were simplified.

## Status

These are unverified research prototypes, not canonical strategies or trade-ready systems. They have not been compiled or backtested here. The existing presets default to orders disabled; the EA sources reject non-Strategy-Tester execution and block orders behind unimplemented verification gates. Do not enable orders or run them on a live/demo chart.

Parameter values were not tuned: there is no approved symbol/test period, data/cost configuration, prior-version baseline, or completed backtest to support evidence-based optimization. Any parameter optimization should use a separately approved, reproducible Strategy Tester plan.
