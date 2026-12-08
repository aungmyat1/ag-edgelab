"""BYBIT_BTCUSDT_PIVOT_EMA_RSI_LEGACY_M5_V1 — WP1 source/settings binding.

SCOPE (WP1 only)
----------------
This module binds *identity*: the exact reference source bytes, the exact
captured tester settings, the declared signal evaluation order, closed-bar
semantics, warmup, the semantic six-phase mapping, and the point/tick
conversion status. It contains no market data, no replay, no economics, no
optimization and no OOS access.

WHAT THIS MODULE DELIBERATELY DOES NOT DO
-----------------------------------------
It does not resolve the daily-pivot boundary, the MT5 ``_Point`` contract, or
the opportunity-unit definition. These are unresolved semantics that affect the
reported result on identical data, so they are declared BLOCKED here and
:func:`assert_replay_authorized` fails closed while they remain unresolved.
Guessing them would silently manufacture a strategy identity that no one
approved.

AUTHORITY
---------
The reference source and the captured settings live in the separate
preparation workspace (``bybit-scalping-lab``), which is NOT an EdgeLab
authority. This module therefore pins their *bytes* by sha256 and records the
preparation workspace's own pins verbatim, with distinct file/settings identities, rather
than adopting them as approved contracts.
"""

from __future__ import annotations

import configparser
import hashlib
from pathlib import Path
from enum import StrEnum
from typing import Callable
from typing import Mapping

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ag_edgelab.contracts.funnel import FunnelStage
from ag_edgelab.data.fingerprint import sha256_json
from ag_edgelab.optimization.funnel_optimizer import RuleCell, RuleState

# ---------------------------------------------------------------------------
# identity
# ---------------------------------------------------------------------------

STRATEGY_ID = "BYBIT_BTCUSDT_PIVOT_EMA_RSI_LEGACY_M5_V1"
STRATEGY_VERSION = "1.0.0-research"
STRATEGY_STATUS = "UNVERIFIED"
EDGE_VERIFIED = False
VERIFICATION_STAGE = "ADAPTER_CONTRACT_PREPARATION"

INSTRUMENT = "BTCUSDT"
VENUE = "BYBIT"
INSTRUMENT_TYPE = "USDT_LINEAR_PERPETUAL"

#: The owner selected the saved LEGACY M5 signal path with the unified gate
#: disabled. The unified gate is a *different* strategy and is not bound here.
SIGNAL_PATH = "LEGACY_M5"
UNIFIED_GATE_ENABLED = False

SIGNAL_TIMEFRAME = "M5"
TREND_TIMEFRAME = "H1"
PIVOT_TIMEFRAME = "D1"

# ---------------------------------------------------------------------------
# source pin
# ---------------------------------------------------------------------------

#: sha256 of the exact reference source bytes
#: (``PivotEmaRsiScalper_v143.mq5``, 59,908 bytes) as captured in the
#: preparation workspace. The bytes, not the version label, define identity.
SOURCE_REFERENCE_SHA256 = "85efb173b7889d672df1c4c40beae38dc28a1672a89e552a5ed7932176e81ce9"
SOURCE_REFERENCE_BYTES = 59908

#: The ``#property version`` string in the source header.
SOURCE_VERSION_LABEL = "1.43"

#: Version markers that appear in the source header comments. The header
#: documents v1.43b behaviour while the property label says 1.43. This is a
#: DECLARED discrepancy, not a resolved one: identity is the byte hash above.
SOURCE_HEADER_VERSION_MARKERS: tuple[str, ...] = ("1.41", "1.42", "1.43", "1.43b")

#: The preparation workspace's own pin for the same file. Recorded verbatim
#: for provenance; it agrees with the byte hash computed here.
PREPARATION_SOURCE_PIN_SHA256 = "85efb173b7889d672df1c4c40beae38dc28a1672a89e552a5ed7932176e81ce9"

# ---------------------------------------------------------------------------
# settings pin
# ---------------------------------------------------------------------------

#: sha256 of the captured tester ``.ini`` bytes (UTF-16LE with BOM, 6,166
#: bytes). This is the *file* identity of the captured configuration.
SETTINGS_REFERENCE_SHA256 = "8caf5c6ea82848c584f707014de2c11852efef8f2de0ccdad5b2508be4967952"
SETTINGS_REFERENCE_BYTES = 6166

#: The 55 captured tester inputs, verbatim as strings. Values are kept as
#: strings because that is what the tester file contains; converting them to
#: floats here would invent a numeric contract the source does not state.
SETTINGS: Mapping[str, str] = {
    "InpTimeframe": "0",
    "InpAutoEntry": "true",
    "InpUseUnifiedGate": "false",
    "InpTrendTf": "16385",
    "InpTrendEmaLen": "50",
    "InpRequire1HTrend": "true",
    "InpRequireH1Slope": "false",
    "InpRequirePivot": "true",
    "InpRequireEmaAlign": "true",
    "InpRequireRsiRange": "true",
    "InpRsiMinLong": "30.0",
    "InpRsiMaxLong": "70.0",
    "InpRsiMinShort": "30.0",
    "InpRsiMaxShort": "100.0",
    "InpRequireRsiDiv": "false",
    "InpEmaFast": "21",
    "InpEmaMid": "55",
    "InpEmaSlow": "100",
    "InpRsiPeriod": "14",
    "InpSwingLookback": "14",
    "InpMinSwingBars": "3",
    "InpMinSwingAtrMult": "0.5",
    "InpPivotTolPoints": "150.0",
    "InpPivotTolAtrMult": "0.5",
    "InpSlBufferPoints": "30.0",
    "InpMinRR": "1.5",
    "InpMinWickToBodyRatio": "2.0",
    "InpRequireCandleBodyDir": "true",
    "InpUseSweepWickConfirm": "false",
    "InpExecutionMode": "1",
    "InpCancelLimitAtRR": "1.0",
    "InpLimitRetracePct": "0.5",
    "InpRiskPct": "0.5",
    "InpMaxSpreadToSL": "15.0",
    "InpCheckMargin": "true",
    "InpMagicAuto": "20261206",
    "InpMagicManual": "20261207",
    "InpManageManualTrades": "true",
    "InpSlippagePoints": "10",
    "InpPartialTriggerRR": "1.0",
    "InpPartialClosePct": "50.0",
    "InpEnsureNetProfit": "true",
    "InpBeBufferPoints": "500.0",
    "InpAtrPeriod": "14",
    "InpTrailAtrMult": "2.0",
    "InpTrailStepPoints": "30.0",
    "InpMaxTpRR": "3.5",
    "InpUsePartial": "true",
    "InpUseBreakeven": "true",
    "InpUseTrail": "true",
    "InpBeTriggerRR": "1.0",
    "InpBeBufferAtrMult": "0.0",
    "InpMinSlAtrMult": "0.0",
    "InpTradeLongs": "true",
    "InpTradeShorts": "true",
}

EXPECTED_SETTINGS_COUNT = 55

#: Canonical hash of :data:`SETTINGS` under EdgeLab's single serializer
#: (``sha256_json``: sorted keys, compact separators, ASCII). Recomputed and
#: asserted at import so the constant cannot drift from the literal.
SETTINGS_CANONICAL_SHA256 = "561a795b0c72e80b733bd9125ea431aaeb45c85e6a7820a045a92d2eb9406417"

#: The preparation workspace records ``inputs_sha256`` in
#: ``config/baseline.json``. That value is the sha256 of the *file*
#: ``config/mt5_reference_inputs.json``, NOT of the settings object, so it
#: cannot be reproduced from the settings alone. Recorded verbatim as a
#: declared, unresolved provenance mismatch — never rewritten to match.
PREPARATION_SETTINGS_PIN_SHA256 = "f56a55a52852c6ee2cab1d61009403d41416ed8afadb41bb1e0468d3620b1316"
PREPARATION_SETTINGS_PIN_KIND = "FILE_BYTES_OF_config/mt5_reference_inputs.json"
PREPARATION_SETTINGS_PIN_STATUS = "DISTINCT_OBJECT_IDENTITIES"

#: Owner-selected values that define the bound strategy. A change to any of
#: these is a behaviour change and requires a new strategy identity.
OWNER_SELECTED_SETTINGS: Mapping[str, str] = {
    "InpUseUnifiedGate": "false",
    "InpTimeframe": "0",
    "InpTrendTf": "16385",
    "InpRequire1HTrend": "true",
    "InpExecutionMode": "1",
    "InpTradeLongs": "true",
    "InpTradeShorts": "true",
}

# ---------------------------------------------------------------------------
# closed-bar semantics and warmup
# ---------------------------------------------------------------------------

#: The source reads ``rates[1]`` / ``ema[1]`` / ``rsi[1]`` / ``atr[1]`` — i.e.
#: the last CLOSED bar, never the forming bar. H1 trend reads two closed H1
#: bars (``CopyRates(..., 1, 2, ...)``) so the optional slope filter is
#: computable. A replay must reproduce this shift, not "the current bar".
CLOSED_BAR_SEMANTICS: Mapping[str, str] = {
    "signal_bar_shift": "1",
    "trend_bars_read": "2",
    "trend_bar_shift": "1",
    "forming_bar_used": "false",
    "note": (
        "Signal indicators are evaluated on the last closed signal-timeframe "
        "bar (shift=1). The H1 trend reads two closed H1 bars. No rule may "
        "consume the still-forming bar."
    ),
}

#: Declared warmup requirement. The source requests ``InpSwingLookback + 5``
#: signal bars and 2 closed H1 bars; the slow EMA (100) and ATR (14) dominate.
#: Warmup bars are NOT evaluated candidates and must be excluded from every
#: funnel denominator.
WARMUP: Mapping[str, object] = {
    "signal_bars_requested": 19,
    "trend_bars_requested": 2,
    "slow_ema_period": 100,
    "atr_period": 14,
    "declared_minimum_signal_bars": 100,
    "declared_minimum_trend_bars": 50,
    "warmup_excluded_from_candidates": True,
    "note": (
        "The declared minimums cover the slowest indicator (EMA 100) and the "
        "H1 trend EMA (50). Warmup bars are consumed for indicator state only "
        "and are never counted as opportunities."
    ),
}

# ---------------------------------------------------------------------------
# semantic six-phase mapping
# ---------------------------------------------------------------------------


class SemanticPhase(StrEnum):
    """The documented canonical phases (ARCHITECTURE.md section 4)."""

    CONTEXT = "CONTEXT"
    LOCATION = "LOCATION"
    TRIGGER = "TRIGGER"
    RISK = "RISK"
    EXECUTION = "EXECUTION"
    OUTCOME = "OUTCOME"


class EvaluationPath(StrEnum):
    """Which legacy signal path reaches this node."""

    SHARED = "SHARED"
    SWEEP_PATH = "SWEEP_PATH"
    CONFLUENCE_PATH = "CONFLUENCE_PATH"


class MeasurementType(StrEnum):
    DECISION_OR_EXECUTION_EVENT = "DECISION_OR_EXECUTION_EVENT"
    TRADE_OUTCOME = "TRADE_OUTCOME"


class PhaseBinding(BaseModel):
    """One source function mapped to a semantic phase.

    ``code_stage`` is the *existing* :class:`FunnelStage` value used to carry
    this phase. It is ``None`` for OUTCOME, which is a separate outcome record
    rather than a filtering stage (the convention already used by
    ``campaigns/session_trade_v2/funnel_models.py``).
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    sequence: int = Field(ge=0)
    semantic_phase: SemanticPhase
    code_stage: FunnelStage | None
    node_id: str = Field(min_length=1)
    source_function: str = Field(min_length=1)
    evaluation_path: EvaluationPath
    measurement_type: MeasurementType

    @model_validator(mode="after")
    def outcome_is_not_a_filter_stage(self) -> "PhaseBinding":
        if self.semantic_phase is SemanticPhase.OUTCOME:
            if self.code_stage is not None:
                raise ValueError("OUTCOME is a separate outcome record, not a FunnelStage")
            if self.measurement_type is not MeasurementType.TRADE_OUTCOME:
                raise ValueError("OUTCOME must be measured as a TRADE_OUTCOME")
        else:
            if self.code_stage is None:
                raise ValueError(f"{self.semantic_phase} requires a code stage")
            if self.measurement_type is not MeasurementType.DECISION_OR_EXECUTION_EVENT:
                raise ValueError(f"{self.semantic_phase} is a decision/execution event")
        return self


#: Semantic display order only, NOT the legacy evaluation chronology. The sweep path is
#: attempted before the confluence path (``OnTick``), and inside the
#: confluence path the order is trend -> pivot -> EMA -> RSI -> confirmation.
#: ``sequence`` orders display categories only. SOURCE_BRANCH_CONTRACT and
#: route_legacy_signal describe function chronology separately; repeated
#: direction/path-local checks must not be inferred from this display list.
PHASE_BINDINGS: tuple[PhaseBinding, ...] = (
    PhaseBinding(
        sequence=0, semantic_phase=SemanticPhase.CONTEXT, code_stage=FunnelStage.CONTEXT,
        node_id="H1_TREND", source_function="Passes1HTrend",
        evaluation_path=EvaluationPath.SHARED,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=1, semantic_phase=SemanticPhase.LOCATION, code_stage=FunnelStage.LOCATION,
        node_id="DAILY_PIVOT", source_function="GetInteractedPivot",
        evaluation_path=EvaluationPath.CONFLUENCE_PATH,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=2, semantic_phase=SemanticPhase.TRIGGER, code_stage=FunnelStage.TRIGGER,
        node_id="EMA_ALIGNMENT", source_function="PassesEmaAlignment",
        evaluation_path=EvaluationPath.SHARED,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=3, semantic_phase=SemanticPhase.TRIGGER, code_stage=FunnelStage.TRIGGER,
        node_id="RSI_RANGE", source_function="PassesRsiRange",
        evaluation_path=EvaluationPath.SHARED,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=4, semantic_phase=SemanticPhase.TRIGGER, code_stage=FunnelStage.TRIGGER,
        node_id="SWEEP_REJECTION", source_function="CheckSweepConfirmationSignal",
        evaluation_path=EvaluationPath.SWEEP_PATH,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=5, semantic_phase=SemanticPhase.TRIGGER, code_stage=FunnelStage.TRIGGER,
        node_id="CONFLUENCE_CONFIRMATION", source_function="CheckConfluenceSignal",
        evaluation_path=EvaluationPath.CONFLUENCE_PATH,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=6, semantic_phase=SemanticPhase.RISK, code_stage=FunnelStage.GEOMETRY,
        node_id="STOP_GEOMETRY", source_function="EvaluateRiskAndSize:791-807",
        evaluation_path=EvaluationPath.SHARED,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=7, semantic_phase=SemanticPhase.RISK, code_stage=FunnelStage.EXECUTION,
        node_id="SPREAD_GATE", source_function="EvaluateRiskAndSize:810-821",
        evaluation_path=EvaluationPath.SHARED,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=8, semantic_phase=SemanticPhase.RISK, code_stage=FunnelStage.EXECUTION,
        node_id="QUANTITY_SIZING", source_function="EvaluateRiskAndSize:824-845",
        evaluation_path=EvaluationPath.SHARED,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=9, semantic_phase=SemanticPhase.RISK, code_stage=FunnelStage.EXECUTION,
        node_id="MARGIN_CHECK", source_function="EvaluateRiskAndSize:847-862",
        evaluation_path=EvaluationPath.SHARED,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=10, semantic_phase=SemanticPhase.EXECUTION, code_stage=FunnelStage.EXECUTION,
        node_id="LIMIT_PLACEMENT", source_function="ExecuteScalpOrder",
        evaluation_path=EvaluationPath.SHARED,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=11, semantic_phase=SemanticPhase.EXECUTION, code_stage=FunnelStage.EXECUTION,
        node_id="FILL_OR_CANCEL", source_function="ManagePendingLimits",
        evaluation_path=EvaluationPath.SHARED,
        measurement_type=MeasurementType.DECISION_OR_EXECUTION_EVENT,
    ),
    PhaseBinding(
        sequence=12, semantic_phase=SemanticPhase.OUTCOME, code_stage=None,
        node_id="PARTIAL_BE_TRAIL", source_function="ManageOpenPositions",
        evaluation_path=EvaluationPath.SHARED,
        measurement_type=MeasurementType.TRADE_OUTCOME,
    ),
)

#: The frozen enum is unchanged: stop geometry uses GEOMETRY; spread,
#: quantity and margin use EXECUTION with a separate RISK semantic label.
# Historical compatibility alias for the stop-geometry carrier only.
RISK_PHASE_CODE_STAGE = FunnelStage.GEOMETRY
RISK_CHECK_ORDER = ("STOP_GEOMETRY", "SPREAD_GATE", "QUANTITY_SIZING", "MARGIN_CHECK")

# Function-level chronology; phase sequence above is display classification.
# These are source observations, not an implemented signal evaluator.
SOURCE_BRANCH_CONTRACT = {
    "OnTick": ("ManagePendingLimits", "ManageOpenPositions", "auto/new-bar/no-position gate",
               "CheckSweepConfirmationSignal", "if sig == 0: CheckConfluenceSignal",
               "if sig != 0: ExecuteScalpOrder"),
    "SWEEP_PATH": ("data availability", "g_lastDivTime guard", "ComputeDailyPivots",
                   "LONG: enabled && H1 && EMA && RSI", "pivot loop / rejection",
                   "SHORT: enabled && H1 && EMA && RSI", "pivot loop / rejection"),
    "CONFLUENCE_PATH": ("rates availability", "g_lastDivTime guard", "indicator availability",
                        "ComputeDailyPivots", "LONG checklist: H1 -> pivot -> EMA -> RSI",
                        "confirmation", "SHORT checklist: H1 -> pivot -> EMA -> RSI",
                        "confirmation"),
    "signal_success": "set g_lastDivTime before execution; return immediately",
    "risk": RISK_CHECK_ORDER,
    "risk_entry_dependency": "ExecuteScalpOrder position/order guard, entry derivation, "
                             "ApplySlAtrFloor (disabled at 0), limit stop-side check",
    "margin_failure_behavior": "OrderCalcMargin failure does not reject in the legacy source",
}


def risk_diagnostics(observe: Callable[[str], RuleCell], *, reached: bool,
                     check_margin: bool = True) -> tuple[RuleCell, ...]:
    """Record supplied check observations in source order; perform no calculations.

    Callbacks retain sizing subfailure reasons and margin calculation failures.
    A failed margin calculation must be NOT_EVALUABLE/MARGIN_CALC_UNAVAILABLE,
    not a fabricated PASS or a silently changed legacy rejection policy.
    """
    cells = []
    active = reached
    for node in RISK_CHECK_ORDER:
        if not active:
            cell = RuleCell(node, RuleState.NOT_EVALUABLE, "UNREACHED")
        elif node == "MARGIN_CHECK" and not check_margin:
            cell = RuleCell(node, RuleState.NOT_EVALUABLE, "DISABLED")
        else:
            cell = observe(node)
            if cell.rule_id != node:
                raise BindingError("risk observation rule identity differs")
            if cell.state not in (RuleState.PASS, RuleState.FAIL, RuleState.NOT_EVALUABLE):
                raise BindingError("invalid risk observation state")
            if cell.state is RuleState.NOT_EVALUABLE and not (
                node == "MARGIN_CHECK" and cell.reason_code == "MARGIN_CALC_UNAVAILABLE"
            ):
                raise BindingError("reached risk check needs PASS/FAIL or explicit margin unavailability")
            active = cell.state is RuleState.PASS
        cells.append(cell)
    return tuple(cells)


class BranchObservation(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")
    sequence: int
    path: EvaluationPath
    state: str
    signal: int | None = None
    direction: str | None = None
    reason: str


class LegacyRoute(BaseModel):
    """One caller-owned opportunity, including both attempted paths.

    EventTable assumes AND/all-rules-pass implies an actual trade. These OR
    branch observations cannot be put in that table without changing authority.
    RuleCell is reused for risk; EventRow/EventTable are deliberately unchanged.
    """
    model_config = ConfigDict(frozen=True, extra="forbid")
    opportunity_id: str
    events: tuple[BranchObservation, ...]
    signal: int
    selected_path: EvaluationPath | None
    last_signal_bar: str | None


def route_legacy_signal(opportunity_id: str, bar_id: str,
                        sweep: Callable[[], int], confluence: Callable[[], int], *,
                        eligible: bool = True, last_signal_bar: str | None = None) -> LegacyRoute:
    """Route supplied signal callbacks; not MQL5 signal detection or a replay.

    Caller owns bar/opportunity identity and pre-entry eligibility. Duplicate
    guard models source suppression after data is available. No engine, data
    access, order action or persistent/global state is added.
    """
    if not opportunity_id or not bar_id:
        raise BindingError("explicit opportunity and bar identities required")
    events = []
    signal = 0
    selected = None
    for sequence, (path, callback) in enumerate((
        (EvaluationPath.SWEEP_PATH, sweep), (EvaluationPath.CONFLUENCE_PATH, confluence)
    )):
        value = None
        if not eligible:
            state, reason = "UNREACHED", "ONTICK_ENTRY_GATE"
        elif signal:
            state, reason = "UNREACHED", "SWEEP_SIGNAL_SHORT_CIRCUIT"
        elif last_signal_bar == bar_id:
            state, reason = "SUPPRESSED", "DUPLICATE_SIGNAL_BAR"
        else:
            value = callback()
            if type(value) is not int or value not in (-1, 0, 1):
                raise BindingError("signal callback must return -1, 0 or 1")
            signal = value
            state = "REACHED_SIGNAL" if value else "REACHED_NO_SIGNAL"
            reason = "SIGNAL" if value else "NO_SIGNAL_FALLBACK" if sequence == 0 else "NO_SIGNAL_REJECT"
            if signal:
                selected = path
        events.append(BranchObservation(sequence=sequence, path=path, state=state,
                                        signal=value, direction=("LONG" if value == 1 else
                                                                  "SHORT" if value == -1 else None),
                                        reason=reason))
    return LegacyRoute(opportunity_id=opportunity_id, events=tuple(events), signal=signal,
                       selected_path=selected, last_signal_bar=bar_id if signal else last_signal_bar)

#: Canonical order of the filtering/execution stages, used to validate that the
#: declared mapping does not reorder the funnel.
CANONICAL_CODE_STAGE_ORDER: tuple[FunnelStage, ...] = (
    FunnelStage.CONTEXT,
    FunnelStage.LOCATION,
    FunnelStage.TRIGGER,
    FunnelStage.GEOMETRY,
    FunnelStage.EXECUTION,
)

# ---------------------------------------------------------------------------
# blocked decisions
# ---------------------------------------------------------------------------


class BlockedDecision(BaseModel):
    """An unresolved dependency; proposal text does not confer owner authority."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    decision_id: str = Field(min_length=1)
    status: str = Field(min_length=1)
    question: str = Field(min_length=1)
    blocks: tuple[str, ...]
    proposal: str = Field(min_length=1)


BLOCKED_DECISIONS: tuple[BlockedDecision, ...] = (
    BlockedDecision(
        decision_id="DAILY_PIVOT_BOUNDARY",
        status="BLOCKED_UNRESOLVED",
        question=(
            "Does the daily pivot use the MT5 broker D1 bar, or a UTC-day D1 bar "
            "derived from Bybit data?"
        ),
        blocks=("LOCATION", "strategy_identity_finalization", "replay"),
        proposal=(
            "docs/governance/rulings/PROPOSED_C7_DAILY_PIVOT_BOUNDARY.md — "
            "declare a UTC-day Bybit adaptation as a NEW versioned identity, "
            "never as MT5 parity."
        ),
    ),
    BlockedDecision(
        decision_id="MT5_POINT_CONTRACT",
        status="BLOCKED_UNPROVEN",
        question=(
            "What is the original tester symbol's ``_Point`` for BTCUSD? The "
            "captured ini records Symbol=BTCUSD but no Digits/Point."
        ),
        blocks=("RISK", "stop_geometry", "point_to_price_conversion"),
        proposal=(
            "docs/governance/rulings/PROPOSED_C8_MT5_POINT_CONTRACT.md — supply "
            "the tester symbol specification, or accept UNPROVEN status and "
            "preserve source monetary distances without tick substitution."
        ),
    ),
    BlockedDecision(
        decision_id="OPPORTUNITY_UNIT",
        status="BLOCKED_UNRESOLVED",
        question=(
            "Is one opportunity one closed M5 bar, or one emitted signal? The "
            "choice sets every funnel denominator."
        ),
        blocks=("candidate_generation", "funnel_denominator", "replay"),
        proposal=(
            "docs/governance/rulings/PROPOSED_C3_FUNNEL_EVENT_IDENTITY.md — "
            "one opportunity per closed M5 bar with explicit suppression "
            "records, so suppressed candidates cannot disappear."
        ),
    ),
    BlockedDecision(
        decision_id="CRYPTO_PRICE_DECIMALS",
        status="BLOCKED_UNRESOLVED",
        question=(
            "``data/authority/schema.py`` declares no BTCUSDT price precision, "
            "so ``CanonicalBar`` refuses the symbol."
        ),
        blocks=("data_acquisition", "canonical_dataset_hash"),
        proposal=(
            "docs/governance/rulings/PROPOSED_C4_CRYPTO_PRICE_DECIMALS.md — "
            "extend PRICE_DECIMALS with BTCUSDT=1 (tick 0.1) or add a separate "
            "crypto schema module."
        ),
    ),
    BlockedDecision(
        decision_id="CRYPTO_SESSION_CONTRACT",
        status="BLOCKED_UNRESOLVED",
        question=(
            "Crypto trades 24/7, but every declared session contract in "
            "``data/authority/session.py`` is a 24x5 FX/metals week."
        ),
        blocks=("gap_inventory", "coverage_pct", "data_quality_verdict"),
        proposal=(
            "docs/governance/rulings/PROPOSED_C13_CRYPTO_SESSION_CONTRACT.md — "
            "declare a 24/7 contract so gaps are measured against the right grid."
        ),
    ),
    BlockedDecision(
        decision_id="FUNNEL_DEFINITION_AUTHORITY",
        status="BLOCKED_UNRESOLVED",
        question=(
            "Two different classes are both named ``FunnelDefinition`` "
            "(contracts/definition.py stages vs contracts/branching.py nodes)."
        ),
        blocks=("WP3_funnel_instrumentation",),
        proposal=(
            "docs/governance/rulings/PROPOSED_C2_FUNNEL_DEFINITION_AUTHORITY.md — "
            "select the strategy-graph authority; leave the other frozen."
        ),
    ),
    BlockedDecision(
        decision_id="FUNNEL_EVENT_IDENTITY",
        status="BLOCKED_UNRESOLVED",
        question=(
            "``FunnelEvent`` carries no ``run_id``/``candidate_id``/"
            "``sequence_no``, so per-candidate funnel accounting is impossible."
        ),
        blocks=("WP3_candidate_accounting",),
        proposal=(
            "docs/governance/rulings/PROPOSED_C3_FUNNEL_EVENT_IDENTITY.md — add "
            "a new event contract or reuse ``optimization.EventRow``."
        ),
    ),
    BlockedDecision(
        decision_id="CRYPTO_FRICTION_AUTHORITY",
        status="BLOCKED_MISSING",
        question=(
            "No repository-level crypto fee/spread/slippage authority exists, so "
            "no net economic claim is derivable."
        ),
        blocks=("WP4_economics", "WP5_economic_diagnostics"),
        proposal=(
            "Report ECONOMIC_METRICS=NOT_ESTIMABLE. Never substitute zero. "
            "Requires its own preregistered authority per "
            "config/governance/friction_authority_gap.json."
        ),
    ),

)

# ---------------------------------------------------------------------------
# validation
# ---------------------------------------------------------------------------


class BindingError(RuntimeError):
    """The declared binding is internally inconsistent."""


class BindingBlockedError(RuntimeError):
    """An operation lacks authorization or its required dependencies."""


def settings_canonical_sha256() -> str:
    """Canonical hash of the bound settings under EdgeLab's serializer."""
    return sha256_json(dict(SETTINGS))


def parse_tester_settings(raw: bytes, *, encoding: str | None = None) -> dict[str, str]:
    """Read saved values, not optimization ranges; reject ambiguous INI inputs.

    BOM UTF-16 and UTF-8 are detected; BOM-less UTF-16 needs an explicit
    encoding. No locale guessing, replacement decoding or duplicate merging.
    """
    if encoding is None:
        encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    parser = configparser.ConfigParser(interpolation=None, strict=True)
    parser.optionxform = str
    try:
        text = raw.decode(encoding, errors="strict")
        if "\x00" in text:
            raise ValueError("BOM-less UTF-16 requires explicit encoding")
        parser.read_string(text)
        if parser.defaults():
            raise ValueError("DEFAULT inheritance is not a captured tester input")
        if "TesterInputs" not in parser:
            raise ValueError("missing TesterInputs section")
        settings = {key: value.split("||", 1)[0].strip()
                    for key, value in parser["TesterInputs"].items()}
        if any(not key.startswith("Inp") or not value for key, value in settings.items()):
            raise ValueError("invalid tester input")
        return settings
    except (UnicodeError, LookupError, ValueError, configparser.Error) as exc:
        raise BindingError(f"invalid tester configuration: {exc}") from exc


def _reference_bytes(reference: str | Path | bytes | None, label: str) -> bytes:
    if isinstance(reference, bytes):
        return reference
    if reference is None:
        raise BindingError(f"missing {label} reference; supply explicit path or bytes")
    try:
        return Path(reference).read_bytes()
    except OSError as exc:
        raise BindingError(f"missing/unreadable {label} reference") from exc


def validate_source_pin(source: str | Path | bytes | None = None,
                        tester: str | Path | bytes | None = None, *,
                        tester_encoding: str | None = None,
                        preparation_inputs: str | Path | bytes | None = None) -> dict:
    """Validate actual evidence against historical pins, with no implicit paths.

    Optional preparation JSON validates its own file identity separately.
    Paths and encodings are transport details, excluded from portable identity.
    """
    declarations = describe_reference_pins()
    validate_settings()
    source_raw = _reference_bytes(source, "source")
    tester_raw = _reference_bytes(tester, "tester")
    for label, raw, digest, size in (
        ("source", source_raw, SOURCE_REFERENCE_SHA256, SOURCE_REFERENCE_BYTES),
        ("tester", tester_raw, SETTINGS_REFERENCE_SHA256, SETTINGS_REFERENCE_BYTES),
    ):
        if hashlib.sha256(raw).hexdigest() != digest or len(raw) != size:
            raise BindingError(f"{label} file bytes fail declared hash/length")
    parsed = parse_tester_settings(tester_raw, encoding=tester_encoding)
    if parsed != dict(SETTINGS):
        missing = sorted(set(SETTINGS) - parsed.keys())
        extra = sorted(parsed.keys() - set(SETTINGS))
        changed = sorted(k for k in parsed.keys() & SETTINGS.keys() if parsed[k] != SETTINGS[k])
        raise BindingError(f"tester settings differ: missing={missing}, extra={extra}, changed={changed}")
    result = {
        **declarations,
        "references_validated": True,
        "source_file_sha256": hashlib.sha256(source_raw).hexdigest(),
        "tester_file_sha256": hashlib.sha256(tester_raw).hexdigest(),
        "canonical_settings_sha256": sha256_json(parsed),
        "settings_compared": len(parsed),
    }
    if preparation_inputs is not None:
        raw = _reference_bytes(preparation_inputs, "preparation inputs")
        digest = hashlib.sha256(raw).hexdigest()
        if digest != PREPARATION_SETTINGS_PIN_SHA256:
            raise BindingError("preparation inputs file bytes fail declared hash")
        result["preparation_inputs_file_sha256"] = digest
    result["portable_reference_identity"] = sha256_json({
        "source_file_sha256": result["source_file_sha256"],
        "tester_file_sha256": result["tester_file_sha256"],
        "canonical_settings_sha256": result["canonical_settings_sha256"],
    })
    return result


def validate_settings() -> dict:
    """Fail closed unless the settings literal matches its recorded identity."""
    if len(SETTINGS) != EXPECTED_SETTINGS_COUNT:
        raise BindingError(
            f"expected {EXPECTED_SETTINGS_COUNT} captured inputs, got {len(SETTINGS)}")
    actual = settings_canonical_sha256()
    if actual != SETTINGS_CANONICAL_SHA256:
        raise BindingError(
            f"settings canonical hash drift: expected {SETTINGS_CANONICAL_SHA256}, "
            f"got {actual}; the bound settings no longer match the captured tester file")
    for key, expected in OWNER_SELECTED_SETTINGS.items():
        if SETTINGS.get(key) != expected:
            raise BindingError(
                f"owner-selected setting {key} is {SETTINGS.get(key)!r}, expected {expected!r}")
    if SETTINGS["InpUseUnifiedGate"] != "false":
        raise BindingError("the bound strategy is the LEGACY path; the unified gate must be disabled")
    return {
        "settings_count": len(SETTINGS),
        "settings_canonical_sha256": actual,
        "settings_reference_sha256": SETTINGS_REFERENCE_SHA256,
        "owner_selected_verified": sorted(OWNER_SELECTED_SETTINGS),
    }


def describe_reference_pins() -> dict:
    """Describe declared pins only; this is not actual evidence validation."""
    for name, digest in (
        ("SOURCE_REFERENCE_SHA256", SOURCE_REFERENCE_SHA256),
        ("SETTINGS_REFERENCE_SHA256", SETTINGS_REFERENCE_SHA256),
        ("PREPARATION_SOURCE_PIN_SHA256", PREPARATION_SOURCE_PIN_SHA256),
    ):
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise BindingError(f"{name} is not a lowercase sha256: {digest!r}")
    if PREPARATION_SOURCE_PIN_SHA256 != SOURCE_REFERENCE_SHA256:
        raise BindingError(
            "the preparation workspace's source pin disagrees with the byte hash "
            "computed here; identity cannot be established")
    return {
        "source_reference_sha256": SOURCE_REFERENCE_SHA256,
        "source_reference_bytes": SOURCE_REFERENCE_BYTES,
        "source_version_label": SOURCE_VERSION_LABEL,
        "source_header_version_markers": list(SOURCE_HEADER_VERSION_MARKERS),
        "version_label_discrepancy": "DECLARED_NOT_RESOLVED",
        "settings_reference_sha256": SETTINGS_REFERENCE_SHA256,
        "preparation_settings_pin_sha256": PREPARATION_SETTINGS_PIN_SHA256,
        "preparation_settings_pin_kind": PREPARATION_SETTINGS_PIN_KIND,
        "preparation_settings_pin_status": PREPARATION_SETTINGS_PIN_STATUS,
    }


def validate_phase_bindings() -> dict:
    """Fail closed unless the semantic mapping is complete and ordered."""
    sequences = [binding.sequence for binding in PHASE_BINDINGS]
    if sequences != list(range(len(PHASE_BINDINGS))):
        raise BindingError("phase binding sequences must be contiguous from 0")
    node_ids = [binding.node_id for binding in PHASE_BINDINGS]
    if len(node_ids) != len(set(node_ids)):
        raise BindingError("phase binding node ids must be unique")
    phases = {binding.semantic_phase for binding in PHASE_BINDINGS}
    missing = set(SemanticPhase) - phases
    if missing:
        raise BindingError(f"semantic phases not mapped: {sorted(p.value for p in missing)}")

    risk = [b for b in PHASE_BINDINGS if b.semantic_phase is SemanticPhase.RISK]
    if [b.node_id for b in risk] != list(RISK_CHECK_ORDER):
        raise BindingError("risk decisions must be individually mapped in source order")

    order_index = {stage: index for index, stage in enumerate(CANONICAL_CODE_STAGE_ORDER)}
    seen: list[int] = []
    for binding in PHASE_BINDINGS:
        if binding.code_stage is None:
            continue
        seen.append(order_index[binding.code_stage])
    if seen != sorted(seen):
        raise BindingError("code stages must follow the canonical funnel order")

    return {
        "binding_count": len(PHASE_BINDINGS),
        "semantic_phases": [phase.value for phase in SemanticPhase],
        "risk_phase_code_stage": RISK_PHASE_CODE_STAGE.value,
        "risk_code_stages_by_node": {b.node_id: b.code_stage.value for b in risk},
        "outcome_is_separate_record": True,
        "node_ids": list(node_ids),
    }


def validate_binding() -> dict:
    """Validate declarations only; actual references require validate_source_pin.

    The corrected binding digest identifies instrumentation revision 2, not a
    new strategy parameter set. Historical manifest digest remains preserved.
    """
    report = {
        "instrumentation_revision": 2,
        "strategy_id": STRATEGY_ID,
        "strategy_version": STRATEGY_VERSION,
        "strategy_status": STRATEGY_STATUS,
        "edge_status": STRATEGY_STATUS,
        "verification_stage": VERIFICATION_STAGE,
        "edge_verified": EDGE_VERIFIED,
        "instrument": INSTRUMENT,
        "venue": VENUE,
        "instrument_type": INSTRUMENT_TYPE,
        "signal_path": SIGNAL_PATH,
        "unified_gate_enabled": UNIFIED_GATE_ENABLED,
        "signal_timeframe": SIGNAL_TIMEFRAME,
        "trend_timeframe": TREND_TIMEFRAME,
        "pivot_timeframe": PIVOT_TIMEFRAME,
        "closed_bar_semantics": dict(CLOSED_BAR_SEMANTICS),
        "warmup": dict(WARMUP),
        "settings": validate_settings(),
        "source": describe_reference_pins(),
        "reference_validation": "NOT_RUN_EXPLICIT_REFERENCES_REQUIRED",
        "phases": validate_phase_bindings(),
        "chronology": SOURCE_BRANCH_CONTRACT,
        "readiness": operation_readiness(),
        "blocked_decisions": [
            {"decision_id": item.decision_id, "status": item.status, "blocks": list(item.blocks)}
            for item in BLOCKED_DECISIONS
        ],
        "replay_authorized": False,
    }
    report["binding_sha256"] = sha256_json(report)
    return report


def operation_readiness(*, references_validated: bool = False) -> dict:
    """Capability-specific dependency inventory, never execution authorization."""
    return {
        "contract_instrumentation": {"status": "AVAILABLE", "blockers": []},
        "dependent_replay": {"status": "NOT_AUTHORIZED", "blockers": [
            "MT5_POINT_CONTRACT", "DAILY_PIVOT_BOUNDARY", "CRYPTO_SESSION_CONTRACT",
            "candidate_population_contract", "data_admission_and_separate_run_authorization"]},
        "qualified_economic_claims": {"status": "NOT_ESTIMABLE", "blockers": [
            "CRYPTO_FRICTION_AUTHORITY"]},
        "historical_parity_claims": {"status": "NOT_ESTABLISHED", "blockers":
            ([] if references_validated else ["explicit_historical_references_required"]) +
            ["historical_Point_Digits_and_session_evidence", "signal_evaluator_not_implemented"]},
        "reproducibility": {"status": "CHECK_REQUIRED", "concerns": [
            "raw_reference_EOL_bytes", "platform_sensitive_frozen_evidence_EOL"]},
        "implementation_choices": ["reuse_existing_funnel_interfaces",
                                   "price_precision_schema_extension",
                                   "portable_reference_paths"],
        "proposed_owner_adaptation": "UTC_daily_pivots_require_new_versioned_identity",
    }


def unresolved_blockers() -> tuple[str, ...]:
    """Unresolved dependencies across capabilities; not all block replay."""
    return tuple(item.decision_id for item in BLOCKED_DECISIONS)


def assert_replay_authorized() -> None:
    """Fail closed. WP1 binds identity; it does not authorize a replay.

    A replay needs the pivot boundary, the point contract and the opportunity
    unit resolved, because each changes the reported result on identical data.
    """
    blockers = operation_readiness()["dependent_replay"]["blockers"]
    raise BindingBlockedError(
        "replay is not authorized in WP1; unresolved dependencies: "
        f"{blockers}. See docs/governance/rulings/PROPOSED_*.md. Do not guess them."
    )


__all__ = [
    "BLOCKED_DECISIONS",
    "BindingBlockedError",
    "BindingError",
    "CANONICAL_CODE_STAGE_ORDER",
    "CLOSED_BAR_SEMANTICS",
    "EDGE_VERIFIED",
    "EXPECTED_SETTINGS_COUNT",
    "EvaluationPath",
    "INSTRUMENT",
    "INSTRUMENT_TYPE",
    "MeasurementType",
    "OWNER_SELECTED_SETTINGS",
    "PHASE_BINDINGS",
    "PREPARATION_SETTINGS_PIN_SHA256",
    "PREPARATION_SETTINGS_PIN_STATUS",
    "PREPARATION_SOURCE_PIN_SHA256",
    "PhaseBinding",
    "RISK_PHASE_CODE_STAGE",
    "SETTINGS",
    "SETTINGS_CANONICAL_SHA256",
    "SETTINGS_REFERENCE_SHA256",
    "SIGNAL_PATH",
    "SIGNAL_TIMEFRAME",
    "SOURCE_HEADER_VERSION_MARKERS",
    "SOURCE_REFERENCE_SHA256",
    "SOURCE_VERSION_LABEL",
    "STRATEGY_ID",
    "STRATEGY_STATUS",
    "STRATEGY_VERSION",
    "SemanticPhase",
    "TREND_TIMEFRAME",
    "UNIFIED_GATE_ENABLED",
    "VENUE",
    "VERIFICATION_STAGE",
    "WARMUP",
    "assert_replay_authorized",
    "settings_canonical_sha256",
    "unresolved_blockers",
    "validate_binding",
    "validate_phase_bindings",
    "validate_settings",
    "validate_source_pin",
    "describe_reference_pins",
    "parse_tester_settings",
    "operation_readiness",
    "risk_diagnostics",
    "route_legacy_signal",
    "RISK_CHECK_ORDER",
    "SOURCE_BRANCH_CONTRACT",
    "LegacyRoute",
    "BranchObservation",
]
