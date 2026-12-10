# P1489 recorded-attempt recovery

Status: PASS_TRACE_RECOVERY_AND_OBSERVED_NATIVE_PARITY. DEVELOPMENT only; edge_status=UNVERIFIED; module remains PARKED.

The complete local tester-agent log contains all 101 attempt records. Only the terminal-forwarded mirror was truncated. All 176 records match the forwarded records in order and prefix. The unchanged strict trace auditor passes; all 37 signal fingerprints match, and the three native-history comparisons pass on the declared window.

| Outcome | Attempts |
| --- | ---: |
| Spread-to-stop rejection | 58 |
| Pivot on wrong side of market | 29 |
| Buy stop not below entry | 6 |
| Sell stop not above entry | 3 |
| Successful placement | 5 |
| Total | 101 |

The previously missing 38 attempts are 29 wrong-side limits and 9 invalid stop geometries. Twelve formerly silent signals account for 36 attempts; signal 34 accounts for the other two. Those 38 attempts never reached the risk/spread calculation, so their zero spread values were unmeasured placeholders, not evidence of passing the spread gate. The earlier gap file's remainder of seven included five successful placements.

No new EA, input change or tester run was required. The original sealed evidence remains unchanged; recovery is additive. Observed parity on this window does not establish universal equivalence or profitability. Five positions still produced net -41.22 USD.

The recovery bundle contains a byte-exact UTF-16 agent-log snapshot, a bounded UTF-8 child-run slice, all complete attempts, strict audit results, native parity comparisons, provenance, and a hash manifest. See recovery_summary.json for its absolute location and recovery_provenance.json for source hash and byte/line bounds. Future capture should preserve the tester-agent log rather than relying solely on its forwarded mirror.
