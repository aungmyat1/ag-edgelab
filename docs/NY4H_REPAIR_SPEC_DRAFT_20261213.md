# NY4H tester-only repair specification — owner decision draft

Status: PREPARED_FOR_OWNER_DECISION. Not a frozen candidate, preregistration, compilation approval, or launch allowance. Parent: recorded NY4H submission source SHA-256 `50062f19f34a0011f8689179e59efe593aece2e512933ef00a95a425fea83b8d`. Proposed distinct candidate label: `NY4H_REENTRY_RESEARCH_V1_01`, not OR4H v1.00.

## Recommended semantics to approve as one bundle

1. Preserve the intended New York 00:00–04:00 range, rather than silently equating it with fixed broker 07:00–11:00. Require a versioned, evidence-backed historical broker-to-UTC offset schedule before any run. Missing clock authority blocks launch; no guessed schedule. Evaluate the lock on the first tick at/after range closure using only completed window bars. Require all expected M5 timestamps, 48 bars for the normal four-hour window, and retain the 20-point minimum height. Handle any clock discontinuity explicitly in the binding rather than assuming continuity.
2. Use strictly inside re-entry (`low < close < high`). A boundary close retains the pending breakout and updates its extreme but does not enter. Opposite breakout replaces it. Closed M5 signals only; current bid/ask prices the subsequent market entry.
3. Resolve the misleading “nearest swing” wording as a rolling extreme, not a pivot detector: lowest eligible low / highest eligible high over the last 12 closed M5 bars including the signal bar. Preserve ATR(14), 2.5 threshold and 10-point buffer. Evaluate distance from executable entry, tighten only when the buffered proposed stop is valid and closer than the original. If valid ATR/history exists but no tighter swing exists, retain the original stop. Missing required ATR/history rejects the attempt. This is conditional tightening, not a hard ATR stop cap.
4. Preserve this submission's 0.25% equity risk, 15% spread-to-stop limit, 2R target, three accepted entries per NY date, and one position at a time. Do not change them to OR4H settings to chase a comparable P/L. Enforce the 22:00 NY cutoff on actual entry time, not only signal-bar opening time. No forced daily position close; fixed SL/TP only, plus separately declared tester-end liquidation.
5. Block new entries for this symbol/magic when either an own position or own pending order exists; reset pending breakout state while occupied. Consume a re-entry once even when a local gate rejects it. Reset daily setup state and entry counter on NY midnight. Count confirmed accepted trade requests rather than CTrade boolean alone; distinguish accepted from actually filled in the audit. Validate the eventual synchronous/fill policy explicitly before freezing.

These recommendations deliberately change supplied behavior and must remain a new identity. They do not amend the preserved submission or the OR4H candidate.

## Repair implementation after semantic decision

- Correct the `g_lastBarTime` / `g_lastM5BarTime` identifier mismatch consistently.
- Add a tester-only guard; reject optimization/forward execution for the initial candidate. Preserve dry-run default true. Dry-run logs remain diagnostic only; a later tester execution mode needs explicit launch authority.
- Use coherent executable bid/ask, directional stop checks, broker tick-grid prices and minimum stop distance, OrderCalcProfit-based risk, floor-to-step volume, below-minimum rejection, explicit planned-risk cap, and OrderCalcMargin/free-margin checks. Remove fixed-volume fallback from this new research identity.
- Record candidate/terminal reasons, range rejection and signal timestamps, quote/stop/target, risk/volume/margin observations, trade result codes, and summary counts. Distinguish precision and authority of each observation.
- Keep frozen OR4H source/binary/settings and existing evidence untouched.

## Verification and later comparison

After owner disposition, implement in an isolated candidate directory and run offline deterministic checks for complete/missing range bars, boundary re-entry, opposite breakout, cutoff, state while occupied, below-minimum sizing and stop geometry. Compile only after the documented semantic conflicts are resolved. Report actual compiler output and separate source/binary hashes; neither currently exists for the proposed repaired candidate.

Then prepare, without launching, a candidate-specific DEVELOPMENT comparison protocol. The existing OR4H window is known/exposed DEVELOPMENT, not fresh OOS. Any comparison must disclose changed risk, filters, clock and sampling and cannot attribute differences to a single cause. Do not assume the old launch allowance transfers. Freeze actual clock/data bindings, end policy, artifacts, gates, and a separately authorized launch budget before running. No new OOS windows or acceptance thresholds are invented here.

## Current completion status and next gate

Submission preservation and source comparison: COMPLETE. Repair specification: COMPLETE AS DRAFT. Repaired source: NOT_BUILT. Binary: NOT_BUILT. Tests/compile: NOT_RUN. Launches authorized by this document: ZERO. Edge status: UNVERIFIED; production verdict NOT_ISSUED.

Next gate: owner accepts or edits the five semantic decisions above. Once resolved, implement and validate the separate tester-only candidate; historical clock evidence remains a prelaunch dependency, not permission to guess an offset.
