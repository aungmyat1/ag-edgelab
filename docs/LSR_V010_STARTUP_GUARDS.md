# LSR v010: startup and combined guard integration

Revision `0.10.0-draft.4`, 2026-12-10 (Asia/Rangoon).

`LSR_V010_Guards.mqh` is the EA's single guard entry point. It includes the
classic-pivot guard and unresolved pin declarations. It is included after this
EA's 65 input declarations; it is not a generic plug-in for arbitrary EAs or
the example's differently named inputs. No retired-parent file was changed.

## Applied behavior

- First reject non-tester execution, optimization and unregistered forward
  passes, wrong symbol and wrong period. Return INIT_FAILED on startup failure.
- Compare all 65 effective inputs with the saved regime-ON set, including exact
  `InpRiskPct=0.5`; do not add duplicate `InpRiskPercent` or `InpUseRegimeGate`
  inputs. The run's loss ceiling remains fixed at three in its history guard.
- Require completed specification, cost and history pin declarations and valid
  hash syntax before property/data access. All three readiness flags are false
  in this package. Empty hashes and -1 numeric sentinels are unresolved values,
  not broker facts. No numeric values from either pasted example were adopted.
- When real evidence is admitted, compare the declared symbol properties using
  error-checked native accessors: custom identity, precision, contract/tick
  math, volume constraints, stop/freeze levels, calculation/trade/filling/order/
  expiration modes, spread policy, margin values, swaps and currencies.
- Check USD, 1:100 and the initial $10,000 balance. Reinitialization after
  balance changes therefore rejects startup rather than silently resuming.
- Validate completed classic D1 pivots before indicator allocation; retain the
  existing indicator-handle checks. Set startup-ready only after initialization
  succeeds. Non-tester deinitialization/chart handlers perform no chart cleanup.
- Keep pending/open exposure management before the entry gate on initialized
  ticks. A loss halt blocks new submissions without disabling existing SL/TP/
  trailing management. Existing pending orders are not canceled merely by the
  streak halt; its policy is to block new submissions.

## Adaptations to the supplied combined header

The pasted header contains an undefined enum alias
`LSR_D1_PIVOT_ZERO_OR_NON_POS`; the integrated code retains the existing valid
status names instead. It retains five classic floor pivots and fixed shift 1,
not the illustrative D1 high/low/midpoint or a configurable current-bar shift.

The pasted `1e-9` net-zero band is not adopted: the owner specified net<0 versus
net>=0. Numerical precision still needs runtime fixtures; no tolerance has
silently become a trading rule. All signed position profit, commission, swap
and fee remain included.

The existing history-reconciled, whole-position completion ordering remains in
use rather than a callback that remembers only the most recent position ID.
The guard does not zero its run-halt state in OnInit. There is no new daily reset
or cooldown. History/state and unallocated-charge anomalies remain fail-closed.
Rejections are not position completions and cannot increment the streak.

## Actual pinning remains incomplete

The symbol, cost and history fields in `environment_pin_template.json` remain
null. In particular no zero commission, zero swaps, zero delay, tick value
0.01, contract size 1 or point/digits snapshot has been certified as historical
authority. `LSR_V010_Pins.mqh` must be regenerated from admitted evidence and
the candidate rebuilt before initialization can pass.

Readiness flags and syntactically valid hashes are not proof of authority.
An external preflight must verify the content hashes, dates, broker timezone/
sessions, data coverage, account-specific fees, swap weekdays and rollover,
margin rates, tester group settings and INI against the actual evidence files.
Commission schedules cannot be established by SymbolInfo alone. The current
code does not read or authenticate external manifests, history files or tester
fee/group settings; host preflight remains required. A combined bundle hash
cannot include its own hash; use a detached checksum for a canonical manifest
whose members carry actual independent content hashes.

## Smoke and full replay: still blocked

The EA compiled cleanly in a fresh editor-only portable workspace. No MT5
terminal, script, smoke test, optimization or replay was launched. Startup
refusal with unpinned values is established statically, not a runtime test.

After evidence and contract gates pass, run independently identified engineering
fixtures for wrong configuration, missing D1 data, the loss halt, rejection
accounting, delayed fees and block reporting. One short smoke that does not
exercise three losses cannot prove the three-loss halt. Preserve the fixed
broker-entry-time block map; do not move boundaries to produce a smoke pass.

A smoke pass may set an engineering field such as `SMOKE_TESTED_READY_FOR_DEV`.
It does not change `edge_status=UNVERIFIED`, permit deployment, unfreeze the
candidate, or authorize OOS. Full replay requires the exact frozen code/input/
data/cost/INI bundle and separately satisfied gates.
