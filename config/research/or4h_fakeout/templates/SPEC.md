# EA child specification — <exact_candidate_id>

Status: DRAFT. A template is not a locked spec or execution authorization.

- Created / locked timestamp and commit:
- Exact identity / native version:
- Parent identity, commit, source/binary/preset hashes:
- One changed mechanism, or explicitly preregistered bundle and attribution limits:
- Hypothesis and falsification rationale:
- Exact signal/bar sampling, clock, entry, stop, exit and error behavior:
- Risk, lot rounding, spread/stop, exposure and order-state rules:
- Source / preset paths and hashes; compiler/build/target identity:
- Dataset identity/role, exact half-open windows, prior exposure:
- Symbol/TF, native model, deposit/leverage, fixed/random/zero delay:
- Costs: source hashes, embedded versus incremental components, unknowns:
- Search budget including failed children, operational repeats and stopping rule:
- Numeric qualification, sample, uncertainty, risk and robustness criteria:
- Missing-data policy and no-result conditions:
- OOS: NONE for development; any future open requires separate authorized freeze/access event:

Commit the locked hypothesis before inspecting its results. Later source/preset/run snapshots reference that prior commit. Every behavioral change gets a new identity. No tuning on OOS, no resetting search counts, and no retrospective conversion of a summary into preregistration.
