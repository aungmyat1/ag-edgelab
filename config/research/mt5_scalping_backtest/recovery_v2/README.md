# MT5 preparation repair v2

Owner request: fix the blocked MT5 preparation. Date: 2026-12-10 (Asia/Rangoon).
edge_status=UNVERIFIED; verification_stage=TESTER_REQUIREMENTS_PREPARATION.

## Repairs completed

- Located existing VTMarkets-Demo BTCUSD monthly native tick caches using the
  coding agent's permitted filesystem access. Copied only filename months
  November 2025 through September 2026 into the restricted agent's Common area.
  Eleven files, 422,216,361 bytes; source/copy hashes and source stability checked.
  No credentials, live-account data or history outside those selected months was
  copied. These are candidate raw TKC bytes, not an admitted/custom-symbol dataset.
- Created a fresh portable-terminal directory from 22 previously pinned engine,
  EA, include and preset files. No launch. Prior runtime/probe evidence preserved.
- Archived the other agent's proposal, addendum and current symbol observation
  verbatim in the original repository. They retain their original proposed or
  observational status; committing them does not make their claims authoritative.
- Introduced a phase-separated preparation contract. Trade/fee reconciliation,
  complete branch exercise and reproducibility are post-run acceptance checks,
  not requirements for the first smoke launch. Historical evidence requirements
  still gate real-market evaluation. This repairs sequencing without granting
  missing evidence or execution authority.
- Located the MCP port-collision cause in the old isolated probe's own
  `config/assistant.ini`: MCP.MetaTrader and MCP.MetaEditor were enabled. The
  fresh runtime now has a minimal independent assistant.ini with both Enable=0.
  No endpoints, API keys or live terminal settings were copied or changed. The
  restage manifest records this additional config; no launch success is claimed.

## Corrections to the blocked report

1. A localhost MCP bind collision and an unchanged live PID do not prove complete
   tester/network isolation. The old probe exited without a demonstrated working
   tester agent. Runtime launch eligibility remains unverified.
2. A different rebuilt EX5 hash establishes a different build identity, not proof
   that strategy behavior changed. Conversely clean compilation does not prove
   equivalence. Select/bind the intended binary explicitly and retain build/behavior
   limitations. Never assert byte parity or replace a pinned binary silently.
3. The requirements already distinguish zero-delay engineering assumptions from
   market-realistic execution. Zero delay is not globally forbidden; it may be
   declared for a separately identified synthetic mechanical fixture. It is not
   measured latency, a full DEVELOPMENT cost model, or authority to launch now.
4. Current symbol/swap observations are not dated historical cost authority.
   Raw swap_rollover3day=5 must not be described as Wednesday: the MQL5 enum maps
   5 to Friday. Preserve the raw observation; verify the adapter/property meaning
   before applying a historical swap model. Tick-size/value zero remains unresolved.
5. Standard files installed by first terminal startup are not necessarily a
   strategy contamination. Preserve and inventory generated content. The fresh
   restage provides a baseline; do not repeatedly delete standard content that the
   engine needs or claim the fresh folder alone demonstrates isolation.

## What this does not resolve

- No TKC decoder or custom-symbol importer has been executed. Exact record bounds,
  bid/ask quality, gaps, broker time, import roundtrip and fallback remain untested.
- No broker login/account access, terminal-root permission changes or network
  configuration changes have been made. No compiler or tester was launched here.
- Historical commission, swap, margin/session rules and DST evidence remain missing.
- The contract's status remains NOT_READY. A canonical preparation commit can be
  recorded, but real-data evaluation still requires a completed committed contract.
- No synthetic or broker-history test results are fabricated. No OOS/holdout,
  optimization, promotion or deployment is allowed.

Read `run_contract_v2.json` and the Common-root `FIX_START_HERE.md`. Existing
`.ini.template` placeholders are intentionally unresolved until evidence is bound.
Do not infer tick contents or clock admission from the TKC filenames.

## Reference semantics

- [MT5 execution modes](https://www.metatrader5.com/en/terminal/help/start_advanced/start): ExecutionMode 0 normal, -1 random delay, positive values fixed delay in milliseconds.
- [Tester delay assumptions](https://www.metatrader5.com/en/terminal/help/algotrading/testing): No Delay is an ideal-condition test; placement/modification delay is distinct from pending-order execution.
- [Symbol properties](https://www.mql5.com/en/docs/constants/environment_state/marketinfoconstants): swap rollover property uses ENUM_DAY_OF_WEEK.
- [MT5 MCP configuration](https://www.metatrader5.com/en/terminal/help/mcp_and_ai/configuration): the internal server can be disabled and listeners must have unique addresses. The config section/key names were observed in the prior isolated probe's own generated file.
