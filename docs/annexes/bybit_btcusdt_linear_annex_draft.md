# BYBIT-BTCUSDT-ANNEX-01 — Draft v1.0

**Status:** `UNVERIFIED_DRAFT` — not adopted  
**Independent verifier:** `PENDING`  
**Instrument:** Bybit `BTCUSDT` linear perpetual (`category=linear`, `symbol=BTCUSDT`)  
**SHA-256-LF:** `<TO_BE_HASH_PINNED_AFTER_OWNER_APPROVAL_AND_FINALIZATION>`  
**Mode:** Read-only research specification; no order methods or execution authority

## 1. Authority and terminal states

This annex is standalone and has no authority over Project 1144985 Objective B, MT5, or ChatExec. `ag-edgelab` remains a research/data-authority environment; broker orders are prohibited in Funnel Lab and no broker/live execution is permitted by this annex. Conflicts with applicable `AGENTS.md` or governance rules are `BLOCKED`.

These states are independent; none implies another:

- `SPECIFICATION_ACCEPTED`: owner adopts the exact hash-pinned annex and an independent verifier accepts that exact text.
- `D0_ADMITTED`: a separately authorized real-data bundle passes all D0 gates.
- `EXECUTION_AUTHORIZED`: a separate exact-scope authorization permits a specific execution activity.

This draft grants none. `CRYPTO_DATA_ADAPTER_READY=YES`, if ever established, certifies adapter checks only and does not imply D0 admission.

Terminal research statuses: `INSUFFICIENT_EVIDENCE`, `DEV_REJECTED_NO_SIGNAL`, `BUDGET_EXHAUSTED`, `FROZEN_AWAITING_FRICTION`, `NO_EDGE`, `EDGE_VERIFIED`. `EDGE_VERIFIED` is a research result, never trading authority.

## 2. Immutable research contract

Before any candidate outcome is inspected, freeze and hash a machine-readable contract containing: strategy ID/version; canonical rules hash; parent and mutation lineage; author and freeze timestamp; instrument/category; interval(s); UTC bar-open timestamp convention; features and lookbacks; trigger, confirmation, entry convention, expiry, tie-break and rejection rules; stop/invalidation; sizing and maximum exposure; six TP policy IDs; cost/fill assumptions; data dependencies; and reset/terminal rules. Behavior changes require a new immutable strategy version. Missing or ambiguous rules are `BLOCKED`; do not infer semantics from strategy names.

## 3. Strategy slots (hypotheses only)

All thresholds, timeframes, data sources, validity windows, and reset parameters below are `[OWNER_DECISION_REQUIRED]`. These slots are not executable contracts until fully specified, frozen, and independently verified.

- **S1 — Liquidity Sweep + Retest:** regime/directional filter `[OWNER_DECISION_REQUIRED]`; reference level source and identifier `[OWNER_DECISION_REQUIRED]`; sweep, reclaim, retest, confirmation, expiry, tie-break, and reset/invalidation `[OWNER_DECISION_REQUIRED]`.
- **S2 — EMA Trend Pullback:** EMA periods, price source, timeframe, trend alignment/slope and allowed states `[OWNER_DECISION_REQUIRED]`; pullback zone, confirmation, entry convention, expiry, reset/invalidation `[OWNER_DECISION_REQUIRED]`.
- **S3 — Range Breakout + Retest:** range construction/lookback/width, breakout threshold, direction, retest confirmation, expiry, failed-break handling, and reset `[OWNER_DECISION_REQUIRED]`.
- **S4 — VWAP Mean Reversion:** VWAP anchor/source/volume, deviation calculation/threshold, re-cross confirmation, entry, expiry, invalidation, and reset `[OWNER_DECISION_REQUIRED]`.

Every contract must define deterministic event IDs and rejection reasons. Missing inputs fail closed.

## 4. Stops, sizing, risk and six TP variants

Initial SL is independently defined by each frozen strategy’s invalidation rule; it must not be derived from TP. Sizing uses admitted instrument metadata, rounds down to verified quantity step, respects minimum/maximum quantity, notional and owner-ratified position/exposure caps, and accounts for existing plus pending exposure. Exact numerical risk limits, leverage/notional ceilings, loss limits, spread gates and stress limits are `[OWNER_DECISION_REQUIRED]`. No generic or industry-default value may be substituted.

Register exactly six TP comparison policies, each with frozen event/parent identity and deterministic tie handling:

1. `1R` — target at one initial risk unit from entry.
2. `1.5R` — target at 1.5 initial risk units.
3. `2R` — target at two initial risk units.
4. `STRUCTURE` — nearest eligible pre-entry structural target under frozen swing/level rules.
5. `ATR_TRAILING` — frozen ATR period, multiplier, update timing, and stop-tightening rule.
6. `PARTIAL_PROFIT` — frozen fractions, trigger levels, remainder exit, and exchange-step/minimum feasibility.

Exact values/semantics are `[OWNER_DECISION_REQUIRED]`. Variants share their parent event/cluster IDs and never inflate sample counts.

## 5. Event clustering and exposure accounting

Freeze clustering code/version, canonical key, episode start, expiry, cooldown, invalidation/reset, and overlap handling before outcomes are accessible. Group overlapping signals arising from the same sweep/level, trend leg/pullback, range boundary, or VWAP excursion into one underlying episode. Exact boundaries and time horizons are `[OWNER_DECISION_REQUIRED]`; until frozen, cluster counts and independent-sample claims are `BLOCKED`.

The append-only event ledger records each candidate and rejection with strategy/rule hash, dataset/partition IDs, UTC event times, feature/input IDs, trigger/confirmation/entry decisions, SL/TP plans, event ID, cluster ID, overlaps, exposure interval, trial ID, and subsequent execution/cost/outcome references. The append-only trial ledger counts every candidate, child, parameter/TP variant, failed run and exclusion; no trial budget resets by renaming/re-binning. Track cross-strategy overlaps and concurrent hypothetical exposure separately. Shared episodes are not independent observations.

## 6. D0 sources, ingestion, and admission gates

Endpoint mappings below are proposed, not evidence of acquisition. Supported market calls require `category=linear`, `symbol=BTCUSDT`.

| Source | Permitted data | Limit |
|---|---|---|
| `/v5/market/instruments-info` | Contract identity/status, settlement/quote coin, tick/lot limits | Does not prove historical liquidity or fees |
| `/v5/market/kline` | OHLCV candles and UTC bar-open timestamps | Does not establish executable bid/ask |
| `/v5/market/recent-trade` | Recent trade prints | Not a complete historical tick/depth source |
| `/v5/market/orderbook` | Timestamped displayed depth snapshots | Snapshot is not historical queue/fill evidence |
| `/v5/market/funding/history` | Funding rates/timestamps | Actual funding also requires position direction, size, and holding interval |
| `/v5/account/fee-rate` or verified statement | Account-tier fee schedule, effective dates, currency, instrument | Account access requires separate authorization |
| Immutable event/position/closed-P&L ledger | Fills, holdings and cashflows with lineage | Ledger without source provenance/reconciliation is not authority |

D0 requires all gates:

1. Exact `BTCUSDT` linear identity; no spot, inverse, or alias substitution.
2. Provider/endpoint, request bounds, retrieval times, UTC semantics and license/retention provenance.
3. Raw exact bytes hashed before parsing; separately hashed derived artifacts, parser version, parent hashes and immutable manifest.
4. Deterministic bounded pagination with monotonic cursor/time, deterministic termination/order, and repeated-page detection.
5. UTC closed-bar eligibility and expected 24/7 grid inventory; classify each gap as `DOCUMENTED_MAINTENANCE`, `PROVIDER_OMISSION`, `GENUINELY_EMPTY_WINDOW` (sparse streams only), or `UNEXPLAINED_GAP`.
6. Every duplicate counted/logged with identity and source lineage; reject/quarantine affected interval—never silently deduplicate. Conflicts require an incident record.
7. Real funding evidence for funding claims; authorized account-tier fee evidence for account-cost claims.
8. Historical quote/fill adequacy disclosed; unsupported queue/fill metrics stay `NOT_ESTIMABLE`.
9. Partition and contamination controls frozen before outcome inspection.
10. Machine rejection of synthetic/non-authoritative inputs.

Minimum manifest: dataset/source IDs, venue/contract/category/symbol, endpoint/parameters, retrieval and event-time bounds, timestamp semantics, per-page `page_raw_sha256`, ordered page-manifest/raw SHA-256, derived SHA-256, parent hashes, parser version, row/duplicate/gap counts, gap inventory, partition, and admission status. Any missing, inconsistent, or incomplete required evidence yields `BLOCKED`/`NOT_ESTIMABLE`; no zero-fill or guessed repair.

`BTCUSDT_M5_SYNTHETIC` and `BTCUSDT_FUNDING_SYNTHETIC` are engineering fixtures only. Require explicit `source_type`; reject `SYNTHETIC_FIXTURE`, missing source type, provenance mismatch, or any synthetic tag from D0 and economic/execution outputs. Local readiness currently reports `CRYPTO_DATA_ADAPTER_READY=NO`; this draft does not change it.

## 7. Partitions, embargo, and protected evidence

Use chronological `DEV_SEARCH`, `DEV_VALIDATION`, fresh `OOS`, and sealed `HOLDOUT`. All exact dataset bounds/cuts, embargoes, purge windows, warm-up exclusions and prior-exposure checks are `[OWNER_DECISION_REQUIRED]` and must be committed before outcomes are inspected. `DEV_VALIDATION` is locked before promotion; `OOS` and `HOLDOUT` are inaccessible to optimization.

Purge any event whose feature lookback or outcome interval crosses a partition boundary. Embargo length must be at least the maximum frozen feature lookback and outcome/holding horizon; exact values are `[OWNER_DECISION_REQUIRED]`. Any prior outcome exposure must be recorded in contamination lineage. Unexplained contamination blocks use of the affected partition.

`HOLDOUT` opening requires separate explicit governance authorization, frozen preregistration, and access-log entry. Premature/unlogged access invalidates confirmatory use; no relabeling, reopening, or tuning.

## 8. Statistical gates and trial accounting

Before evaluation, preregister primary metric, null, uncertainty method, confidence level, multiplicity family/correction, minimum sample floors, drawdown/tail limits, neighborhood stability test, seeded random baseline, and cumulative trial budget. Proposed `N` floors remain `[OWNER_DECISION_REQUIRED]`; below any required floor yields `INSUFFICIENT_EVIDENCE`.

Compare net-of-cost expectancy to a preregistered seeded random-entry baseline at the same parent eligibility and execution assumptions. Use cluster-aware uncertainty; resample independent clusters, not repeated fills or TP variants. Promotion thresholds must account for all prior trials and child variants. Require a confidence-interval lower bound above zero, risk limits and neighborhood stability as ratified; an isolated parameter spike is not accepted. Exact statistical procedure and thresholds are `[OWNER_DECISION_REQUIRED]`.

Terminal vocabulary:

- `INSUFFICIENT_EVIDENCE` — missing/invalid authority, costs, sample or inference.
- `DEV_REJECTED_NO_SIGNAL` — valid authorized DEV search yields no eligible signal under frozen rules.
- `BUDGET_EXHAUSTED` — preregistered trial budget is consumed.
- `FROZEN_AWAITING_FRICTION` — candidate frozen but admissible friction evidence is missing; no profitability claim.
- `NO_EDGE` — valid, sufficiently powered, cost-complete evidence fails preregistered edge criteria.
- `EDGE_VERIFIED` — only after all authorized data, statistical, cost, risk, stability and independent verification gates pass. Not execution authority.

## 9. Costs and NOT_ESTIMABLE boundaries

For Path A, only when gross reference-price P&L excludes execution costs:

`Net_A = GrossPricePnL − Fees − SlippageCosts + Funding_signed`

Funding is positive when received and negative when paid; subtract spread separately only if it is not embedded in fill/reference slippage.

For Path B, when exchange closed P&L already embeds some costs:

`Net_B = ReportedClosedPnL + UnembeddedAdjustments`

Document source, currency, sign and embedded fee/spread/slippage/funding semantics for every field. Adjust only evidenced components absent from the reported field. Never double-count. Unclear semantics or unexplained reconciliation differences are `NOT_ESTIMABLE`.

Account-tier maker/taker fee evidence must be effective-date-specific and authorized. Example rates are reference scenarios only, never account truth. Historical queue priority, partial-fill probability and missed PostOnly fill rates are `NOT_ESTIMABLE` absent genuine historical timestamped depth/queue/execution evidence. Demo simulation, candles, recent prints, and current order-book snapshots do not replace this evidence.

## 10. Authority and owner decisions

This annex is non-executable. `SPECIFICATION_ACCEPTED`, `D0_ADMITTED`, and `EXECUTION_AUTHORIZED` are separate. A research verdict never grants permission to trade. Future Demo testing and future Live trading each require distinct, exact-scope approvals; Demo does not imply Live. No account access, D0 capture, or execution is authorized here.

Owner decisions required before freezing: Option A/B/C authority boundary; complete numeric S1–S4 rules; D0 source/date bounds; fee/funding and quote evidence; partitions and embargoes; trial budget/sample floors/statistical method; risk/stress limits; and any separate data/account authorization.
