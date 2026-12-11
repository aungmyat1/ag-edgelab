# Bybit backtesting setup review

Reviewed 2026-12-10 (Asia/Rangoon). edge_status=UNVERIFIED.
verification_stage=SETUP_REVIEW_NO_STRATEGY_EVALUATION.

## Recommendation

Use **Freqtrade in an isolated research workspace** as the practical candidate
for Bybit BTCUSDT perpetual DEVELOPMENT backtesting. Keep **ag-edgelab** as the
evidence, funnel and verification system. Evaluate supported order/management
semantics against the exact H1OFF source before accepting a port or results.

Freqtrade has documented Bybit isolated-futures support, built-in historical-data
download commands, detailed result export, and finer-timeframe simulation.
It still downloads/caches data locally: it removes manual file handling, not
the need for history. Its default candle simulation assumes no slippage when
the requested price falls inside the candle. One-minute detail is an approximation
for a five-minute strategy, not MT5 tick/quote parity. Historical funding coverage
must be checked for the selected window, not assumed from exchange support.

For Windows, its documentation recommends Docker, with WSL as an alternative.
Do not install its dependencies into EdgeLab's existing virtual environment.
The inventory found no `docker`, `freqtrade` or `lean` executable on PATH; that
is not proof those products are absent elsewhere on the machine.

If **no local market-data downloads** remains a hard requirement, use
**TradingView on a Bybit chart** for initial visual screening after a Pine port.
Bar Magnifier refines fills with lower-interval data; it does not by itself
establish the original EA's quote-driven management semantics or net economics.

This is a system-selection recommendation, not an integration authorization or
an amendment to the Backtesting.py -> vectorbt -> Freqtrade -> LEAN sequence.
Before integrating Freqtrade into EdgeLab, document its capability comparison
and any reviewed change to that sequence. The current first adapter remains
Backtesting.py where the strategy's required semantics fit.

## Options compared

| System | Use for this task | Main limitation |
| --- | --- | --- |
| Freqtrade | Preferred practical Bybit research candidate; managed downloads, crypto-oriented workflow, detailed exports | Python port required; candle fills/management need explicit assumptions and validation |
| Backtesting.py | Small first EdgeLab adapter and deterministic rule fixtures under the existing roadmap | Supplies no hosted Bybit dataset; funding/venue accounting requires an adapter |
| TradingView | Fast visual screening when local downloads are unacceptable | Pine port; historical execution model differs from MT5; plan/history limits apply |
| QuantConnect Cloud | Preserve existing probe; resume only after editor issue and saved revision are resolved | This specific free cloud workspace has not produced a compile or backtest |
| Local LEAN | Later detailed event-driven reproduction if required and supported by data | More setup and local data management; not the shortest current path |
| BacktestLoop | Optional read-only external evidence connection | Current reviewed presets do not establish Bybit perpetual cost/data suitability; no job-run capability admitted |

## Repositories and workspaces checked

| Location | Observation | Recommended role |
| --- | --- | --- |
| `D:/edge lab bybit/ag-edgelab` | Branch feat/bybit-public-data; generic reference replay/funnel/verification; crypto adapter authority remains NONE; H1OFF spec still has unresolved Point/quantity and input-port review | Keep as the research/evidence authority; do not turn it into an execution bot |
| `D:/edge lab bybit/bybit-scalping-lab` | Local folder, not a Git checkout; v143 source and legacy M5 preparation; ledger code, no complete replay runner demonstrated | Preserve legacy reference; do not substitute it for the v148 H1OFF package |
| `D:/Projects/AG-profit-trading-assit` | Clean local main checkout; decision/ticket assistant with public Bybit feed code | Reuse reviewed ideas through adapters if needed; not an off-the-shelf H1OFF backtester |
| [Bybit-Scalping](https://github.com/aungmyat1/Bybit-Scalping/blob/master/README.md) | README describes demo execution plumbing, public/private reads and guarded order workflows; no adopted strategy | Keep separate from research; do not import its credentials or write capabilities |
| [session-smc-trading-bot](https://github.com/aungmyat1/session-smc-trading-bot/blob/main/README.md) | README describes SVOS research/execution/risk governance; no turnkey Bybit H1OFF capability established by this review | Reference only; avoid another platform migration |
| `simple-smc-ag-trading-bot` | Discovered through GitHub repository search; README.md retrieval returned 404 | Not assessed; do not infer readiness from its name or description |

Remote inspection was limited to connected repository discovery and the referenced
READMEs, not a complete source or security audit. Other gold-trading and duplicate-name
repositories were discovered but were not treated as Bybit engine candidates.
No repositories, branches or historical evidence were deleted or merged.

AG Profit's README describes an implemented public Bybit feed, while its AGENTS.md
still describes crypto as proposal/interface-only until real integration. This
readiness wording conflicts; this review does not resolve its authority or import
its behavior. Any reuse must first reconcile that repository's documentation.

## Cleanup performed

1. Backed up all six pre-existing QuantConnect preparation files outside git to
   `C:/Users/aungp/.codex/backups/edgelab-cleanup-20261210T122817Z/`.
   Each copied file was SHA-256 checked; manifest.json records original paths/hashes.
2. Moved root `bybit_h1off_bootstrap.md` to
   `research/quantconnect_smoke/bootstrap.md` and root `spec.yaml` to
   `research/quantconnect_smoke/spec.yaml`. Kept harness and test locations stable.
3. Added an ON_HOLD management marker without changing parent retirement,
   candidate ledgers, OOS records, cloud-failure history or prior test results.
4. Updated navigation and corrected the smoke README's obsolete claim that no
   cloud project had been created. No harness/test implementation changed.
5. Verified the independent unsaved-editor backup remains present with SHA-256
   `608ba3dee0dbb48b44a45bfe410983e04222f9a40d815dd67ec747bdbcc2b32f`.

## Temporary browser/MCP review

The Copilot DevTools server points to `http://127.0.0.1:9222`; its listener was
observed on 127.0.0.1, not all interfaces. It uses the separate
`C:/Users/aungp/.copilot/opera-cdp-profile` profile. The pre-change MCP configuration
backup `mcp-config.json.bak-20261210` is still present.

These are shared host resources potentially used by another agent. Reviewed but
left unchanged: DevTools MCP entry, temporary Opera process/profile and config
backup. To retire them later, close only that profile's browser, back up the current
MCP file and remove only its DevTools entry; do not restore an entire older config
over newer unrelated changes. Preserve the profile until any needed saved state
is exported. Do not touch the active MT5 installation or Bybit demo connector.

The Codex backtestloop connection and Bybit demo connection were inspected by
server names/argument metadata only; credential values were not printed or copied.
Neither connection was modified, and no trading tools were invoked.

## Next runnable slice

1. Decide whether automatic local caching is acceptable. If yes, assess a pinned
   Freqtrade environment separately; if no, prepare the same rule contract for Pine.
2. Port only the exact H1OFF branch. Preserve sweep-first/confluence fallback,
   H1 EMA50 enabled, extra regime gate disabled, no partials, BE/ATR trail enabled,
   GTC and 1R runaway cancellation. Resolve original Point/Digits and quantity rules.
3. Validate fixtures before reading market observations. Declare DEVELOPMENT dates,
   capture raw/derived provenance and specify fees, funding and fill approximations.
4. Produce a small bounded research report with individual events/fills; import into
   EdgeLab only through a reviewed adapter. No edge or MT5 parity claim from a default
   engine run. No live, Demo, OOS or sealed-holdout operation is included here.

No new backtest engine was installed and no backtest or market-data download was
run in this cleanup/recommendation task. The existing missing evidence is not
resolved by changing engines.

Validation: six focused smoke boundary tests passed; git diff --check passed.
No test or simulation implementation changed. The full suite was not rerun for
this documentation/file-organization change; earlier full-suite numbers remain
historical. Cleanup does not constitute a completed engine integration.

## Current external references

- [Freqtrade exchange notes](https://www.freqtrade.io/en/stable/exchanges/#bybit)
- [Freqtrade historical-data downloads](https://www.freqtrade.io/en/stable/data-download/)
- [Freqtrade backtest assumptions and detail timeframe](https://www.freqtrade.io/en/stable/backtesting/)
- [Freqtrade installation on Windows](https://www.freqtrade.io/en/stable/installation/)
- [TradingView Bar Magnifier](https://www.tradingview.com/support/solutions/43000669285-what-is-bar-magnifier-backtesting-mode/)
- [Backtesting.py API](https://kernc.github.io/backtesting.py/doc/backtesting/backtesting.html)
