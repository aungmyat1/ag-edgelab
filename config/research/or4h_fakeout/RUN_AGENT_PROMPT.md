# MT5 Assistant: separate OR4H variant and cross-family comparison

Use the CURRENT terminal's Strategy Tester. Do not create an isolated terminal, restart MT5, attach/detach chart EAs, change account/global Algo Trading settings, or place/change/cancel broker/demo/live orders. Tester-only research authorized. Preserve charts and existing EA activity; report observed activity without intervening. No optimize/forward/cloud/remote/OOS/holdout. No new rule or parameter tuning.

Read README.md, supplier_provenance.json, run_contract.json, build_receipt.json, preparation_receipt.json and the new handoff manifest. Verify all installed and handoff hashes. The supplier original is preserved as text ONLY, is not the tested variant and must not be compiled/attached as a live EA. Do not overwrite any previous source/binary/preset/report/evidence. Record owner-authorized current-terminal DEVELOPMENT/non-canonical status additively, leaving old governance contracts intact.

The OR4H variant is independently identified `OR4H_M5_FIXED0700_FAKEOUT_R1`, with magic20261292. It deliberately differs from the supplier in the listed repairs and comparison risk settings. Fixed07:00 BROKER-SERVER anchor, not a validated New York clock conversion. Range07:00–11:00; only completed later M5 bars trigger. Preserve all broker days including weekends. Do not add a weekend filter, force a23-hour day, or silently convert timestamps.

Comparison population: BTCUSD M5, Model4, broker dates [2026.08.01 00:00,2026.10.01 00:00), USD10000,1:500, risk0.5%, spread/stop12%, zero delay declared, local127.0.0.1:3000, optimization/forward/remote/cloud OFF. Native broker costs and symbol settings must match. Record slippage tolerances (OR4H20points versus Pivot10); do not claim every execution setting is identical.

## Arm order and budget

1. P1489 unchanged control from the earlier three-arm package. Verify full native-deal/order-plan parity against sealed reference (net-41.22, five positions,12trading deals,7exits are sanity checks only). Stop if control drifts. Never rebuild parent to force equality.
2. P1490 divergence market child, exact final `_r2` installed paths/preset/INI from `config/research/p1490_indicator_market/preparation_receipt.json` and its Common handoff. Do not use the superseded unlaunched preparation.
3. P1491 RSI recovery market child, same final `_r2` package.
4. OR4H R1 from THIS package's preparation_receipt.json, unique expert/preset/INI. Check `OR4H_SELFTEST PASS cases=9` and exact native input dump, especially07:00 fixed clock, multiple trades true,0.5risk,12spread,2R, captrue/2.5ATR,6bar structure,10point buffer, unique magic.

The new owner request authorizes this additional arm; do not edit the old three-arm contract's budget. If arms1–3 already have sealed complete exports from matching exact source/binary/input/data/window/terminal environment, reuse them after verifying identity and matching comparability instead of relaunching unnecessarily. Clearly report reused versus fresh runs. Planned new launches maximum4; one identical operational capture repeat allowed only if required, record failed attempts. No parameter search/new windows. If identity/comparability cannot be established, stop with missing evidence.

## Capture each run BEFORE the next

Immediately export native report JSON/XLSX, full native orders and deals, exact input dump and used SET/INI, source/helper/binary hashes, compile provenance and completion receipt/runID. Preserve full byte-exact TESTER-AGENT log and a bounded run-specific slice. Actual agent root:
C:\Users\aungp\AppData\Roaming\MetaQuotes\Tester\9BB124B7D418C7FB69DF2865535BA9BF\Agent-127.0.0.1-3000\logs\
Detect UTF-16 BOM; keep SHA/byte/line bounds. Do not rely solely on the terminal-forwarded mirror, which previously truncated long P1489_OBS messages. Do not overwrite sealed baseline/correction/recovery artifacts. Audit all tick-fallback/missing/discard disclosures; record exact report quality label and tick/bar counts. Model4/no warning alone does not certify pure real ticks.

Use previous audit_trace.py for P1489/P1490/P1491 closure; trade-parity option only for P1489 control. Use THIS `audit_log.py BOUNDED_AGENT_LOG` for OR4H. Require candidate/terminal closure, requests matched to plans, measured risk/spread within contract, valid protective geometry, no stale broker results for uncalled requests. OR4H accepted retcode/API outcome is NOT fill proof; reconcile native orders/deals/positions separately.

Verify at least representative OR4H ranges against all48 bars; a missing-bar range must skip. Check opening-range candle excluded, only close-outside arms, later strict inside-close triggers, full excursion extremes incl return candle, no stale opposite-side setup, no concurrent magic-position/order, one attempt per signal. Stop/target-only management: no partial/BE/trailing should occur. Oversized-SL logic must only tighten if valid;2.5ATR is not a hard guaranteed stop cap. No volume rounded up. Identify tester end-window liquidation and positions crossing07:00 separately. Native9-case selftest PASS does not replace these checks.

If a NEW child binary cannot load, preserve it and its hash first. Rebuild only that child from the pinned source using documented compiler/include target, record actual EX5 source/binary/target/log hashes, require0errors0warnings. Equal source or size is not binary equivalence. Never rebuild/change P1489 to repair drift. No tester launch if guards/inputs/checks fail.

## Deliver comparison and sealed evidence

Table all four arms: signal/candidate/attempt counts and rejection reasons, orders/fills, closed positions, exit deals, position win rate separately from exit-deal win rate, net/gross profit/loss, PF, max equityDD, average net per position, total/average R where initial-risk evidence supports it. Reconcile cash, volume, commission/swap/fees to native rows. Unknown real costs remain NOT_ESTIMABLE; observed zero costs are not zero real trading friction. Display differences versus P1489 and versus P1491; report reused and fresh IDs.

This is cross-family comparison: OR4H changes setup, eligibility hours, stop and full-position2R exit. A better outcome cannot establish that one filter caused the gain. Do not force equal trade counts or require child trade parity. Small samples/data caveats mean INSUFFICIENT_EVIDENCE; no promotion, edge claim, live deployment or tuning. edge_status stays UNVERIFIED.

Write a new evidence directory with independent hash manifest, comparison JSON/Markdown, actual run receipts, all exported tables, audits, deviations and protected-before/after hashes. No pre-existing file/evidence edited. Return separate implementation/execution/data/reconciliation statuses, exact evidence path and limitations. Stop after the declared comparison.
