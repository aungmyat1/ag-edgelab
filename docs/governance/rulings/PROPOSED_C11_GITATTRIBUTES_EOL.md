# PROPOSED_C11_GITATTRIBUTES_EOL

Status: **PROPOSED — awaiting owner ruling.** Written under RULING_R3_03.

## Conflict

The repository ships **no `.gitattributes`**. Every hash-pinned evidence file is
stored in git with LF endings (`git ls-files --eol` reports `i/lf`), and the
pins are sha256 of the **LF bytes**.

On a Windows clone with `core.autocrlf=true` (the Git-for-Windows default), the
working tree is checked out with CRLF. Every `sha256(file bytes)` pin then
fails, because the bytes on disk are not the bytes that were pinned.

Measured on this checkout before correction:

| File | LF hash (pinned) | CRLF hash (working tree) |
|---|---|---|
| `data/artifacts/target_policy_c3_v1_oos/oos_preregistration.json` | `ff49d6fa…` | `bf16a639…` |
| `src/ag_edgelab/campaigns/session_trade_v2/frozen/engine.py` | `d7e0289c…` | `2640b1ad…` |

Result: **29 failures + 5 errors** on a clean Windows checkout, all of them
hash-pin mismatches, none of them a real evidence defect. The same commit is
green on Linux CI, so the defect is invisible to CI and hits only local Windows
work.

This is a reproducibility defect, not an evidence defect. **No pin was
rewritten to fix it** — the working tree was re-checked out with LF instead.

## Options

**Option A — add `.gitattributes` with `* -text` (recommended).**
Disables all EOL conversion, so the working tree always matches the blob bytes
on every platform.

- Consequence: `TREE_SHA` changes (a new file enters the tree), so any
  tree-pinned record must be re-verified. `docs/ci/edgelab-acceptance.yml`
  pins `EXPECTED_TREE_SHA` for a *historical* commit, not for `HEAD`, so it is
  unaffected.
- Consequence: contributors on Windows get LF working trees, which is what the
  pins require.

**Option B — add `.gitattributes` with `* text=auto eol=lf`.**
Normalizes to LF in the repository and checks out LF.

- Consequence: equivalent effect for these files, but `text=auto` still
  performs content-based detection, which is a weaker guarantee than `-text`.

**Option C — document the requirement and change nothing.**
Add a note to `CONTRIBUTING.md` telling Windows contributors to set
`core.autocrlf=false`.

- Consequence: no tree change, but the failure remains one forgotten config
  away, and CI cannot detect it.

## Recommendation

**Option A.** It is the only option that makes the pinned bytes reproducible by
construction rather than by convention. Option C is acceptable as a stopgap if
the owner wants to avoid a tree change in this work package.

## Note

This work package did **not** add `.gitattributes`; it corrected the local
checkout only (`git config core.autocrlf false` + re-checkout) and reports the
defect. Adding the file is a repository change that needs the owner's ruling.

## What this blocks

Reproducible verification on Windows checkouts.

## Owner answer

`null`
