# Agent Entry Point

All agents should start with the [project README](README.md), then consult the
[architecture](docs/ARCHITECTURE.md),
[implementation guide](docs/AGENT_IMPLEMENTATION_GUIDE.md),
[branching policy](docs/governance/BRANCHING_POLICY_V1.md), and
[governance records](config/governance/).

Within Funnel Lab, the implementation guide's authority limits apply: Funnel
Lab may not access sealed holdouts or issue `EDGE_VERIFIED`; Edge Validator may
not optimize or change strategy rules; and implementations must preserve the
`no broker/live execution` invariant. The presence of an adapter or gated write
method does not itself grant authority to use it.

If code and documentation disagree, stop and report the conflict rather than
reinterpreting authority.