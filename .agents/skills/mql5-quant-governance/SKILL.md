---
name: mql5-quant-governance
description: Apply EdgeLab research governance when creating, reviewing, compiling, or backtesting MQL5 EAs and Strategy Tester artifacts in this repository.
---

# MQL5 quantitative research governance

Apply the owner's supplied governance protocol with the project-specific adaptations below. Scope is this repository; this skill does not authorize orders, launches, OOS access, or promotion.

## Authority and conflicts

Read the root AGENTS.md and its required project documents, then the relevant candidate contract, current governance records, preregistration, and run-consumption records. Use current authoritative dispositions rather than obsolete preparation snapshots. The project remains research-only.

If source, observed binary behavior, strategy documentation, preregistration, or authoritative broker evidence disagree, report the exact conflict and stop dependent compilation, replay, or promotion. Read-only inspection and preservation may continue to document the conflict. Do not silently choose a new strategy meaning. Mark missing historical artifacts `NOT_AVAILABLE`; never reconstruct them as originals or infer historical specifications from current snapshots.

Preserve frozen source, binary, presets, identities, and original evidence. A behavior change creates a new rule/candidate identity and lineage record. Any source, binary, or preset hash change requires a new frozen artifact binding and review before a launch; never silently reuse the old manifest. Editorial edits do not by themselves prove changed strategy behavior.

## Execution boundary

Do not place or modify demo/live broker orders. New research EAs must prevent execution outside Strategy Tester. Where a dry-run facility is appropriate, default it to true, but do not retrofit a new input into an immutable tester-only candidate. Dry-run logs are not simulated positions, fills, or performance evidence.

A tester launch requires explicit owner clearance, completed candidate-specific prelaunch requirements, and an available recorded launch allowance. Record consumption before Start; do not retry when the allowance is exhausted. Installation of this skill and requests for review or repair do not grant launch authority. Do not open OOS or sealed holdouts through a development workflow.

## Source review and implementation

- For closed-bar strategies, evaluate signals from completed bars and indicator shifts >=1 on a new-bar clock. Shift 0 timestamps may detect a new bar; current executable quotes may price an entry. Do not prohibit these legitimate uses or silently change a preregistered strategy to a closed-bar model.
- Preserve the candidate's exact spread-to-stop rule and threshold. Validate positive directional stop distance. Prefer coherent executable bid/ask observations when permitted by the contract; do not replace the frozen quote method with integer SYMBOL_SPREAD rounding. The supplied 12–15% range is a proposal, not authority to alter a gate.
- Use explicit equity risk, broker min/max/step volume rules, directional/tick-grid stop validation, and sufficient-margin checks. Reject below-minimum sizes rather than increasing risk through fallback volume unless an explicit separately versioned rule permits it. Do not treat the supplied 0.125–0.50% risk range as a mandate to retune.
- Distinguish requested/applied account leverage from instrument effective margin. Preserve OrderCalcMargin observations and their measurement scope; headline FX leverage does not prove crypto CFD margin behavior.
- Bind historical session calculations to documented broker-clock evidence. Do not use tester TimeGMT/TimeLocal readings as historical UTC proof. Make DST assumptions explicit and unresolved when unsupported.
- Check actual trade result codes, not only CTrade boolean return values. Retain rejected candidates and terminal reasons as research evidence.

## Preregistration and evidence

Before a permitted launch, freeze source and binary paths/hashes separately, configuration and preset hashes, symbol including suffix, broker/account context, timeframe, modeling mode, deposit/currency, requested leverage, exact half-open window, data identity/role/exposure, end-of-test liquidation treatment, capture precision, acceptance policy, and launch/retry budget.

For a DEVELOPMENT-only baseline, explicitly record OOS as NOT_RUN/NOT_AUTHORIZED. Do not invent an OOS window or access it merely to fill a template. Use candidate-authorized modeling mode and gates; real ticks are required where the candidate protocol requires them.

Preserve and hash native reports (including native XLSX where available), deals, graph exports, tester and agent logs, producer/conversion receipts, and dated account/symbol snapshots. Missing exports stay missing. Separate full dated logs from uniquely bound run slices. Verify manifests, applied settings, cash/trade reconciliation, and report/data provenance before making evidence claims. Preserve native irregular/sampled equity precision; do not relabel samples as per-tick measurements or infer exact margin from deposit-load joins.

## Verification and reporting

Only the production verification policy may issue EDGE_VERIFIED. Use canonical project statuses: edge_status UNVERIFIED where appropriate; verification verdict EDGE_VERIFIED, NO_EDGE, or INSUFFICIENT_EVIDENCE. Keep operational BLOCKED/COMPLETED, environment annotations, and non-promotable dispositions separate from canonical edge status. Do not introduce VERIFIED_RESEARCH_ONLY or treat ENV_UNVERIFIED as a new canonical verdict.

The supplied sample gates (100 IS trades, 40 OOS trades, PF >=1.20, 60% retention) are illustrative proposals only. They must not retroactively reject the 92-trade OR4H baseline or become acceptance policy without candidate-specific preregistration. Missing/insufficient evidence fails closed as INSUFFICIENT_EVIDENCE; NO_EDGE requires coherent negative evidence. DEVELOPMENT performance cannot compensate for missing independent verification, friction, provenance, or per-market gates. Verification never authorizes live/STP promotion.

Conclude substantive audits/builds/tests with source/binary identity (or NOT_AVAILABLE/NOT_BUILT), objective and completion status, evidence limits/open conflicts, and the next concrete gate with its responsible party. For implementation work also include the project's required implementation-guide completion fields. For skill installation or administrative work, report the actual artifact changes and validation rather than inventing candidate hashes.
