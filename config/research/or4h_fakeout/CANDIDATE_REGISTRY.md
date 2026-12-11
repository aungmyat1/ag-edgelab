# OR4H candidate navigation index

Updated 2026-12-11. Derived strategy-local index; official candidate and OOS decisions remain in `config/governance/`. Entries here do not authorize execution, grant OOS access or register a production candidate.

| Identity | Version label | Parent / lineage | Research decision | Evidence status | OOS / freeze |
| --- | --- | --- | --- | --- | --- |
| OR4H_M5_FIXED0700_FAKEOUT_R1 | Native v1.00; optional documentation alias v0.1 | Repaired supplier draft; source equivalence not claimed | PARK/HOLD broader testing; Sprint 1 closed `INSUFFICIENT_EVIDENCE` | UNVERIFIED; baseline and Sprint 1 reconciled, live costs/data authority incomplete | Not frozen; no OOS opened; future partitions unassigned |

Current record: [baseline SPEC](versions/v1_00_baseline/SPEC.md), [run SUMMARY](versions/v1_00_baseline/runs/R_20261211T054051Z/SUMMARY.md), [artifact pins](versions/v1_00_baseline/artifact_refs.json).

Latest readiness addendum: [blocker diagnostics](BLOCKER_DIAGNOSTICS.md). Tick access recovered for bounded requests with documented gaps; live costs and execution-guard confirmation remain incomplete. INSUFFICIENT_EVIDENCE describes readiness, not a newly issued production verdict.

Sprint 1 gate: [gate record](SPRINT1_GATE_RECORD.md) records verdict `INSUFFICIENT_EVIDENCE` with the candidate neither rejected nor promoted, over [execution_cost_model.json](execution_cost_model.json), [historical_cost_transfer_policy.md](historical_cost_transfer_policy.md) and [data_qualification_audit.json](data_qualification_audit.json). `DQ-1`/`DQ-3`/`DQ-4`/`DQ-5` are blocked and `DQ-2` is partial, so Sprint 2 and Sprint 3 stay paused and no OOS window was assigned.

`v0.1` in supplied templates is a documentation alias, not a change to the compiled EA version or strategy identity. No candidate called `OR4H_M5_FIXED0700_FAKEOUT_V02_EMA50_1RPARTIAL` has been implemented, preregistered or evaluated by this work. See the deferred ideas list.

For future children: assign a new exact behavior identity; pin the parent, spec and search budget before evaluation; record every unsuccessful child as well as survivors. Reopening a consumed OOS window must follow the authoritative access policy, not an entry in this index.
