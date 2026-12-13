# BacktestLoop integration checkpoint

Date: 2026-12-09 (Asia/Rangoon). Status: CONFIGURED_READ_ONLY;
client reload/restart required for native tool discovery.

edge_status=UNVERIFIED
verification_stage=EXTERNAL_ENGINE_CAPABILITY_REVIEW

## Applied configuration

The personal Codex config now has a `backtestloop` Streamable HTTP server.
The existing config was backed up before appending the server; other server
settings were preserved and the resulting TOML passed the installed CLI parser.
The user credential is stored only in the personal connection URL, outside the
repository. Never copy the credential-bearing URL into reports, tracked files,
screenshots or public diagnostics. Use a redacted URL when describing setup.

Endpoint without credentials:
`https://api.backtestloop.com/agent/api/mcp/backtestloop`

Sixteen read-only tools are allowlisted: fee-model lookup; job/result/file reads;
job glob/grep; and training result/run/file reads. Creation, execution, editing,
deletion, training and third-party video-model calls are not enabled by this
connection profile. No global permission setting was changed.

## Verified behavior

- MCP initialize and tools/list succeeded; server identifies as BacktestLoop 1.0.0.
- Tool catalog includes backtest jobs, strategy files, orders/trades and training.
- Bearer-only initialization/catalog discovery succeeds, but an actual fee-model
  tool call returned HTTP 401. Query-key authentication succeeded for that same
  read-only call. A successful initialize alone does not prove authentication.
- Crypto fee lookup returned Coinbase spot and Binance spot presets. Neither
  establishes a Bybit linear-perpetual or VT Markets BTCUSD cost authority.
- No backtest job was created/run; no strategy/source/evidence file uploaded;
  no market history fetched; no account subscription or spending changed.
- The CLI recognizes the enabled Streamable HTTP configuration. Its OAuth login
  status is not a validation of API-key authentication; the actual read-only
  query-key tool call is the authentication evidence for this checkpoint.

## Recommended project role

Use this as an optional external research/evidence producer behind a reviewed
adapter. The public documentation describes Backtrader strategies; exact runtime,
fill semantics, instrument support and funding behavior must be verified for the
selected job. Do not infer independence merely from a different hosted service.

The existing Backtesting.py -> vectorbt -> Freqtrade -> LEAN roadmap remains in
force. This connection adds metadata/result access, not a replacement integration
or an owner-approved change of engine sequence. EdgeLab's data authority and
production verifier remain authoritative.

## Next integration checklist

- [x] Discover catalog and validate a real authenticated read-only tool call.
- [x] Configure a credential-separated-from-repository, read-only MCP profile.
- [x] Validate config syntax and preserve other server settings.
- [ ] Reload/restart the client and confirm native BacktestLoop tools are available.
- [ ] Resolve BTCUSD CFD versus BTCUSDT perpetual instrument/data compatibility.
- [ ] Inspect funding, spread/slippage, limit-fill, partial-exit and precision support.
- [ ] Establish dataset provenance, authorized windows and engine/code identities.
- [ ] Define canonical position/fill/cost evidence import and reproducibility checks.
- [ ] Declare a candidate identity, trial/spend budget and exact DEVELOPMENT scope
      before enabling any job creation or run capability.
- [ ] Use controlled DEVELOPMENT comparisons before a frozen candidate is eligible
      for separately authorized unseen verification.

No inspected 2025-2026 report population becomes unseen by moving it to this
service. Hosting a negative strategy on another engine does not establish edge.

## References

- https://backtestloop.com/docs
- https://backtestloop.com/api-reference
- https://backtestloop.com/faq
- https://learn.chatgpt.com/docs/extend/mcp?surface=cli

The provider documentation is descriptive; queried presets are assumptions until
their applicability/provenance is validated under EdgeLab policy.

## Read-only REST bridge follow-up — 2026-12-10

Implemented [the LSR research bridge](LSR_EXTERNAL_RESEARCH_BRIDGE.md) with the
documented public REST API, because native BacktestLoop tools are not exposed
in the inspected session. This does not modify the personal MCP connection.

- `scripts/backtestloop_bridge.py`: local candidate preflight, public health,
  authenticated reference reads, selected existing result export and offline
  observation inspection. No create/run/upload/delete capability.
- Existing EdgeLab fingerprint helpers are reused. Pagination and job/result
  identities are checked; vendor P/L/cost ambiguity does not become net PF/R.
- Public `/dev/health` GET succeeded with status ok / API version 1.0.0;
  authenticated REST access is not validated by that request.
- Scoped bridge/accounting/isolation/governance checks: 80 passed.
- The current LSR candidate is still PIN_BLOCKED, UNVERIFIED. No MT5 flags,
  strategy rules, data admission, costs or production authority were changed.
- No remote job, upload, broker read/mutation or market-history retrieval occurred.
