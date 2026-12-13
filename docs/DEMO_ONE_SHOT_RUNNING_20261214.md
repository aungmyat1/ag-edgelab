# Account-bound demo one-shot — 2026-12-14

Setup COMPLETE: the separately versioned Pivot Policy A demo child is attached and running on BTCUSD M5 in the dedicated MT5 research installation, connected to the owner's existing VTMarkets-Demo account 1144985 (hedging, USD10,000 at activation). Native heartbeat, startup log, chart and EA properties were inspected. At the latest recorded activation snapshot, no entry had occurred and the one-request permit was unused. The heartbeat subsequently showed a new M5 bar processed.

The owner explicitly requested chart attachment/run after the diagnostic work and retained the earlier limit of one strategy trade around USD10 required margin and USD10 stop-loss cash risk. This is a distinct, owner-authorized demo-forward pilot, not a tester retry or promotion of the three reviewed tester binaries. Its fixed cash/margin sizing replaces the parent's percentage sizing only for this pilot. NY4H and SD8EMA were not attached; the original Pivot tester child was not altered or enabled outside its tester scope.

## Active setup

- EA: `Pivot_A_Demo_OneShot_v100`, magic **1144994**.
- Account/server: **1144985 / VTMarkets-Demo**, DEMO hedging only. Real accounts, another login/server, another symbol/timeframe and Strategy Tester execution are rejected.
- Chart: **BTCUSD M5**, native profile `EDGE_DEMO_ONESHOT_20261214`.
- Signal: closed-bar Policy A (P-side, EMA8/21, RSI14 cross through 50 or 35/65); no arbitrary market entry was forced.
- Stop/target: original 12-bar structure stop plus buffer; default fixed 2R target, tick-grid normalized. No partial close/breakeven/trailing manager.
- Sizing: maximum estimated stop cash loss **USD10**, maximum estimated entry margin **USD10**; broker-step flooring can produce lower amounts. Invalid/below-minimum sizes reject. Fees, gaps and stop slippage can change realized loss.
- Exact attached inputs observed: `InpDryRun=false`, `InpDemoAuthorized=true`, `InpCashRiskCap=10`, `InpMarginCap=10`, `InpTimeframe=M5`. Native Common tab's **Allow Algo Trading** checkbox was checked; global trading was enabled via the dedicated session's startup settings.
- Budget: **one entry request maximum**, not one entry per day. The exclusive common-file permit is flushed as spent before an order request and is never automatically reset, even after a failed request or restart. Any existing position/order on the account blocks a new request by this EA. It does not control unrelated manual trades or other software.
- No new entry at/after server 2027.01.01. Fixed broker-side SL/TP remain responsible for an already-open position; no forced-close rule was added.

The ordinary terminal was left unchanged. The dedicated research terminal became unresponsive during chart-menu navigation; only that verified process was restarted into a clean profile with a native `[StartUp]` configuration. The startup file contains no `[Tester]` section, so this activation consumed no tester allowance. Native log confirms the exact preset was read and the EA loaded successfully. The chart initialization and fresh heartbeat confirmed it actually ran, rather than merely being copied into an Experts folder.

MT5's native startup mechanism supports loading an EA and preset on a specified symbol/timeframe; see [platform startup documentation](https://www.metatrader5.com/en/terminal/help/start_advanced/start). The prepared file is `config/research/demo_one_shot_20261214/demo_chart_startup.ini`. Keep the dedicated terminal open to keep signal evaluation running. A manual restart should use that same account-bound startup file; it must never reset the permit or create another request ID without owner approval.

## Identity, observation and database

Source SHA-256: `68907e1ff00f5c200d37ba4d43d36ba920e082ffc9ba30c57eb261f2ee3cf30f`.
Binary SHA-256: `c400118e357445a146e35a06fd116dcaf7f1ab369ffed3808eb044ace961761a`.
Existing compile receipt: 0 errors, 0 warnings, 3059 ms, X64 Regular. Neither was changed or recompiled during this activation.

Authoritative new owner scope: `config/governance/demo_one_shot_chart_owner_authorization_20261214.json`. This supersedes the historical held/unactivated status for this separate child only; it does not issue independent audit clearance or EDGE_VERIFIED.

Native heartbeat (updated every five seconds):
`C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_DemoOneShot/PIVOTA_1144985_20261214_01_status.csv`.

Capture and native UI evidence:
`C:/Users/aungp/AppData/Local/EdgeLab/Backtests/Demo_OneShot_Forward_20261214/`.
Activation manifest SHA-256: `0ed05969efbc2407aba6ae60e6faa5f50c936ba660ae7eaefe71b2b01d9ae99c`.
Repository receipts: `config/research/demo_one_shot_20261214/activation_receipt.json` and `catalog_activation_receipt.json`.

The database now contains this distinct demo prototype and an explicitly labelled demo-forward journal session, separate from historical backtest runs. It has 14 strategy versions and still 3 backtest records. No backtest or completed-trade performance record was invented. Integrity/FK checks passed and a backup was retained. Heartbeat cash/net observations are broker history sums for magic 1144994; a zero value with zero entry/exit deals is not a profitability result.

Read-only status command:

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/demo_one_shot_status.py
```

The reader checks account/symbol binding and heartbeat age, rather than reporting stale output as running. It never reads, deletes or resets the exclusive permit, and never sends orders.

## Validation and next action

Three targeted pytest checks passed, including 11 translated-source synthetic cases for demo/real-account exclusion, wrong account/server/tester/expiry rejection, risk-plus-margin sizing, below-minimum rejection, actual-margin cap, exclusive permit/restart persistence and disabled/unauthorized/existing-position guards. Mock APIs do not establish native broker parity. Actual startup, attached input values, permission checkbox, live heartbeat and first-bar processing were independently observed. The full suite was not repeated for this isolated activation/monitor work; the preceding checkpoint's broader validation is historical.

Operational status: **RUNNING / WAITING FOR VALID SIGNAL**. Strategy edge: **UNVERIFIED / NON_PROMOTABLE**. No completed-trade performance claim. The remaining task is to leave the terminal running and inspect the one permitted entry/exit and native cash/margin/cost records once a valid setup occurs; do not force an entry or reset the permit to obtain a result faster.

Implementation receipt: STATUS=PASS (demo setup/attachment/liveness); BASE/PARENT_SHA=5fabfe6c6b6b2a4eb70ec050fac9a5b39c052418; FINAL_SHA=from activation checkpoint; TREE_SHA=from Git; TEST_COUNT=3 focused / 11 internal source cases; TESTS=PASS (targeted); CHANGED_FILES=demo owner scope, startup/preset/activation/catalog receipts, source-derived tests, read-only status tool and this report; SEALED_HOLDOUT_ACCESSED=NO; TESTER_LAUNCHES=0; EXECUTION_CAPABILITY_ADDED=OWNER_BOUND_DEMO_ONE_REQUEST_ONLY; REAL_ACCOUNT_EXECUTION=FORBIDDEN.
