# Run summary — <unique_run_id>

- Recorded at / run started and ended:
- Event ID / candidate and parent identities:
- Prior locked spec commit and actual authorization:
- Actual source / EX5 / preset / INI hashes; compiler/build target:
- Native run ID (or NOT_EXPOSED), engine identity and data-source hashes:
- Exact window/role, symbol/TF, deposit/leverage/model/delay:
- Clock binding evidence and historical offset limitations:
- Observed versus modeled costs, missing cost authority:

| Metric | Value | Basis / limitation |
| --- | --- | --- |
| Positions / entry and exit deals / winning positions | | |
| Cash net / price PnL / commission / swap | | |
| Total and mean net R | | Ex-ante planned risk denominator |
| Cash PF / normalized-R PF | | Distinguish them |
| Native floating equity DD % | | |
| Closed-position cumulative-R DD | | Not floating equity DD |
| Longest losing streak | | Position basis |
| Canonical and block-bootstrap intervals | | Policy, resamples, seed |
| Incremental cost break-even cash / R | | Fixed fills versus native latency probe |

- History label versus independently checked fallback/gap evidence:
- Candidate closure, rejects, requests, accepted orders, native fill reconciliation:
- Exact skipped sessions/reasons; failed API queries and unavailable fields:
- Evidence directory, hash manifest, verification results:
- Limitations, deviations, related selection history:
- Research decision: KEEP / REJECT / PARK / INCOMPLETE, with objective reason:
- edge_status: UNVERIFIED unless an authorized production artifact establishes otherwise:
- Next action / gating dependency:

Capture immediately after execution. Never overwrite earlier runs. Corrections append a new event referencing the original; missing/provenance-invalid evidence is not a negative economic verdict. Keep full raw evidence outside git behind verified pointers.
