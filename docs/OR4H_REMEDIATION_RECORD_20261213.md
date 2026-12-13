# OR4H Sprint 1 authorized remediation record — 2026-12-13

## Owner authority

The owner explicitly approves $0-external-spend local Sprint 1 verification
for VTMarkets-Demo research candidate
c5cf9f5424cb6208816295d7053295162fe3f98c45e28d702590de3e062b7549:
raw MT5 deal reconciliation, explicit end-of-test accounting, read-only
terminal specification capture and quarantine of leverage/STP discrepancies.
The owner requests dated account/symbol/financing specifications,
TimeCurrent()/TimeGMT(), real-tick history logs and dated broker product and
dynamic-leverage records. This supersedes earlier restrictions on those
specific read-only captures; no tester launch is granted.

Unavailable historical adapters/equity series must not be reconstructed.
Optimization and Standard STP live promotion remain excluded. No order,
account switch, candidate modification or new backtest was performed.

## Captures and reconciliation

External bundle:
`C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Remediation_20261213`.
The bundle stores connector responses, transcribed UI observations, existing
agent-log copies, web retrieval receipts and a SHA-256/size manifest. UI
observations are transcriptions, not a saved screenshot or direct MQL export.
All current records are labelled current, not August–September authority.

- Read-only connector account response: login 1144985, VTMarkets-Demo,
  account_mode demo, current account leverage 100 (1:100).
- Connector BTCUSD response: digits 2, point 0.01, contract size 1.0,
  min/max/step volume 0.01/100/0.01, stops/freeze 0.
- MT5 Symbols dialog, BTCUSD, observed in this session: calculation
  **Forex No Leverage**, market execution, Immediate or Cancel filling;
  swap in percentage terms using current price; long -20, short 0;
  daily multipliers Monday–Thursday 1 and Friday 3. Weekend multipliers
  were not inspected and remain unassigned.
- The baseline and reproduction agent logs were copied byte-for-byte;
  these are preserved tester evidence, not newly acquired tick history or
  proof of historical tick completeness. The baseline completion reports
  8,081,506 ticks and 17,225 bars; this does not by itself certify data quality.

Current account leverage 1:100, current symbol calculation mode, baseline
tester leverage 1:500 and later tester leverage 1:1 are distinct observations.
No causal explanation or immateriality is established. Quarantine remains.

## Explicit end-of-test reconciliation treatment

For this authorized reconciliation, retain the final trade and its -$9.66 in
the 92-trade +$319.66 cash total. Label exit deal 185 / entry order 184 as
TESTER_END_OF_TEST_LIQUIDATION, not strategy SL/TP. Raw log evidence confirms
close at 2026.09.30 23:59:55 broker time, price 83680.57, short volume 0.04.
No historical evidence file or result was rewritten. This is current explicit
accounting treatment, not a claim that an original preregistered policy exists.
Do not exclude this trade to improve metrics or invent a later SL/TP outcome.

## Broker records and limits

The [December 11 dynamic-leverage notice](https://www.vtmarkets.com/en-asia/dynamic-leverage-notice/v2026121101/)
lists affected product groups and event/open-close periods. The inspected text
does not establish a BTCUSD-specific leverage rule for demo account 1144985.
Its event table is an image and was not decoded in this capture. December
conditions cannot be extended to August–September without supporting authority.

The [broker's dynamic-leverage explanation](https://get.vtmarkets.help/hc/en-us/articles/64006144275737-How-does-Dynamic-Leverage-affect-trades)
distinguishes temporary effective leverage for new trades from the displayed
account setting. The [margin explanation](https://get.vtmarkets.help/hc/en-us/articles/37317546240281-How-do-I-calculate-the-margin-needed-for-my-trade)
describes symbol-specific requirements. Neither proves the cause of the
tester initialization discrepancy or historical financing terms.

## Uncompleted capture and next task

TimeCurrent()/TimeGMT() are **not captured**: the available read-only connector
does not expose those MQL functions. Market Watch time and local computer UTC
must not be substituted. Python MetaTrader5 is absent from both checked local
interpreters; no package was installed. No MQL diagnostic helper was compiled
or run. A direct MQL clock/specification export is still needed to complete
the owner's requested capture, with exact export source/build and terminal
identity pinned and no trading API or candidate change.

Historical financing, raw-data/clock authority, unavailable producer/equity
provenance and future partition registration remain blocked. Current snapshots
and generic broker records do not waive them. Sprint 1 readiness remains
INSUFFICIENT_EVIDENCE; edge_status=UNVERIFIED;
verification_stage=DEVELOPMENT_BASELINE_AND_SPRINT1_GATE; OOS=NOT_RUN.

**Next task:** implement a separate minimal read-only clock/specification
exporter within the approved snapshot scope, without modifying the candidate,
then bind its output to this bundle. Verify the applicable dated BTCUSD
product/schedule scope before treating broker records as account authority.

## Completed direct MQL capture — supersedes the missing-clock finding

Within the owner's approved read-only snapshot scope, created and ran the
separate one-shot script `EdgeLab_OR4H_ReadOnlySnapshot_20261213.mq5` from
the active terminal's MQL5/Scripts directory. It does not modify the candidate,
request history, send orders or switch accounts. It checks login, demo mode
and server before exporting; writes one unique local CSV and exits.

First compilation using forward-slash paths produced an EX5 write error;
the backslash-path retry compiled with zero errors and zero warnings. This
was a snapshot-helper compilation, not a candidate compile or tester launch.
Both compiler logs are preserved. Source and EX5 copies are in the bundle.

Verified export `clock_spec_1797147917_120331281.csv` records:

| Field | Direct MQL value |
|---|---|
| Account/server/build | 1144985 / VTMarkets-Demo / 6380 |
| Account leverage / margin mode | 100 / 2 |
| TimeCurrent() | 2026.12.13 09:45:17 |
| TimeGMT() | 2026.12.13 07:45:17 |
| Difference | 7200 seconds |
| BTCUSD calculation mode / swap mode | 5 / 5 |
| Swap long / short | -20 / 0 |
| Swap daily multipliers | Sunday 0; Monday–Thursday 1; Friday 3; Saturday 0 |
| Contract size / tick size | 1 / 0.01 |
| Tick value profit / loss | 0.01 / 0.01 |
| Volume min / max / step | 0.01 / 100 / 0.01 |

The earlier API zero tick-value fields are not substituted for this direct
current observation; differences are retained as producer-specific evidence.
TimeCurrent is last known server/quote time and TimeGMT depends on the host
clock. The difference is a current observation, not independent historical
UTC/DST attestation. Symbol calc-mode observations do not prove why the tester
applied 1:1 leverage.

The December 11 broker notice HTML was downloaded successfully. The two
help-centre raw downloads returned HTTP 403; their failures are recorded in
source_receipt.json, and they are not represented as raw captured files.
The dynamic-leverage explanation was readable through web browsing. The
separate margin-page search result was contextual only, not an authenticated
account-specific product schedule. No BTCUSD-specific applicable schedule
has been established by these generic records.

MANIFEST_V2.json binds the original manifest, all captures, compiler logs and
helper source/binary. Every member was independently checked for hash and
size. Direct CSV account identity, clock arithmetic and key specification
fields were checked; helper source was scanned for trading/network/history
request APIs; the approved candidate source hash was rechecked unchanged.

Current snapshot, clocks, financing parameters, preserved real-tick logs and
explicit boundary accounting are complete within this evidence scope.
Historical authority and readiness remain unresolved as described above.
**Next task:** determine whether an applicable dated BTCUSD demo product and
dynamic-leverage schedule can be established from captured/public records,
then issue the final remediation gap disposition without another backtest.

Verified bundle: 11 members; MANIFEST_V2.json SHA-256
`afba734581d237ad30629305ddbbd740f410b0df2377cda4ac8371a139ddf26d`.
Clock/spec CSV SHA-256:
`2931a7cb2a35ebd5267446d65b91f05fbfbd920a3030d6abda523828bc2660df`.
The CSV caveat contains an extra semicolon; parse each field/value line at
its first delimiter. This format limitation is recorded in the manifest.
