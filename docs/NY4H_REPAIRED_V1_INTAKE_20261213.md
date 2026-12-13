# NY4H repaired submission and backtest catalog

Status: submission/catalog recorded; EA application to terminal, compilation and performance testing BLOCKED. This document does not override the prior repair contract or grant launch authority.

The owner-supplied source and settings are preserved under `config/research/ny4h_reentry/submissions/20261213_repaired_v1/`. Source is retained as `.mq5.txt` and configuration/preset as `.draft`, without terminal installation. Manifest hashes distinguish this supplied version from the earlier submission. Source SHA-256: `9f837a73c90d1290905b39723ea1edbc6bfb108ecab53686b0d21866ea952efe`; binary NOT_BUILT.

## Conflicts requiring disposition

- The summary claims immediate 04:00 range locking, but BuildAndLockOpeningRange requires a closed bar whose opening hour is >=4, delaying normal locking until 04:05.
- The summary claims cutoff at entry time; OnClosedM5Bar checks the signal bar opening time and ProcessReentrySignal has no current-entry-time check. A 21:55 signal can enter at 22:00.
- Prior repair specification uses lowest eligible low/highest eligible high with a 10-point buffer and 2.5 ATR threshold. This submission instead uses highest eligible low/lowest eligible high, no buffer input, and 2.0 ATR. These are distinct rules, not mechanical repairs.
- Stop tightening uses signal close rather than the executable quote. ProcessReentrySignal uses absolute distance without repeating directional validation against that quote; broker stop distances are checked from entry rather than the opposite quote.
- The 20-point minimum range from the prior specification is absent. Boundary-touch bars retain state but do not update the tracked extreme.
- Input/numeric validation and explicit post-normalization risk-cap validation remain incomplete. Partial-fill retcode is not counted as accepted; the label liveOrders actually refers to tester requests here.
- A single offset 7 is supplied for January through November without historical clock authority. Declaring an offset is not evidence that it is correct throughout the window. Data role/exposure for that proposed window is unassigned, not authorized OOS or DEVELOPMENT.
- Dry-run true produces signal logs, not simulated occupancy, fills, equity or strategy P/L. No performance values may be inferred from it.

Recommendation: preserve the supplied version; resolve these differences explicitly before a separately identified patch, compile, or launch. No data window was opened.

## Database

`scripts/build_backtest_catalog.py --database <absolute-path>` creates an informational SQLite catalog with candidates, artifacts, runs, performance, and a joined candidate_performance view. It verifies submission hashes, retains exact decimal strings, permits identical reimports, rejects conflicting identities, and checks SQLite integrity. It does not invoke MT5, access market data, place orders, or issue verification verdicts.

The local instance is `C:/Users/aungp/AppData/Local/EdgeLab/Backtests/backtest_catalog.sqlite3`. Rebuild/reimport from repository records with:

```powershell
python scripts/build_backtest_catalog.py --database "$env:LOCALAPPDATA/EdgeLab/Backtests/backtest_catalog.sqlite3"
```

NY4H versions and Pivot v1.490/v1.491 inventory entries have no performance rows: the view reports NOT_MEASURED with NULL metrics, not zero returns. The existing OR4H run is imported from its governance result as REPORTED_GOVERNANCE_RECORD with provenance and limitations, not independent recomputation or verified edge. v1.489 and older variants await source/preset reconciliation and are not silently registered as complete candidates. This local catalog is not the authoritative candidate ledger or OOS log. Future native trades/equity imports require a versioned producer and run binding; this initial catalog does not claim to implement them.

Next gate: owner resolves the listed source/specification conflicts; then implement the agreed candidate, validate and compile, and prepare a frozen DEVELOPMENT launch protocol. Application/performance objective remains incomplete until those gates and a valid run are completed.
