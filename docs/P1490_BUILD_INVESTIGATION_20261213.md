# P1490 build investigation — 2026-12-13

Investigation COMPLETE WITH LIMITATIONS; candidate UNVERIFIED; launch readiness INCOMPLETE. No source/binary/preset edits, compilation, tester launch or order action occurred. Only additive investigation/decision documents were written. All paths and current hashes, including the observed dependency closure, are in [the machine-readable receipt](P1490_BUILD_INVESTIGATION_20261213.json).

## Finding and exact authority conflict

The mismatch is a documented replacement build, not a detected source edit. The preserved preparation build receipt names a 91,274-byte binary; that binary still matches the repository and the preserved pre-recompile copy. The installed terminal binary is a different 92,222-byte build. Repository, installed and evidence-snapshot source hashes agree; the custom helper hashes also agree.

The preserved COMPARISON_REPORT.md action record says the source was recompiled solely to register it in the MCP index. The current terminal's `logs/metaeditor.log` independently records the installed source compile at 2026.12.11 10:43:34.615, completion 10:43:39.577, zero errors/warnings, 4,758 ms, AVX2 + FMA3. These are log-labelled times; no historical timezone inference is made.

However, OWNER_AUTHORIZATION_RECEIPT.md section 5 explicitly forbids “any rebuild of the children.” Its later comparison report discloses exactly such a rebuild. This is an unresolved historical authorization deviation. The report's “implementation PASS” classification does not repair that conflict. Dependent compile/launch/promotion is stopped; neither artifact is overwritten or selected as authoritative by this investigation.

The operational cause of the mismatch is therefore established: the nominated artifact was replaced by a later compile. The exact compiler/include/code-generation reason for the 948-byte difference is **not available** from the located records. Matching source/helper does not prove identical compiler environment or behavior. “MCP indexing” is the report's stated motive, not a proven technical need to recompile.

## Artifact lineage

| Artifact | SHA-256 | Bytes |
|---|---|---:|
| Repository / installed / preserved source | `428e65f855e053e4353a38ae362ae6c7f68559ace7c584a2752245cfdcea9fe0` | 83304 |
| Repository nominated binary / preserved pre-recompile copy | `785594c64bd0ec36a6e6f6180aaa9a7ea103a970c8b61077b5d015c868b46953` | 91274 |
| Installed replacement binary | `b84c8caae84412128ce9da3751c6d96c17d38056c146e9d392830da62e31a489` | 92222 |
| Repository / installed / preserved custom helper | `55d495963f36fed51d76d9961fefcf6703bd871a1f57470ce5d8dfbb44480d8d` | 7618 |

Exact key locations:

- Repository source/binary/log: `D:/edge lab bybit/ag-edgelab/config/research/p1490_indicator_market/generated/PivotEmaRsiScalper_v1490_IndicatorMarketResearch.{mq5,ex5,mq5.compile.log}`.
- Installed source/binary/helper: `C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/9BB124B7D418C7FB69DF2865535BA9BF/MQL5/Experts/Research_Releases/P148_SpecA/v1_490_r2/`.
- Preparation package: `C:/Users/aungp/AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_P1490_P1491_IndicatorMarket_20261211T035717Z/`.
- Historical run evidence: package subdirectory `evidence/R_P1490_COMPARE_20261211T1036Z/`; particularly `p1490_nominated_before_recompile.ex5`, `p1490_source_snapshot.mq5`, `p1490_helper_snapshot.mqh`, `COMPARISON_REPORT.md`, and `OWNER_AUTHORIZATION_RECEIPT.md`.

The package's 26 artifact_manifest entries were independently rehashed: zero mismatches. The preparation receipt initially binds the nominated binary, not the replacement. Its historical source/compiler record must not be relabelled a receipt for the replacement.

## Build records and dependencies

The preparation build log reports zero errors/warnings, 1,163 ms, AVX2 + FMA3. The preserved build receipt pins its portable MetaEditor path and SHA-256 `0f1f2386d27b3996dbad4d2cbf2b060ac1f3d536fcd38d4885d92b7a4e46c9af`. Availability/current hash at that exact path is recorded in the JSON; a current file is not proof of its historical use in the replacement compile.

Direct includes are Trade/Trade.mqh and P1489_AttemptTrace.mqh. The current transitive Trade library dependency closure (including Object.mqh, StdLibErr.mqh and Trade information headers) was hashed in the JSON. A contemporaneous replacement-compile include-hash closure, exact compiler executable hash and complete replacement build receipt are **not available** in the located preparation/run records. MetaEditor logs prove the compile event but do not establish these missing facts. No new build was used to fill this gap.

Recommended disposition: retain nominated and replacement binaries under distinct artifact identities; retain the historical run as disclosed noncanonical evidence with the authorization deviation. Do not discard or retroactively approve it through a manifest edit. For future work, owner selects quarantine/requalification or separately authorized fresh binding after independent review. An isolated reproducible build may be proposed later; none is authorized or performed now.

The prior inventory understated available historical evidence: a three-arm run receipt/report exists, and the original preparation budget is not a fresh available allowance. All new budgets must be separately approved. The report also documents truncated journal trace fields; this investigation does not revalidate performance or repair those missing fields.

Next gate: owner disposition of the rebuild deviation and approval/edit of the consolidated decision sheet, followed by engineering preparation and independent review before launch.
