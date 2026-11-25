# Bybit Authority Decision Memo — Draft v1.0

**Status:** Option A selected by owner on 2026-11-24; memo remains `UNVERIFIED_DRAFT` pending independent review  
**Scope:** Bybit `BTCUSDT` linear perpetual research only  
**Authority:** This memo does not amend `ag-edgelab` governance or authorize any activity.

## Context and blockers

`ag-edgelab` is governed as research infrastructure. Its implementation guide says Funnel Lab may not place broker orders and requires the `no broker/live execution` invariant. A Bybit adapter currently exists in the worktree with methods capable of sending, amending, stopping, and cancelling orders behind runtime guards. Those guards are implementation controls, not owner authority. The adapter is untracked and not a canonical approved subsystem. Local governance identifies the crypto data adapter authority as `NONE`, reports `CRYPTO_DATA_ADAPTER_READY=NO`, and identifies missing real-data provenance, completeness/gap checks, and funding authority. The BTC sweep-retest candidate is recorded as `INSUFFICIENT_EVIDENCE`.

No order-write adapter may be used from EdgeLab research, replay, optimization, or validation workflows. Demo mode or `DRY_RUN` does not create an exception to the no-broker rule.

## Options

### Option A — Read-only EdgeLab; separate execution home (recommended)

Keep `ag-edgelab` limited to read-only market-data research and data-authority work. Quarantine or exclude order-write functionality from all EdgeLab research surfaces. If execution is considered later, place it in a separately governed component/repository with its own owner approval and verification.

### Option B — Dual-component split

A read-only Bybit data adapter may live in EdgeLab. Any execution adapter must be in a separate boundary with no research-to-execution call path, no shared write-capable client exposed to research, and independently reviewed interface and permissions. Requires explicit owner decision and architecture review before implementation.

### Option C — Retain order-write in EdgeLab

This conflicts with the current no-broker/live-execution invariant unless the owner formally amends the controlling policy through the required governance process. A dry-run flag, Demo endpoint, confirmation string, test fixture, or gated method does not itself create that amendment or authorize invocation.

## Isolation and authorization separation

This memo does not modify Project 1144985 Objective B, MT5, or ChatExec. Any future Demo test requires its own exact-scope authorization. Any future Live activity requires a separate later authorization; Demo approval never implies Live permission. Neither research acceptance nor a verified research outcome grants execution authority.

## Owner decision block

- Selected option: `[x] Option A  [ ] Option B  [ ] Option C  [ ] Defer`
- Approved repository/component scope: `ag-edgelab remains read-only research/data infrastructure; quarantine/exclude Bybit order-write methods from research, replay, optimization, and validation surfaces. Any future execution belongs in a separately governed component/repository.`
- Owner identity and decision date: `Aung Myat Thu`; `2026-11-24` (date supplied by session; exact signing time not provided)
- Exact policy/annex identifier and SHA-256-LF: `BYBIT-BTCUSDT-ANNEX-01 v1.0 draft; not ratified or hash-pinned`
- Independent verifier and review disposition: `PENDING`
- Separate Demo authorization required: `YES — not granted`
- Separate Live authorization required: `YES — not granted`
- No execution or D0 authorization is granted by this memo: `YES`
- Memo records the owner’s Option A boundary choice only; it does not grant `SPECIFICATION_ACCEPTED`, `D0_ADMITTED`, `HOLD_OPENING_AUTHORIZED`, or `EXECUTION_AUTHORIZED`.
