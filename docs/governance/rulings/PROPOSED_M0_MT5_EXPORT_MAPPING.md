# PROPOSED_M0_MT5_EXPORT_MAPPING

Status: PROPOSED; technical M0 review only, not owner ruling or replay authority.

Conflict: existing C2/C3 proposals leave graph authority and opportunity-unit
selection pending. Frozen FunnelEvent has no first-class run/candidate/sequence
fields; EventTable assumes AND/all-pass implies trade. Flattening legacy sweep
OR confluence into that table changes candidate semantics.

Options:
1. Extend frozen core contracts or select an optimizer/graph authority now.
2. Keep those authorities unchanged and specify a bounded MT5 transport envelope,
   projecting selected actual Boolean observations to existing canonical records
   only in synthetic tests. Preserve complete source chronology and terminal/
   fill/outcome records as sidecars.

Recommendation: option 2 for M0. No production denominator or graph authority is
chosen. Registered synthetic IDs are an explicit test inventory, not a market
population declaration. The synthetic-only validator rejects historical exports.
No PM approval of implementation is treated as owner resolution of C2/C3.

Compatibility: all core serialized types/hashes and WP1 bytes stay unchanged.
The V1 transport is additive; its version names a proposed wire contract rather
than an approved strategy or verifier. The earlier draft remains preserved;
UTC fields become provenance-bearing Stamp objects, tester_mode becomes exact
code plus caption, and time conversion becomes a proof-bearing segment policy.
Consumers must opt in; no automatic migration or reinterpretation of old records.

Blocked production steps: actual writer/import admission, population denominator,
real artifact resolution and clock proof. Before M1/M2 historical use, review the
transport, resolve applicable C2/C3 decisions under existing governance, register
an authorized population/partition, verify all actual bytes and conversion
proof, and demonstrate original/instrumented parity on authorized fixtures.
Independent schema validation and synthetic mapping tests proceed under M0.

Rejected-population diagnostics: synthetic projection also supplies existing
FunnelRunResult objects filtered to reached PASS/FAIL rule decisions and branch
returns for existing branching analytics. Branch/direction node counts include
complete rejection independently of selected_branch. Audit-only rows are excluded
before analytics. Selected-path Boolean stages still cannot summarize rejected
OR alternatives; that adapter gap is explicit. No counterfactual R is inferred.

## Owner answer

`null`
