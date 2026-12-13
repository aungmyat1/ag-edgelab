# Owner-approved execution: operational clarifications

Owner approved the bounded fourth arm on 2026-12-11. The original source, binary, inputs, contract, sealed handoff and prior comparison packages remain unchanged. See execution_preflight_receipt.json for the latest control availability and hash checks. Approval does not imply the native fixtures or backtest have executed.

The current session exposes no native MT5 tester connector. Desktop inventory also failed with `failed to launch codex app-server: The system cannot find the path specified. (os error 3)`. No test was launched, no terminal restarted, no alternate terminal opened, and no chart/account setting changed. All47 sealed handoff files and4 installed files match. No OR4H_INIT or OR4H_SUMMARY marker was found in the two latest local tester-agent logs checked; this is a bounded observation, not a claim about every possible history/export location.

Use RUN_AGENT_PROMPT.md with a working MT5 Assistant session; existing authorization persists and need not be requested again for the same bounded task. Apply these corrections to the supplied execution checklist:

1. `audit_log.py` validates recorded candidate/terminal/plan/request closure, printed risk/geometry and summary consistency. It does **not** reconcile actual native fills, cash/volume, or realized R. Those require the separately captured native orders/deals/reports and initial-risk plans.
2. Candidate first-failure counts are **not** counts of sessions rejected for missing range bars. Range rejection messages can repeat on successive bars; group by model-time/session and review native timestamps/coverage separately. Do not invent a weekend maintenance interval or call an uncountable item zero. `GAP_OR_INVALID_BAR` messages do not themselves include a session field; retain native log timestamps for attribution.
3. Model4 selects the requested tester model, not a guarantee that all requested ticks already exist or that the resulting simulation has no fallback. Check exact native report labels, synchronization records and fallback/discard disclosures after execution. Incomplete evidence must remain disclosed; do not claim advance certification from the preflight selector.
4. Write completed metrics and reconciliation into a new immutable evidence bundle. Do not insert results into or overwrite the preregistered run_contract.json.
5. Earliest breakout candle is11:00–11:05; a later re-entry candle is required. Thus the earliest ordinary complete breakout/re-entry trade is11:10, not11:05. A wick-only breakout never arms.
6. Shared risk percentage and spread threshold do not isolate a causal filter effect: entry, time eligibility, stop, exit model and deviation tolerance differ. Report this as a cross-family baseline comparison, not guaranteed apples-to-apples execution or an edge finding.

Keep edge_status=UNVERIFIED. No source revision, tuning, longer window or live deployment is authorized by this clarification.
