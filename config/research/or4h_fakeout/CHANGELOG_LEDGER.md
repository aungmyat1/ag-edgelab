# OR4H research event ledger

Created 2026-12-11 from existing committed records. Entries below are **retrospective imports**, not newly preregistered experiments. Append corrections with a new event ID and reference the corrected event; do not erase failed attempts or rejected hypotheses.

This is a strategy-local navigation ledger. It does not replace the authoritative [candidate ledger](../../governance/candidate_ledger.json), [OOS access log](../../governance/oos_access_log.json) or exposure registry. Evidence references and commits resolve the original records.

| Event | Date | Version / parent | Change or milestone | Population / role | Net cash / total R | PF / DD | Decision and evidence |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OR4H-001 | 2026-12-11 | R1 / supplier draft (not parity-equivalent) | Repaired research EA and common comparison preset prepared | BTCUSD M5; no performance evaluation | Not run | Not run | Preparation only; commit `7b92bea`; [original contract](run_contract.json) |
| OR4H-002 | 2026-12-11 | R1 unchanged | Connector/startup and Common/Files executable loading failures | No completed native run from these failures | Not available | Not available | Operational failures retained in original receipts; [runtime relocation](isolated_runtime_relocation.json); no provenance inference from binary size |
| OR4H-003 | 2026-12-11 | R1 unchanged | Isolated native control parity and OR4H background baseline completed | BTCUSD M5 [2026.08.01,2026.10.01), DEVELOPMENT | +319.66 USD; R pending at this event | Cash PF 1.11051; equity DD 7.74% | DEV_BASELINE_UNVERIFIED; commit `f33a0ae`; [results](BACKGROUND_RESULTS.md) |
| OR4H-004 | 2026-12-11 | R1 unchanged | Verification plan recorded | No new replay or OOS access | Reused baseline only | Reused baseline only | Plan only; commit `666415a`; [plan](EDGE_VERIFICATION_PLAN.md) |
| OR4H-005 | 2026-12-11 | R1 unchanged | Canonical DEVELOPMENT adapter, uncertainty, cost headroom and skipped-session audit | Same 92 baseline positions; not a second independent sample | +319.66 USD / +6.80510R | Cash PF 1.11051 / R PF 1.11461; equity DD 7.74% / closed-R DD 15.00880R | HOLD/PARK pending Standard STP live cost/data authority; 95% trade CI [-0.21765,+0.36829]R; commit `82fdcd1`; [findings](SPRINT1_FINDINGS.md) |

No Sprint 2/3 execution or v0.2 run exists in this ledger. Proposed work belongs in [IDEAS.md](IDEAS.md), not a completed-run row. Human KEEP/REJECT/PARK decisions never confer EDGE_VERIFIED authority.

## Appended event OR4H-006 — 2026-12-11

R1 unchanged; read-only blocker diagnostics, not another backtest. Bounded tick reads recovered: Aug 15 range empty; Aug 29 range 2,455 ticks in twelve M5 bins. Integer/datetime control arrays match. M1 responses remain out of range. Live Standard STP costs remain unbound because only demo context was observed. Current native flags do not confirm prior disabled-trading claims; this corrects those statements' certainty without altering sealed evidence or asserting their historical state. Full-verification readiness INSUFFICIENT_EVIDENCE, edge_status UNVERIFIED; HOLD Sprint 2/3. [Diagnostic evidence](BLOCKER_DIAGNOSTICS.md).

## Appended event OR4H-007 — 2026-12-11

R1 source/binary/preset unchanged. Owner-authorized research-only Options correction applied and independently verified: trade_allowed=false, tradeapi_disabled=true, dlls_allowed=false. Main trading terminal untouched. Public cost guides captured; exact live cost/account binding remains missing. Owner requested `.env` metadata inspection; file path unresolved after scoped searches, credentials never printed. No new replay, variant, OOS or broker order. HOLD Sprint 2/3; readiness INSUFFICIENT_EVIDENCE, edge_status UNVERIFIED. [Gap-closure progress](GAP_CLOSURE_PROGRESS.md).

## Appended event OR4H-008 — 2026-12-11

Owner supplied intended server as `VT market - Live 5`; likely MT5 label `VTMarkets-Live 5` remains unverified by native connection. [Owner declaration](owner_server_declaration.json) records this separately from the currently observed demo account. Server naming does not establish Standard STP tier, entity or BTCUSD costs. No account switch, credential access, backtest or OOS open. Cost qualification remains incomplete.

## Appended event OR4H-009 — 2026-12-11

Owner supplied specification screenshot. Recorded 1 BTC contract, legal lot bounds, floating spread, current-price percentage swap long -20/short 0, Friday multiplier 3 and scheduled seven-day 24-hour quote/trade sessions. Symbol/server/tier/date are not visible; account association is owner context only. Commission and measured execution/spread costs remain unknown. [Specification review](OWNER_SPECIFICATION_REVIEW.md). No replay or OOS open; UNVERIFIED.

## Appended event OR4H-010 — 2026-12-11

Added [offline cost checker](COST_CHECKER.md), correcting 360-day interest basis, point-to-USD sizing, legitimate zero swap and non-double-counted incremental costs. Explicit example only; no measured live-cost values inferred. EA source/binary/preset unchanged; no new strategy gate, native run or OOS open. Existing hold and UNVERIFIED status retained.

## Appended event OR4H-011 — 2026-12-11

Owner opened Live 5; native read-only capture confirmed real server/account mode and BTCUSD contract. Captured 8,900 quotes in one 30-minute window; median spread 17.03 price units. All 1,546 BTCUSD cost-history deals have zero commission/fee; 773 position volumes close. Swap also zero on those records, with no financing waiver inferred. Cost-only observations, no strategy performance replay. Live chart manager and permissions untouched; no account switch or broker order. [Live findings](LIVE5_COST_FINDINGS.md). HOLD pending broader spread/execution/data qualification; UNVERIFIED.

## Appended event OR4H-012 — 2026-12-11

Integrated hash-verified Live 5 evidence into a partial strategy-local binding and prepared an explicit-input fixed-fill stress adapter. Optional v1.10 quote-sampling indicator compiled 0 errors/0 warnings; not installed, attached or runtime-validated. Corrected previous-session ownership before 07:00, file rotation, value fallbacks and complete-tick claims. No actual full-friction pass inferred from missing embedded spread/slippage. 76 targeted checks pass; all 3 EA artifact pins unchanged. [Telemetry/adapter details](telemetry/README.md). HOLD Sprint 2/3; UNVERIFIED.

## Appended event OR4H-013 — 2026-12-11

Preregistered 92-position archival quote audit and fixed 56-window live spread sample. Recovered conditional entry/exit spreads with original cache hashes unchanged; p95 spread scenario costs only 1.35605 USD extra, leaving +318.30395 USD before additional execution costs. After owner reopened Live 5, captured 601,127 quote updates over December 4–10 samples. Read 1,546 broker order/fill references separately; observed SL adverse differences up to 21.85 price units, not a live client-latency bound. No strategy replay or OOS evaluation; R1 unchanged. [Continuation](SPRINT1_CONTINUATION.md); hold pending execution/historical data qualification.

## Appended event OR4H-014 - 2026-12-11

Formal Sprint 1 closure. [sprint1_closure.py](sprint1_closure.py) re-verified the strategy source, tested binary, canonical-trade list and five sealed manifests before emitting anything, then published [execution_cost_model.json](execution_cost_model.json), [historical_cost_transfer_policy.md](historical_cost_transfer_policy.md), [data_qualification_audit.json](data_qualification_audit.json) and [sprint1_gate_record.json](sprint1_gate_record.json) plus the human-readable [gate record](SPRINT1_GATE_RECORD.md). Five cost tiers: the spread-only cross-check reproduces the committed +318.30395 USD scenario to the cent; the baseline empirical bound is +302.19781 USD; p95 baseline stop dispersion gives +140.46166 USD; the full observed Live 5 tail on stop exits still gives +85.66431 USD; only the absolute upper envelope applying that tail to target exits turns negative. Measured stop dispersion inside the pinned baseline (max 34.55 price units per BTC) is larger than the observed Live 5 reference tail (21.85), so the tail is a stress reference, not a cap. Recorded swap (-42.95) is retained and a one-directional financing gap of 16.06607 USD is carried as extra cost rather than crediting over-charged positions. Verdict INSUFFICIENT_EVIDENCE, not NO_EDGE: the missing execution-cost authority is equally what would be needed to justify rejection. DQ-1/DQ-3/DQ-4/DQ-5 blocked, DQ-2 partial. No new backtest, no OOS open, no strategy change, no broker order; all three EA pins unchanged. 17 lane tests pass.

## Appended correction OR4H-015 — 2026-12-11

Supersedes the quantitative/qualification claims in OR4H-014. Preserved 11 pre-rework files and hashes outside git, then corrected uniform price-to-cash scaling and stop double charge, removed unsupported financing recomputation/surcharge, restored null unknowns, independently pinned seven manifest roots plus preset, and used the post-correction guard record. Month/year crossover and manifest-regeneration attacks now have regression tests. Published 1/1.25/1.5 partial-component sensitivities, explicitly not full friction qualification. Uniform 21.85/BTC reference at 1x is -39.81755 USD without the withdrawn financing proxy; stop-only is +101.77045 at 1x and -33.20881 at 1.25x. DQ-1/3/4 blocked; DQ-2/5 partial with recorded control/log checks passing. Assessment complete, evidence gaps remain open, candidate neither rejected nor promoted. No strategy replay, OOS open, broker order or EA mutation. [Rework record](SPRINT1_CLOSURE_REWORK.md).
