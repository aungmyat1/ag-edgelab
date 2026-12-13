# Consolidated owner decision sheet — DRAFT, 2026-12-13

Objective: prepare a governed DEVELOPMENT comparison and later independent verification. Current edge_status UNVERIFIED; launch readiness INCOMPLETE. Every recommendation below is PENDING OWNER DECISION, not an approval, preregistration, compile permission or launch allowance. The owner's current directive permits investigation and decision preparation only.

## Confirmed authority split

The strategy owner alone decides intended NY4H rules/conflict resolutions, IS/OOS dates, DEVELOPMENT scope, comparison design and launch/retry budgets. The engineering agent implements approved rules/build receipts, artifact bindings, manifests/presets, record collection/reconciliation, run-bound ingestion/provenance and budgeted tester operation. Broker/historical records alone establish historical clock/contract/financing facts; unsupported facts are `not available` or unresolved. A separate independent reviewer checks frozen artifacts; only production policy issues an edge verdict from qualifying evidence. No role may fabricate missing authority or retroactively cure a process deviation.

## Decision A — P1490 historical artifact disposition

Recommendation: quarantine the installed replacement binary and its historical result from promotion, retain both builds and record the rebuild prohibition conflict. Do not overwrite the repository binary or amend the preparation receipt to pretend it nominated the replacement. Permit a later separately identified requalification plan only after independent review of the [investigation](P1490_BUILD_INVESTIGATION_20261213.md). Historical replacement compiler/include receipt is `not available`; exact byte-growth mechanism unresolved. This sheet does not approve a new compile.

## Decision B — NY4H intended rule contract

Recommendations below resolve the original proposal versus supplied repair explicitly. They are a new child identity, provisionally `NY4H_REENTRY_RESEARCH_V1_02_DRAFT`; frozen identity/hash follows implementation, never precedes the actual source.

| Rule/conflict | Recommended default to approve |
|---|---|
| Clock | NY 00:00–04:00 based on dated broker-to-UTC history plus explicit NY conversion schedule; no assumed constant offset 7. Missing broker authority blocks the affected window. Clock discontinuities require an explicit policy before freeze. |
| Range completeness | Exactly 48 valid contiguous closed M5 bars, 00:00–03:55 on an ordinary four-hour day; minimum height 20 points. Reject missing/duplicate/invalid bars or unqualified transition days rather than shorten the window. |
| Lock time | First tick at/after 04:00 NY using completed window bars; no need to wait for a closed 04:00-opening bar. Do not treat the final opening-range bar as a post-range signal. |
| Signal evaluation | Completed M5 bars only, one evaluation at new-bar arrival; executable current quote for entry. Skip/record gaps and stale signals rather than replaying missed setups on restart. |
| Breakout | Strict close above high for a short setup, below low for a long setup; opposite breakout replaces pending side. Include each relevant bar's extreme. |
| Re-entry | `RangeLow < close < RangeHigh`. Boundary closes do not enter; retain pending side and update excursion extreme. First interior close consumes attempt, including a locally rejected attempt. |
| Base stop | Breakout excursion extreme plus 10 points outward; validate against executable entry and broker tick grid. |
| Tightening | ATR(14), threshold **2.5 ATR**, resolving the supplied 2.0 discrepancy in favor of the prior repair proposal. Last 12 completed bars including signal; lowest eligible low for long / highest eligible high for short, plus outward 10-point buffer. This resolves the supplied nearest-high/nearest-low alternative explicitly. Tighten only if valid and closer; retain base when no valid tighter stop exists. Missing ATR/history rejects attempt. Not a hard ATR cap. |
| Risk/volume | 0.25% current equity; OrderCalcProfit loss, finite negative loss requirement, floor volume to broker step, respect min/max, reject below minimum, verify rounded planned loss <= budget. No fixed-lot fallback or minimum clamp. |
| Spread | Coherent current ask-minus-bid / directional stop distance <=15%; invalid quote or nonpositive distance rejects. |
| Price/order validation | Outward stop tick rounding followed by recomputed risk/target; validate SL/TP against appropriate executable opposite quote and broker stops level. Reject unsupported tick/volume/risk/margin facts. Synchronous symbol-supported filling; record actual retcodes/deals. |
| Target/management | 2R based on final rounded stop and entry quote, target tick rounding disclosed. Fixed SL/TP only; no partial, BE, trail or daily forced close. Realized fills/costs may differ from planned R. |
| Exposure | One own symbol/magic position or pending order at a time; reset pending breakout while occupied. |
| Daily cap | Three accepted entry requests per NY date; count DONE/PARTIAL/PLACED distinctly and reserve a slot for an accepted pending request; do not treat CTrade boolean alone as fill proof. |
| Day reset/cutoff | Reset setup/day counter on current NY date; block actual entry at/after 22:00 NY. Do not re-use a preceding-date signal after midnight. Continue managing existing SL/TP. |
| Safety | Tester-only, no optimization/forward execution. DRY_RUN=true retained; no chart/demo/live order execution. Legacy frozen EAs remain unchanged. |
| Inputs/identity | Validate all numeric/time inputs, pin rules/preset and distinct child magic (propose 114498505 subject to collision inventory); consistently use g_lastM5BarTime. Do not reuse a supplied version's identity after behavior changes. |
| Audit | Run/candidate IDs, complete signal/attempt terminal reasons, accepted vs filled counts, quotes/prices/volume/risk/margin, native deals and end liquidation. Use nontruncated file evidence or full agent logs; never reconstruct missing historical receipts. |
| End of test | Include and label tester-forced liquidation, all observed commission/swap and final equity. Do not drop an inconvenient terminal trade. |

## Decision C — dates, scope and comparison design

Recommended IS/DEVELOPMENT: **[2026-08-01 00:00, 2026-10-01 00:00) broker-server**, BTCUSD M5 on VTMarkets-Demo, Model=4, USD 10,000, local agent only, zero configured execution delay disclosed as an assumption. This population is already exposed through OR4H and the preserved three-arm Pivot comparison; it is reproducibility/diagnostic evidence, never fresh OOS. Do not broaden to the supplied January–November window merely to obtain trades. Missing historical environment authority remains a declared limit.

Recommended common requested leverage: **1:100**, contingent on owner disposition of the Pivot INIs' existing 1:500. Bind the changed tester configuration as a new environment/run identity; no claim that prior 1:500 economics carry over. Applied leverage/specs must be captured and compared, and effective crypto margin separately qualified. If 1:100 is rejected, stop and revise the sheet rather than substituting values.

Recommended design: unchanged strategy-native risk/settings: Pivot 0.5%, OR4H 0.5%, NY4H 0.25%. Report each independently; compare cash and risk-normalized outcomes with uncertainty, exposure, turnover and costs. Do not rank cash P/L as though risk matched. P1489 vs P1490 is an execution bundle; P1490 vs P1491 changes trigger and location together. Cross-family differences are descriptive, not one-rule causality. No threshold tuning, search or unseen-data rescue. Existing older P1485–P1488 excluded pending complete bindings.

Proposed prospective OOS reservation: **[2027-01-01 00:00, 2027-04-01 00:00) broker-server**, only after freeze before the first observation, exposure reconciliation and explicit separate owner approval. These dates are in the future at preparation time; availability and unseen status are NOT established. Do not inspect or acquire the reserved population under this sheet; if freeze occurs after its start, reservation is invalid and must be replaced prospectively by the owner. December 2026 is not silently assigned as fresh OOS given existing terminal/probe exposure. Existing sealed holdouts remain sealed. OOS launches proposed now: **zero**.

No economic promotion gate is invented here. Initial DEVELOPMENT purpose is diagnostic reproduction and capture validation, not a pass-to-OOS screen. Before any OOS activation, the owner must approve exact minimum sample, net-expectancy/PF/DD/statistical/friction/stability criteria and production verification binding. The previously supplied 100/40-trade, PF1.20 and 60% retention examples are not adopted automatically.

## Decision D — exact proposed budget and dry-run boundary

| Candidate | Dry-run diagnostic launches proposed | Performance launches now | Later separately approved performance cap | Retries |
|---|---:|---:|---:|---:|
| NY4H new agreed child | 1, after approved implementation/compile and clock evidence | 0 | 1 | 0 |
| P1489 limit control | 0 | 0 | 1 | 0 |
| P1490 artifact-dispositioned child | 0 | 0 | 1 | 0 |
| P1491 market recovery | 0 | 0 | 1 | 0 |
| OR4H unchanged | 0 | 0 | 1 | 0 |
| Older P1485–P1488 | 0 | 0 | 0 | 0 |

Recommended staged budget: first **one NY4H diagnostic dry-run**, never before owner sign-off and preflight. Reserve a later cap of **five performance launches total**, one per listed candidate; no retries or optimization, and no OOS. Reservations are not spendable allowances. Any failed launch counts; capture failure stops the batch and requires a new decision. Run the control first and stop on unexplained control drift. Keep separate deposits/run IDs; never attach all EAs to the account or co-run them under shared magic.

**Critical boundary:** with DRY_RUN=true, NY4H produces no trade-performance evidence. This directive explicitly preserves that setting. The later performance phase therefore remains BLOCKED until the owner explicitly authorizes tester simulation mode for NY4H (or a separately reviewed simulation harness) and approves frozen artifacts/budgets. Do not change the default or infer such authorization from approval of this draft. Existing Pivot/OR4H frozen implementations are not retrofitted with a new input; any new candidate design must preserve the directed dry-run default.

## Decision E — engineering deliverables before launch approval

After rule disposition: implement and offline-test NY4H, compile only with explicit approval, preserve compiler/include/source/binary/preset receipts; prepare isolated config identities; validate data/environment/clock and full evidence capture; implement a versioned run-bound native trade/equity importer and reconciliation for the SQLite catalog; obtain independent reviewer sign-off on the frozen artifacts. Existing catalog aggregates are not native-ingestion capability. No new historical fact is inferred from a present-day snapshot.

Owner response fields: A accept/edit; B accept all defaults or specify row edits; C dates/design/leverage accept/edit; D approve only the stated diagnostic proposal or revise (performance phase still separately gated); E permit approved implementation/compile preparation or defer. All fields remain UNANSWERED until the owner responds.

Current-turn completion: investigation and decision-sheet preparation COMPLETE; strategy readiness INCOMPLETE; UNVERIFIED. New compiles=0, new launches=0, orders=0, sealed holdout accessed=NO. Next action belongs to the owner: disposition A–E. Engineering can then execute only the approved scope.
