# Sprint 1 evidence-gap closure — 2026-12-11

Readiness remains **INSUFFICIENT_EVIDENCE**; edge_status **UNVERIFIED**. No broader DEVELOPMENT run or OOS open occurred. No strategy source, binary or preset changed; all three protected artifact pins match.

## Research controls: confirmed for the current session

Using the returned window tied to `C:\Users\aungp\AppData\Local\EdgeLab\MT5Research\terminal64.exe`, inspected Tools > Options > Experts. The initial UI confirmed Allow algorithmic trading enabled, external Python trading not disabled, and DLL imports already disabled. The research workspace had no chart EA attached, so there were no per-chart EA properties to inspect or alter.

Under the owner's instruction to keep the research setup disabled, applied **Allow algorithmic trading OFF** and **Disable algorithmic trading via external Python API ON**, retaining **Allow DLL imports OFF**. The main trading terminal was not targeted or modified. No broker order or account switch was performed.

An independent official-SDK snapshot after applying the dialog confirms:

| Native flag | Observed value |
| --- | --- |
| trade_allowed | false |
| tradeapi_disabled | true |
| dlls_allowed | false |
| connected | true |

Read-only account/symbol access remains functional. The unchanged EA source also requires tester context and rejects optimization/forward context. This closes the **current-session** permission-evidence gap. It does not rewrite previous flag snapshots or prove controls at an earlier time. Historical startup INIs can override settings: verify controls again before any future start/execution rather than reusing their old Enabled=1 assumption.

## Standard STP cost/account evidence: still incomplete

Captured and hashed the official [Standard STP guide](https://www.vtmarkets.com/en-asia/faq/the-ultimate-guide-to-the-vt-markets-standard-stp-account/) and [trading-cost guide](https://www.vtmarkets.com/en-asia/faq/how-to-calculate-trading-costs-on-the-vt-markets-app/). They support the general spread-based pricing model, but regional and instrument applicability must be bound to the intended account. Generic guidance alone is not the exact historical BTCUSD spread, financing and execution authority needed for this campaign.

The observed account remains VTMarkets-Demo. Live entity/server, commission, swap and representative live spread/execution fields remain null in the pending evidence record. No current quote or general zero-commission description was retrofitted over the August–September baseline.

The owner directed inspection of `.env`. No such file was found in the project/trading workspace (including ignored files), or the known MT5 integration and retained EdgeLab runtime trees. The exact path has been requested; no global personal-directory search or credential readout was performed. [read_environment_metadata.py](read_environment_metadata.py) accepts only explicit server/entity/account-tier/currency/symbol keys and rejects substitutions or embedded credentials. It never loads credentials into an API, authenticates, prints login/password/token values or changes `.env`. Configuration metadata itself is not proof of a connected live tier or of fees.

The concrete next input is the `.env` path for non-secret connection metadata, followed by the BTCUSD-specific cost records in [STANDARD_STP_EVIDENCE_CHECKLIST.md](STANDARD_STP_EVIDENCE_CHECKLIST.md). No live terminal was launched to obtain these records because its existing chart-EA state is outside this research task.

## Data facts retained

Previous captured evidence remains unchanged: August 15 opening range has 0/48 M5 bars and a successful empty tick response; August 29 has 12/48 bars and 2,455 ticks in the first hour. Missing bars are not synthesized, no sessions are dropped, and invalid M1 responses remain excluded. Broker/feed cause is not conclusively assigned.

No additional candidate dates were assigned or queried in this step. A full coverage/data-role review still precedes any proposed broader batch; previously observed windows cannot be relabeled fresh OOS.

## Gate outcome

- Current research terminal permissions: CONFIRMED.
- Exact Standard STP live account/cost binding: MISSING.
- Full data authority and valid M1 response: INCOMPLETE.
- Sprint 2/3: HOLD.
- Verification verdict: not issued; readiness assessment only.

Evidence: `Common\Files\EdgeLab_OR4H_GapClosure\R_20261211_GUARDS_COST_V1`; six files independently hash-verified. [Machine-readable progress](gap_closure_status.json). Validation: 58 targeted checks pass, including explicit guard booleans, secret suppression and the existing risk/cash/data checks. A stale or missing guard field never passes by default.
