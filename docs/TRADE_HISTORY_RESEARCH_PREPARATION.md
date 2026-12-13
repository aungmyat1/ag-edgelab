# Trade-history research preparation

Status: PREPARATION ONLY. No new strategy candidate has been evaluated.
Prepared 2026-12-09 for the existing P143 BTCUSD M5 exports.

This workflow implements the preparation boundary of the project README,
architecture and governance contracts. It does not replace the canonical
candidate ledger, OOS access log, funnel runner or production verifier.

## Start with the available evidence

The selected folder contains generated-tick MT5 reports, position summaries,
settings and an existing audit script. Do not execute that external audit script:
it has writes and dependencies on its original directory layout.

Both historically named IS and OOS windows are DEVELOPMENT_ALREADY_INSPECTED.
Neither is fresh validation. Keep their independent deposit resets separate.
Keep OHLC, generated ticks, real ticks and actual account trades in distinct
datasets. BTCUSD at this venue is not interchangeable with Bybit BTCUSDT.

Run the read-only intake from the repository root in PowerShell:

```powershell
$source = 'C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF\MQL5\Files\P143_Attachment_85d4298f_backtest\recommended_generated_ticks'
python scripts/prepare_p143_trade_history_intake.py --source-dir $source --output 'D:\edge lab bybit\trade-history-research\intake_v1.json'
```

Use a new output filename for another intake; overwrite is refused. The tool
hashes seven explicitly selected files, checks each report against its stored
hash, and reconciles existing position counts, exit legs and signed net totals.
It does not independently reconstruct positions from HTML or establish an
economic edge. Its output lists the missing evidence explicitly.

## Data preparation contract

Field specifications: `config/research/trade_history_preparation_v1.json`.
These are preparation specifications, not a new canonical production schema.

1. Preserve raw exports outside git, hash their exact bytes, and record venue,
   account currency, simulator model, settings and strategy source identities.
2. Normalize HTML Orders and Deals into distinct tables. Join order/deal IDs
   within a run; IDs can repeat between runs. Exclude deposits from trade P/L.
3. Prefer native POSITION_ID. If unavailable, independently replay the declared
   single-open-position volume sequence; reject overlap, reversal, unmatched
   exits and unresolved remaining volume. Record reconstructed identity status.
4. Preserve every fill. Sum all signed costs once into one completed-position
   outcome. Reconcile fills -> positions -> report totals to the cent.
5. Obtain the broker server-to-UTC mapping for the historical dates. Do not
   assume the computer's Asia/Rangoon timezone is the broker timezone.
6. Obtain the original stop, original size, symbol contract and currency
   conversion needed for initial monetary risk. Do not infer original R from
   a moved breakeven stop, a fixed $50 amount or final P/L.
7. Keep open positions and data-quality failures visible. Do not fabricate exits.

The current position JSON contains entry deal/order IDs, net P/L and exit-leg
counts only. The HTML supplies timestamps, prices, volumes and order stops,
but an order stop still needs confirmation as the original entry risk contract.

## Entry-time feature plan

| Funnel phase | Initial feature candidates | Evidence required |
|---|---|---|
| CONTEXT | UTC hour, explicit session calendar, completed H1 EMA slope, ATR regime | broker timezone mapping; causal bars and indicator versions |
| LOCATION | signed distance to P/R/S in price and original-risk units | exact pivot formula, anchor timeframe, prior completed anchor OHLC |
| TRIGGER | original setup tag and recorded trigger state | strategy rule contract or decision telemetry; names alone are insufficient |
| RISK | initial stop distance, monetary risk, intended reward/risk | initial stop snapshot, size, symbol contract and currency conversion |
| EXECUTION | spread/stop ratio, request-to-fill deviation | contemporaneous bid/ask and request/fill timestamps; OHLC is insufficient |
| OUTCOME | net R, holding duration, partial/BE exit route, MAE/MFE | fills, initial risk, path precision and explicit measurement policy |

For every feature record decision time and available-at time. Use only completed
bars available at that decision, backward joins and a declared staleness bound.
Full-period session highs, future H1 closes and outcome-derived tags leak data.
Compute rolling percentiles from past observations, not the entire dataset.
Distinguish order submission features from fill-time features for limit orders.

MAE/MFE and realized holding duration are outcome diagnostics, never entry
features. M1/M5 extrema are approximate, particularly on entry/exit bars;
they cannot establish tick sequence or exact stop-before-target outcomes.
For partial positions distinguish price excursion from marked-to-market P/L.
Record bid/ask conventions and whether costs enter each excursion measure.

## Research sequence after intake

1. Resolve normalization, time, identity and accounting gaps first.
2. Define the parent strategy's exact six-phase rules and identity. Confirm
   family reuse restrictions in the authoritative ledgers. Commit the contract
   before any new candidate dataset evaluation.
3. Freeze the feature list, sample floors, temporal splits, search budget and
   acceptance criteria. The JSON experiment template deliberately leaves these
   decisions null; it is not an executable preregistration.
4. Produce position-level baseline diagnostics per run: sample, net expectancy,
   payoff, PF, loss tails, exposure and temporal concentration. Report net R only
   with original risk authority. Separate closed-trade from equity drawdown.
5. Examine a small preregistered set of buckets, initially UTC time, pivot
   distance and spread/stop ratio when their evidence exists. Report missing
   coverage and uncertainty. A PF below 1 is a hypothesis, not a deletion rule.
6. Test one explicit child rule or preregistered bundle through full strategy
   replay. Filtering historical trades alone is only descriptive: a changed
   trade may alter later eligibility, sizing or exposure. Retain every failed
   variant and its dataset/feature/engine identities.
7. Compare economics, costs, time stability and parameter neighborhoods. Use
   chronological development validation; purge overlapping label horizons and
   declare any embargo. Keep related fills in the same position/group.
8. Freeze the first candidate meeting the preregistered promotion policy, then
   use the existing verification process for authorized unseen evidence.

Trade history contains selected entries, not all potential market candidates.
It can suggest refinements to observed setups; it cannot establish the outcome
of rejected/missed opportunities or uniquely recover the original strategy.
Full funnel diagnosis requires decision logs with PASS/FAIL/no-trade reasons.

## First proposed experiments, pending evidence and preregistration

- CONTEXT: investigate whether a declared time bucket remains economically weak
  across multiple development subperiods before proposing an exclusion.
- LOCATION: investigate pivot-distance neighborhoods using the exact original
  pivot engine and completed anchor bars.
- OUTCOME: compare the parent partial-close/BE behavior with one explicit child
  exit rule using full replay, all positions and documented costs.

These are questions, not selected trading rules. Do not fit a tree to 199
positions split into many small leaves and treat the thresholds as discoveries.
Start with transparent diagnostics; any learned rules consume the search budget.

## Completion boundary

Preparation is complete when intake pins and gap report exist, field and feature
contracts are reviewable, and the next implementation steps are explicit.
Research remains blocked until the required data and committed candidate/search
contracts exist. No broker action, terminal restart, new backtest, OOS open or
sealed-holdout access is part of this preparation.
