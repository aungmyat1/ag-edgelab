# MT5 Assistant task: compare P1489, P1490 and P1491

Implement no new rules. Execute this bounded DEVELOPMENT comparison on the CURRENT terminal's Strategy Tester, sequentially. Do not isolate in another terminal, restart the terminal, attach an EA to a chart, change live/account/global Algo Trading settings, or place/modify/cancel live/demo orders. Leave existing chart EAs alone. Tester-only research is authorized; broker activity is not. Record the current-terminal owner exception additively; do not rewrite historical contracts. No cloud/remote agents, optimization, forward or OOS/holdout access.

## Locate and verify

Read this package's README.md, run_contract.json, source_manifest.json, build_receipt.json and preparation_receipt.json. The Common/Files handoff path and installed files are in preparation_receipt.json. Verify every hash in its artifact_manifest.json; verify installed hashes against installation receipt before launch. Preserve and hash all protected parents and sealed evidence. Do not rely on source/version names alone. All three presets/INIs are staged; INIs use UTF-16LE BOM/CRLF. Input InpExecutionMode=0 means child market orders; INI ExecutionMode=0 separately declares zero tester delay.

If an indexed binary cannot load, first preserve the nominated binary and full hash. Rebuild only a NEW child from verified source/helper with the documented compiler/include target, record actual tested EX5 hash, build log and zero errors/warnings. Do not assert binary equivalence from equal source or byte sizes. Do not rebuild/replace P1489 to force its baseline to match; stop if control cannot load unchanged. Never overwrite an existing artifact.

## Execute exactly three arms

1. P1489 control: original pivot-limit/divergence preset and unchanged installed parent binary. Compare full native trading-deal sequence, initial order plans and printed metrics against the sealed P1489 comparison and P1488 baseline. Ignore generated ticket IDs only. Reference performance: net -41.22, five positions, twelve trading deals, seven exits, 117 trails, two BE steps, 119 SL/TP requests. Counts/PnL alone do not establish trade parity. If control drifts, capture and STOP before children.
2. P1490: original divergence detector with first-available-tick market entry; one attempt, no delayed retries.
3. P1491: same market execution; RSI14 recovery (buy <=40 to >40; sell >=60 to <60) plus strict daily-pivot candle touch and directional close. No inherited RSI range band. This is a declared confirmation/location bundle, not RSI-only attribution.

For all arms: BTCUSD M5, Model=4, [2026.08.01 00:00,2026.10.01 00:00) BROKER SERVER dates, $10000 USD, leverage1:500, risk0.5%, local agent127.0.0.1:3000, all broker hours/days including weekends where symbol tradable. No extra hour break or UTC filter. Common magic20261266, no manual-trade management. Validate actual own input dumps, not just filenames. P1490/P1491 must show 12-case INDICATOR_RULE_SELFTEST and existing five-case split self-test PASS, market execution, divergence on/off as declared, retry false/max1, 12% spread cap, partial50%@1R, BE1R and ATR14x2 only after successful partial/BE. Reject unexpected alternate presets.

## Capture after EACH run, before starting the next

Use a new evidence directory with unique receipt/run IDs. Export native report JSON and XLSX, complete orders and deals JSON/tables, exact used SET and INI, actual tested source/helper/binary hashes, full input dump, tester completion and all quality fields. Export immediately because later runs replace in-memory results.

CRITICAL: preserve full local TESTER-AGENT log under:
C:\Users\aungp\AppData\Roaming\MetaQuotes\Tester\9BB124B7D418C7FB69DF2865535BA9BF\Agent-127.0.0.1-3000\logs\
Bind a bounded slice to this arm's expert-load/input/start/completion markers. Detect BOM; these logs may be UTF-16. Keep a byte-exact raw snapshot and UTF-8 bounded slice with line/byte bounds and SHA256. Terminal\...\Tester\logs is a forwarded mirror and previously truncated all long attempts. Do not mistake that for missing agent records. Do not copy a slice containing several runs into a single-run trace audit.

Use the bundled unchanged audit_trace.py on each bounded journal to validate P1489_OBS closure. All children retain that protocol prefix. Child summaries must close signals/endings/attempts/results, zero unclassified reasons, maximum one attempt per signal. RETURN_TRUE/request_called are method outcomes; reconcile actual native fills. Scan for all tick-fallback/discard/missing/generation disclosures using correct encoding, preserve exact report History Quality label and counts. Model4/no fallback phrase alone does not prove a clean tick population.

Validate no invalid-side stops sent, no duplicated signal submissions, no trail before confirmed half+BE, no volume rounded upward, complete position-volume closure, and cash reconciliation including commissions/swap/fees. A successful CTrade Boolean is not proof of a fill. If positions exist at window end, identify tester liquidation separately. No silent data removal. Keep failures and partial runs. Allow at most one identical repeat for a failed operational capture, never parameter tuning.

## Compare and report

Deliver control/P1490/P1491 table: detected signals, attempts, first-failure counts, orders, filled entries, closed positions, exit deals, position-level win rate, gross profit/loss, net after OBSERVED costs, PF, max equity DD, average net per position, total/average R where recorded initial risk supports it. Separate exit-deal win rate from position win rate. Record expected vs actual entry, spread/stop and slippage where observable. Unknown realistic commission/delay costs stay NOT_ESTIMABLE; observed zeros are not a cost-free claim.

Compare P1490-control as execution-bundle effect, P1491-P1490 as trigger/location-bundle effect, and P1491-control as total change. No parent/child trade-parity requirement for behavior-changing children. More trades is not a winner criterion. With small samples return INSUFFICIENT_EVIDENCE, and do not promote from one favorable short window. edge_status=UNVERIFIED for this task.

Rehash protected files, disclose all authorized deviations, include owner authorization/current-terminal note, actual run IDs, immutable manifest/SHA list and scripts used. No existing baseline, correction or recovery bundle edits. Return status IMPLEMENTATION / EXECUTION / DATA / RECONCILIATION separately, limitations, exact evidence path and a concise comparison. Stop after this three-arm comparison: no longer window, tuning, live deployment or additional variant.
