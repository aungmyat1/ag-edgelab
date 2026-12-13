# Bounded MT5 history export

This is a separate engineering script, not a strategy revision. It has no order,
symbol-edit, chart-edit or account-configuration operations. Compilation does
not prove runtime behavior. No terminal or export has been launched.

Owner authorization recorded on 2026-12-10 permits these warm-up windows solely
for indicator initialization, with no trades or economic evaluation:

| Window | Warm-up, broker timestamps | Inspected evaluation, end exclusive |
| --- | --- | --- |
| 2025 | 2024-11-01 to 2025-01-01 | 2025-01-01 to 2025-08-13 |
| 2026 | 2025-11-01 to 2026-01-01 | 2026-01-01 to 2026-12-03 |

Authorization of these dates does not establish indicator convergence. That
still requires a recorded readiness/convergence check. Clock mapping is not
inferred from timestamp numbers or the current server offset.

`config/research/liquidity_sweep_reclaim_v010/LSR_BoundedHistoryExport.mq5`
uses fixed symbol BTCUSD and one of the two fixed windows. It refuses the known
active terminal data directory, requires an explicitly matching isolated data
directory, refuses connected/trade-enabled terminals and tester execution,
and requires a fresh single-component output folder. It requests daily M1 bars
and all tick records, preserving duplicate ticks, flags and raw time values.
It performs no UTC conversion, interpolation, deduplication or trade evaluation.

CopyRates and CopyTicksRange endpoints are inclusive, so requests end one second
or millisecond before the next daily boundary. Errors, interruption or invalid
bounds leave outputs quarantined. A zero-row day is recorded, not certified as a
valid closure. Even a successful export requires a separate coverage/session
audit, stable file hashes and source lineage. Raw CSV headers deliberately differ
from the UTC audit schema; normalization needs admitted historical clock rules.

The script's offline checks are application checks, not proof of network
isolation. No terminal may be launched until the external isolation preflight
also passes. Native cache containers must not be copied wholesale when they
include dates outside the authorized population. The annual M1 containers do;
an approved bounded native extraction route or a bounded raw export is still
required. This script has not solved that container-isolation problem.

Build receipt:
`artifacts/lsr_history_reuse/20261210/export_preparation.json`.
The candidate's source, inputs, binary and false pin flags remain unchanged.

References: [CopyRates](https://www.mql5.com/en/docs/series/copyrates),
[CopyTicksRange](https://www.mql5.com/en/docs/series/copyticksrange),
[terminal state](https://www.mql5.com/en/docs/constants/environment_state/terminalstatus).
