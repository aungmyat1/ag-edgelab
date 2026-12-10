# v1.488 first-backtest preparation

Status: **FILES INSTALLED — native load check and backtest NOT RUN**.
No profitability result is available. Edge status UNVERIFIED.

The owner accepted the upgraded Pivot / EMA / RSI baseline and asked to prepare
its first test. The source/preset remain pinned to preparation commit
`74fe55604178f42b785dc09bccddaf42ebf83815`; no trade-management changes were added.

## Installed in the current terminal

- EA: `Experts\Research_Releases\P148_SpecA\v1_488\PivotEmaRsiScalper_v1488_PivotOnlyResearch.ex5`
- Source: same folder/name with `.mq5` extension.
- Preset: `Profiles\Tester\p1488_FIRST_M5_ALL_HOURS.set`
- Configuration: `Profiles\Tester\P1488_PREP_20261210T190401Z\FIRST_M5_ALL_HOURS.ini`

Paths are relative to the current terminal's MQL5 data folder:
`C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF\MQL5`.

The receipt ID contains the actual UTC preparation time, December 10 at 19:04:01
UTC, which is December 11 at 01:34:01 in Asia/Rangoon. It is a preparation ID,
not an MT5 backtest run ID.

## First run settings

| Setting | Value |
| --- | --- |
| Expert | v1.488 PivotOnlyResearch — not an older scalp build |
| Symbol / timeframe | BTCUSD / M5 |
| Dates | Broker dates August 1, 2026 inclusive to October 1, 2026 exclusive |
| Model | Every tick based on real ticks, Model=4 |
| Deposit / leverage | USD 10,000 / 1:500 |
| Risk target | 0.50%; volume can be rounded down for legal equal halves |
| Schedule | All broker-server hours and days; native symbol sessions still apply |
| Entry | Daily pivot + aligned averages + mandatory RSI divergence; pivot limits only |
| Management | 50% at 1R, BE trigger at 1R, ATR14 × 2 runner after half-close/BE |
| Magic | 20261266 |
| Optimization / forward / remote / cloud | OFF |
| Delay | Declared zero-delay assumption |
| Terminal shutdown | Disabled |

The daily -3R loss limit and stalled-trade exit remain separate future
experiments. They are not enabled in this first baseline. No weekday filter,
restricted UTC session, sweep entry route, cash trailing or EXP5 is introduced.

## Start through the existing Strategy Tester

1. Confirm no unrelated tester run/optimization is active; preserve current tester
   settings. Do not restart/close MT5 or open a second terminal as a workaround.
2. Select the installed v1.488 research expert in Strategy Tester. Refresh the
   expert list if needed. Never attach this tester-only EA to a live chart.
3. Load `p1488_FIRST_M5_ALL_HOURS.set`, then verify the settings above in the
   actual tester interface. An INI file existing on disk does not prove it loaded.
4. Confirm the selected symbol/server and its native quoting/trading sessions.
   The supplied screenshot shows 00:00–24:00 seven days but did not show the
   symbol name. Do not assume a one-hour daily break or edit broker sessions.
5. Start one test only. Require `PIVOT_ONLY_SELFTEST PASS cases=5` at init.
   If the expert cannot load or its input identity differs, stop and document it.
   Never replace an older/pinned expert to make this launch succeed.
6. At completion, immediately save the native report and all order/deal tables
   before running another test. Save the original XLSX and conversion, complete
   bounded tester/agent journals, actual inputs, date/model settings and run ID.
7. Audit tick fallback, exact half-close volumes, actual BE/trail behavior, native
   monetary totals and initial risk. Separate closed positions from exit deals.
   Fallback or unsupported costs must be disclosed; Model=4 is not purity proof.

Suggested evidence destination is recorded in the preparation receipt. Use the
existing [full agent run prompt](../p1488_pivot_ema_rsi_only/RUN_AGENT_PROMPT.md)
for the exact execution/evidence requirements. Local tester agents only; no
live trading actions, chart changes, global Algo Trading changes or credentials.

## Verification performed

- All 26 original handoff entries verified against the immutable manifest.
- Compiled dependency hashes and accepted baseline artifact hashes verified.
- Four new files copied and rehashed; repeat read-only check found all identical.
- All 16 protected-file records verified after preparation (13 original protected
  artifacts plus three earlier prepared source snapshots).
- Existing content is never overwritten by this installer. No terminal process
  was launched/restarted and no tester job was started.
- Earlier EA validation: compile 0 errors/0 warnings; 1,974 tests passed, 23 skipped.
  Those historical implementation checks are not a new market backtest.

`prepare_current_terminal.py` defaults to a read-only dry run. It needs `--install`
to create missing files and refuses different existing content. Source strategy
logic was not changed, so preparation used file-identity and idempotency checks
rather than repeating the full strategy test suite.

Run the installer from this repository. Its copy in the Common/Files handoff
is for provenance/review; a terminal-side operator can use the already installed
files directly and does not need to rerun the installer.

The last known desktop-control error was a missing `codex app-server` path
(os error 3); native loadability and runtime behavior remain unverified.
