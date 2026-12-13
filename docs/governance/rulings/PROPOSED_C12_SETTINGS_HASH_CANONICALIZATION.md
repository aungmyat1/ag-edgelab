# PROPOSED_C12_SETTINGS_HASH_CANONICALIZATION

Status: **PROPOSED — awaiting owner ruling.** Written under RULING_R3_03.

## Conflict

The preparation workspace records a settings pin in
`config/baseline.json`:

```json
"inputs_sha256": "f56a55a52852c6ee2cab1d61009403d41416ed8afadb41bb1e0468d3620b1316"
```

That value is **not** the hash of the settings object. It is the sha256 of the
**file bytes** of `config/mt5_reference_inputs.json`:

```
sha256(config/mt5_reference_inputs.json bytes) = f56a55a5…  ← the recorded value
sha256_json(the 55 settings)                   = 561a795b…  ← the settings identity
```

Verified by direct computation over all plausible canonicalizations (sorted /
unsorted, compact / indented, key=value lines): none reproduces `f56a55a5…`.
Only the file-bytes hash does.

So the recorded pin cannot be reproduced from the settings it is supposed to
identify. It is a **file** pin wearing a **settings** name.

Separately, the captured `.ini` and `config/baseline.json` agree exactly:
55 inputs, identical key set, identical values, zero differences. The settings
themselves are not in dispute — only their recorded hash is.

## Options

**Option A — adopt the canonical settings hash; record the file pin as a
declared mismatch (recommended).**

- Settings identity: `sha256_json(settings)` = `561a795b…` (EdgeLab's single
  serializer, `data/fingerprint.py`).
- File identity: `sha256(ini bytes)` = `8caf5c6e…` (UTF-16LE with BOM).
- The preparation value `f56a55a5…` is recorded verbatim as
  `PREPARATION_SETTINGS_PIN_KIND = FILE_BYTES_OF_config/mt5_reference_inputs.json`
  with status `MISMATCH_DECLARED_NOT_RESOLVED`.

- Consequence: two clearly-labelled identities instead of one ambiguous one.
- Consequence: the preparation pin is preserved, not rewritten.

**Option B — treat the file pin as authoritative and hash the file.**
Requires the file to be present and byte-stable, and makes the settings
identity depend on JSON formatting rather than on values.

- Consequence: a whitespace change to the file changes the "settings identity",
  which is exactly the failure mode EdgeLab's canonical serializer exists to
  prevent.

**Option C — leave the mismatch unresolved and block settings closure.**
The strategy identity cannot be finalized.

## Recommendation

**Option A.** It uses the repository's existing canonical serializer, keeps the
preparation pin visible and unmodified, and makes the mismatch explicit rather
than papering over it. This is what
`src/ag_edgelab/strategies/btcusdt_legacy_m5_binding.py` already implements.

## What this blocks

Settings-provenance closure for the strategy identity.

## Owner answer

`null`
