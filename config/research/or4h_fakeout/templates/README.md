# Research record workflow

1. Draft a child [SPEC](SPEC.md), including exact changed mechanism, parent pins, dataset role, cost authority, test budget and falsification/stopping rules. Resolve missing semantics before locking.
2. Commit the locked spec before evaluation. Implement the identified child, preserving the parent, and commit source/preset/spec together as the runnable snapshot. A completed run SUMMARY necessarily follows execution; do not backdate it into the pre-run commit.
3. Capture each unique native report, orders/deals and decoded full log before the tester overwrites mutable slots. Preserve failed launches separately from completed runs.
4. Write [SUMMARY](SUMMARY.md) immediately, with actual hashes and gaps. Add a row using [CHANGELOG_LEDGER](CHANGELOG_LEDGER.md), including failures. Subsequent corrections are additive events.
5. Update the navigation index and authorized governance records as applicable. Freeze/OOS authorization is separate from documentation status. Raw reports/ticks/logs stay external with verified hash pointers.

Reuse the existing OR4H tools: `audit_background_report.py` parses native HTML and reconciles cash/volume; `audit_log.py` checks candidate/order-request closure; `sprint1_gate.py` joins planned risk and computes canonical DEVELOPMENT metrics. None alone establishes complete tick authority or production verification. Do not build duplicate parsers solely to match a suggested folder layout.
