"""M0 MT5 export contract and in-memory mapping proof; synthetic evidence only.

No MQL writer, historical loader, replay, cost estimator or execution interface.
Source observations retain global chronology independently of display phases.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, AfterValidator, model_validator

from ag_edgelab.contracts.branching import FunnelEvent, FunnelRunResult
from ag_edgelab.contracts.funnel import FunnelStage, FunnelStageResult, RuleResult
from ag_edgelab.contracts.intent import Side
from ag_edgelab.contracts.trade import ExecutionResult, ExecutionStatus
from ag_edgelab.data.fingerprint import canonical_json, sha256_json
from ag_edgelab.ledger.candidate import CandidateRecord
from ag_edgelab.strategies import btcusdt_legacy_m5_binding as WP1

SCHEMA_ID = "MT5_FUNNEL_EXPORT_V1"
OBSERVATION_VERSION = "WP1_MT5_OBSERVATION_V1"
SHA = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
ID = Annotated[str, Field(min_length=1)]
Number = Annotated[float, Field(allow_inf_nan=False)]
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
State = Literal["PASS", "FAIL", "NOT_EVALUABLE", "DISABLED", "SUPPRESSED", "UNREACHED"]
Terminal = Literal["REJECTED", "SUPPRESSED", "NO_FILL", "OPEN_AT_END", "CLOSED"]
Path = WP1.EvaluationPath


def strict_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() != timedelta(0) or value.microsecond % 1000:
        raise ValueError("explicit UTC with millisecond precision required; no timezone guessing")
    return value


UTC = Annotated[datetime, AfterValidator(strict_utc)]


class Record(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", revalidate_instances="always")


class ClockSegment(Record):
    segment_id: ID
    source_start_ms: int = Field(ge=0, strict=True)
    source_end_ms: int = Field(gt=0, strict=True)
    utc_offset_seconds: int = Field(ge=-86400, le=86400, strict=True)
    evidence_sha256: SHA

    @model_validator(mode="after")
    def ordered(self):
        if self.source_start_ms >= self.source_end_ms:
            raise ValueError("empty clock proof segment")
        return self


class ClockProof(Record):
    policy_id: ID
    proof_sha256: SHA
    proof_kind: Literal["SYNTHETIC_FIXTURE", "BROKER_HISTORICAL_EVIDENCE"]
    source_encoding: Literal["MT5_BROKER_CIVIL_EPOCH_MILLISECONDS"]
    segments: tuple[ClockSegment, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def unique(self):
        if len({s.segment_id for s in self.segments}) != len(self.segments):
            raise ValueError("duplicate clock segment identity")
        return self


class Stamp(Record):
    source_time_ms: int = Field(ge=0, strict=True)
    clock_segment_id: ID
    utc: UTC

    def validate_proof(self, proof: ClockProof):
        segment = next((s for s in proof.segments if s.segment_id == self.clock_segment_id), None)
        if segment is None or not segment.source_start_ms <= self.source_time_ms < segment.source_end_ms:
            raise ValueError("timestamp outside referenced clock proof segment")
        delta = self.utc - datetime(1970, 1, 1, tzinfo=timezone.utc)
        utc_ms = delta.days * 86400000 + delta.seconds * 1000 + delta.microseconds // 1000
        if utc_ms != self.source_time_ms - segment.utc_offset_seconds * 1000:
            raise ValueError("broker timestamp and UTC conversion disagree")


def observation_catalog() -> dict[str, dict]:
    catalog = {b.node_id: {"semantic_phase": b.semantic_phase.value,
               "code_stage": b.code_stage.value if b.code_stage else None,
               "source_function": b.source_function, "wp1_node_id": b.node_id,
               "display_sequence": b.sequence} for b in WP1.PHASE_BINDINGS}
    # Additional observation sites refine the existing binding, not strategy rules.
    for node, parent, function in (
        ("ENTRY_GATE", "H1_TREND", "OnTick:1464 auto/new-bar/open-position short circuit"),
        ("PIVOT_CLOSE_GATE", "DAILY_PIVOT", "PassesVideoRuleChecklist:364 PassesPivotGate"),
        ("SWEEP_CANDLE", "SWEEP_REJECTION", "IsSweepRejectionCandle:508/529 pivot loop"),
        ("CONFLUENCE_CANDLE", "CONFLUENCE_CONFIRMATION", "CheckConfluenceSignal:587-623/643-679 confirmed"),
        ("SL_ATR_FLOOR", "STOP_GEOMETRY", "ApplySlAtrFloor:457-473; disabled when InpMinSlAtrMult<=0"),
    ):
        catalog[node] = {**catalog[parent], "source_function": function, "wp1_node_id": parent}
    for node, value in catalog.items():
        value["rule_version"] = OBSERVATION_VERSION
        value["rule_sha256"] = sha256_json({"observation_id": node, **value,
            "source_sha256": WP1.SOURCE_REFERENCE_SHA256,
            "settings_sha256": WP1.SETTINGS_CANONICAL_SHA256})
    return catalog


def logical_event_id(run_id: str, candidate_id: str, sequence_no: int) -> str:
    return sha256_json({"run_id": run_id, "candidate_id": candidate_id, "sequence_no": sequence_no})


class Manifest(Record):
    schema_id: Literal["MT5_FUNNEL_EXPORT_V1"]
    evidence_kind: Literal["SYNTHETIC", "MT5_TESTER_EXPORT"]
    run_id: ID
    strategy_id: Literal[WP1.STRATEGY_ID]
    strategy_version: Literal[WP1.STRATEGY_VERSION]
    strategy_binding_sha256: SHA
    funnel_sha256: SHA
    source_sha256: SHA
    instrumented_source_sha256: SHA
    compiled_ea_sha256: SHA
    compiler_build: int = Field(gt=0, strict=True)
    tester_build: int = Field(gt=0, strict=True)
    tester_mode_code: int = Field(ge=0, strict=True)
    tester_mode_label: ID  # exact exported caption; never inferred fidelity
    tester_configuration_sha256: SHA  # exact captured INI bytes
    settings_sha256: SHA  # canonical parsed 55 settings, distinct from INI
    history_sha256: SHA
    symbol_spec_sha256: SHA
    initial_state_sha256: SHA
    initial_positions_and_orders_empty: Literal[True]
    quantity_unit: Literal["MT5_LOTS"]
    cost_convention: Literal["MT5_SIGNED_CASHFLOW"]
    venue: Literal["MT5_TESTER_BROKER_SPECIFIC"]
    broker_server_label: ID
    symbol: Literal["BTCUSD"]
    tester_period: Literal["M5"]
    trend_timeframe: Literal["H1"]
    signal_bar_shift: Literal[1]
    unified_gate_enabled: Literal[False]
    dataset_role: Literal["DEVELOPMENT"]
    partition_reference: ID
    population_policy_id: ID
    population_contract_sha256: SHA
    registered_candidate_ids: tuple[ID, ...]
    registered_candidate_ids_sha256: SHA
    observation_catalog_sha256: SHA
    clock: ClockProof

    @model_validator(mode="after")
    def binding(self):
        pins = {"source_sha256": WP1.SOURCE_REFERENCE_SHA256,
                "tester_configuration_sha256": WP1.SETTINGS_REFERENCE_SHA256,
                "settings_sha256": WP1.SETTINGS_CANONICAL_SHA256,
                "strategy_binding_sha256": WP1.validate_binding()["binding_sha256"],
                "observation_catalog_sha256": sha256_json(observation_catalog())}
        for name, expected in pins.items():
            if getattr(self, name) != expected:
                raise ValueError(f"manifest {name} differs from current WP1 binding")
        if len(set(self.registered_candidate_ids)) != len(self.registered_candidate_ids):
            raise ValueError("duplicate registered candidate identity")
        if sha256_json(self.registered_candidate_ids) != self.registered_candidate_ids_sha256:
            raise ValueError("registered candidate inventory hash mismatch")
        return self


class Candidate(Record):
    run_id: ID
    candidate_id: ID
    symbol: ID
    registration_sequence_no: int = Field(ge=1, strict=True)
    terminal_sequence_no: int = Field(ge=1, strict=True)
    decision_time: Stamp
    signal_bar_open: Stamp
    terminal_time: Stamp
    entry_gate_passed: bool
    duplicate_signal_suppressed: bool
    selected_branch: Path | None
    direction: Side | None
    terminal_status: Terminal
    terminal_reason: ID


class Event(Record):
    run_id: ID
    candidate_id: ID
    event_id: SHA
    sequence_no: int = Field(ge=1, strict=True)
    time: Stamp
    kind: Literal["RULE_DECISION", "BRANCH_RESULT", "CONTROL_GATE", "MANAGEMENT"]
    branch_id: Path
    direction: Side | None
    rule_id: ID
    rule_version: Literal[OBSERVATION_VERSION]
    rule_sha256: SHA
    semantic_phase: WP1.SemanticPhase
    state: State
    reason_code: ID
    features: dict[str, JsonValue]
    feature_asof_utc: UTC | None = None
    signal: Literal[-1, 0, 1] | None = None
    trade_id: ID | None = None
    order_id: ID | None = None
    related_deal_ids: tuple[ID, ...] = ()

    @model_validator(mode="after")
    def observation(self):
        definition = observation_catalog().get(self.rule_id)
        if definition is None or self.rule_sha256 != definition["rule_sha256"] or self.semantic_phase != definition["semantic_phase"]:
            raise ValueError("unknown or inconsistent source observation identity/phase")
        if self.event_id != logical_event_id(self.run_id, self.candidate_id, self.sequence_no):
            raise ValueError("event identity differs from run/candidate/sequence")
        canonical_json(self.features)  # non-finite JSON is never serialized
        if self.state in ("UNREACHED", "SUPPRESSED", "DISABLED") and self.features:
            raise ValueError("unobserved/disabled checks cannot invent feature measurements")
        if self.features and self.feature_asof_utc is None:
            raise ValueError("feature values require an availability timestamp")
        if self.feature_asof_utc is not None and self.feature_asof_utc > self.time.utc:
            raise ValueError("future feature availability")
        if self.kind == "BRANCH_RESULT":
            if self.branch_id == Path.SHARED or self.rule_id != (
                "SWEEP_REJECTION" if self.branch_id == Path.SWEEP_PATH else "CONFLUENCE_CONFIRMATION"):
                raise ValueError("branch result must identify its actual source function")
            if self.state == "PASS" and self.signal not in (-1, 1):
                raise ValueError("successful branch needs signed signal")
            if self.state == "PASS" and self.direction != (Side.LONG if self.signal == 1 else Side.SHORT):
                raise ValueError("branch direction disagrees with returned signal")
            if self.state in ("UNREACHED", "SUPPRESSED") and self.signal is not None:
                raise ValueError("unreached branches have no observed return")
            if self.state == "FAIL" and self.signal != 0:
                raise ValueError("failed branch needs explicit zero return")
            if self.state not in ("PASS", "FAIL", "UNREACHED", "SUPPRESSED"):
                raise ValueError("invalid branch result state")
        elif self.signal is not None:
            raise ValueError("only branch results carry returned signals")
        return self


class Fill(Record):
    run_id: ID
    candidate_id: ID
    sequence_no: int = Field(ge=1, strict=True)
    time: Stamp
    trade_id: ID
    position_id: ID
    order_id: ID
    deal_id: ID
    action: Literal["ENTRY", "EXIT"]
    side: Side
    quantity: Positive
    price: Positive
    commission: Number | None
    financing: Number | None
    currency: ID
    cost_missing_reason: ID | None
    initial_cash_risk: Positive | None
    risk_missing_reason: ID | None

    @model_validator(mode="after")
    def unavailable(self):
        if (self.commission is None or self.financing is None) and not self.cost_missing_reason:
            raise ValueError("missing costs need a reason, never a zero default")
        if self.initial_cash_risk is None and not self.risk_missing_reason:
            raise ValueError("missing cash risk needs a reason")
        return self


class Outcome(Record):
    run_id: ID
    candidate_id: ID
    sequence_no: int = Field(ge=1, strict=True)
    time: Stamp
    trade_id: ID
    status: Literal["CLOSED", "OPEN_AT_END"]
    remaining_quantity: Annotated[float, Field(ge=0, allow_inf_nan=False)]
    gross_r: Number | None
    unavailable_reason: ID | None
    source_exit_reason: ID | None

    @model_validator(mode="after")
    def available(self):
        if self.status == "OPEN_AT_END" and (self.gross_r is not None or self.remaining_quantity <= 0):
            raise ValueError("open trades have remaining quantity and no fabricated final R")
        if self.status == "CLOSED" and self.remaining_quantity != 0:
            raise ValueError("closed trade cannot retain quantity")
        if self.gross_r is None and not self.unavailable_reason:
            raise ValueError("unavailable outcome needs a reason")
        return self


class ExportBundle(Record):
    manifest: Manifest
    candidates: tuple[Candidate, ...]
    events: tuple[Event, ...]
    fills: tuple[Fill, ...]
    outcomes: tuple[Outcome, ...]

    @model_validator(mode="after")
    def validate_contract(self):
        m = self.manifest
        if m.evidence_kind != "SYNTHETIC" or m.clock.proof_kind != "SYNTHETIC_FIXTURE":
            raise PermissionError("M0 validates synthetic evidence only; historical admission is separate")
        if tuple(c.candidate_id for c in self.candidates) != m.registered_candidate_ids:
            raise ValueError("candidate inventory must reconcile exactly, including rejects/suppressions")
        by_id = {c.candidate_id: c for c in self.candidates}
        timeline = []
        for c in self.candidates:
            if c.run_id != m.run_id or c.symbol != m.symbol or c.registration_sequence_no >= c.terminal_sequence_no:
                raise ValueError("candidate identity/lifecycle mismatch")
            for stamp in (c.decision_time, c.signal_bar_open, c.terminal_time): stamp.validate_proof(m.clock)
            if c.signal_bar_open.utc + timedelta(minutes=5) > c.decision_time.utc:
                raise ValueError("forming signal bar cannot be an opportunity input")
            timeline += [(c.registration_sequence_no, c.decision_time.utc), (c.terminal_sequence_no, c.terminal_time.utc)]
        for rows in (self.events, self.fills, self.outcomes):
            if [r.sequence_no for r in rows] != sorted(r.sequence_no for r in rows):
                raise ValueError("export record arrays must retain source sequence order")
            for r in rows:
                c = by_id.get(r.candidate_id)
                if c is None or r.run_id != m.run_id:
                    raise ValueError("orphan or foreign-run observation")
                if not c.registration_sequence_no < r.sequence_no < c.terminal_sequence_no:
                    raise ValueError("observation outside candidate lifecycle")
                r.time.validate_proof(m.clock)
                timeline.append((r.sequence_no, r.time.utc))
        timeline.sort()
        if [s for s, _ in timeline] != list(range(1, len(timeline) + 1)):
            raise ValueError("global sequence must be unique and contiguous across all record types")
        if [t for _, t in timeline] != sorted(t for _, t in timeline):
            raise ValueError("global event chronology disagrees with proven UTC")
        if len({e.event_id for e in self.events}) != len(self.events) or len({f.deal_id for f in self.fills}) != len(self.fills):
            raise ValueError("duplicate event/deal identity")
        for c in self.candidates:
            self._validate_candidate(c)
        return self

    def _validate_candidate(self, c: Candidate):
        events = [e for e in self.events if e.candidate_id == c.candidate_id]
        branches = [e for e in events if e.kind == "BRANCH_RESULT"]
        if not c.entry_gate_passed and c.terminal_status != "SUPPRESSED":
            raise ValueError("entry gate suppression must retain suppressed disposition")
        if not c.entry_gate_passed and any(e.state in ("PASS", "FAIL") and e.kind != "CONTROL_GATE" for e in events):
            raise ValueError("entry suppression cannot contain reached signal/risk decisions")
        if len({e.branch_id for e in branches}) != len(branches):
            raise ValueError("duplicate branch result")
        if c.duplicate_signal_suppressed:
            if c.terminal_status != "SUPPRESSED" or c.selected_branch is not None or any(e.state == "PASS" for e in branches):
                raise ValueError("duplicate suppression cannot emit a signal")
        else:
            if c.entry_gate_passed and (not branches or branches[0].branch_id != Path.SWEEP_PATH):
                raise ValueError("branch chronology requires sweep first")
            lookup = {e.branch_id: e for e in branches}
            def returned(path):
                event = lookup.get(path)
                if event is None or event.state not in ("PASS", "FAIL"):
                    raise ValueError("reached source branch requires observed return")
                return event.signal
            route = WP1.route_legacy_signal(c.candidate_id, c.signal_bar_open.utc.isoformat(),
                      lambda: returned(Path.SWEEP_PATH), lambda: returned(Path.CONFLUENCE_PATH),
                      eligible=c.entry_gate_passed)
            for observed in route.events:
                event = lookup.get(observed.path)
                if event is None and observed.state == "UNREACHED":
                    continue  # optional audit row; never manufacture a reached check
                if event is None:
                    raise ValueError("missing reached branch result")
                expected = {"REACHED_SIGNAL": "PASS", "REACHED_NO_SIGNAL": "FAIL", "UNREACHED": "UNREACHED"}[observed.state]
                if event.state != expected:
                    raise ValueError("branch short circuit/fallback differs from WP1 source contract")
            if c.selected_branch != route.selected_path or c.direction != (Side.LONG if route.signal == 1 else Side.SHORT if route.signal == -1 else None):
                raise ValueError("candidate branch/direction differs from observed source return")
        selected_result = next((e for e in branches if e.branch_id == c.selected_branch), None)
        for e in events:
            returned_branch = next((b for b in branches if b.branch_id == e.branch_id), None)
            if (e.kind == "RULE_DECISION" and e.branch_id != Path.SHARED and
                    e.state in ("PASS", "FAIL", "NOT_EVALUABLE") and
                    (returned_branch is None or returned_branch.state == "UNREACHED" or
                     e.sequence_no >= returned_branch.sequence_no)):
                raise ValueError("branch observations must precede their reached source return")
            if e.branch_id == Path.CONFLUENCE_PATH and e.state != "UNREACHED":
                sweep = next((b for b in branches if b.branch_id == Path.SWEEP_PATH), None)
                if sweep is None or sweep.state == "PASS" or e.sequence_no <= sweep.sequence_no:
                    raise ValueError("confluence reached before zero sweep return")
            if e.kind == "RULE_DECISION" and e.rule_id in WP1.RISK_CHECK_ORDER:
                if e.branch_id != Path.SHARED or e.direction != c.direction:
                    raise ValueError("risk observations retain selected direction and shared source path")
                if selected_result is None or e.sequence_no <= selected_result.sequence_no:
                    raise ValueError("risk reached before signal selection")
        risk = [e for e in events if e.kind == "RULE_DECISION" and e.rule_id in WP1.RISK_CHECK_ORDER]
        if risk:
            if [e.rule_id for e in risk] != list(WP1.RISK_CHECK_ORDER):
                raise ValueError("risk decisions require four distinct source-ordered observations")
            active = True
            for e in risk:
                if e.state == "DISABLED":
                    raise ValueError("all four risk checks are enabled in the captured legacy settings")
                if e.state == "NOT_EVALUABLE" and (e.rule_id != "MARGIN_CHECK" or e.reason_code != "MARGIN_CALC_UNAVAILABLE"):
                    raise ValueError("only explicit source margin-calculation unavailability is non-rejecting")
                if not active and e.state != "UNREACHED":
                    raise ValueError("risk check reached after upstream failure/unavailability")
                if active:
                    if e.state == "UNREACHED": raise ValueError("risk cannot become unreached without dependency failure")
                    active = e.state in ("PASS", "DISABLED")
        fills = [f for f in self.fills if f.candidate_id == c.candidate_id]
        if fills and (selected_result is None or fills[0].sequence_no <= selected_result.sequence_no):
            raise ValueError("fill cannot precede selected signal")
        if fills and (len(risk) != 4 or any(e.state in ("FAIL", "UNREACHED") for e in risk)
                      or fills[0].sequence_no <= risk[-1].sequence_no):
            raise ValueError("fill requires preceding non-rejecting risk observations")
        outcomes = [o for o in self.outcomes if o.candidate_id == c.candidate_id]
        if c.terminal_status in ("REJECTED", "SUPPRESSED", "NO_FILL"):
            if fills or outcomes: raise ValueError("no-trade terminal cannot contain fills or invented outcomes")
        else:
            if not fills or len(outcomes) != 1 or outcomes[0].status != c.terminal_status:
                raise ValueError("filled candidate needs exactly one matching separate outcome")
        if c.terminal_status == "SUPPRESSED" and c.selected_branch is not None:
            raise ValueError("suppressed opportunity cannot select a signal")
        if c.terminal_status in ("NO_FILL", "OPEN_AT_END", "CLOSED") and (c.direction is None or c.selected_branch is None):
            raise ValueError("execution terminal requires an observed signal")
        trade_ids = {f.trade_id for f in fills}
        if len(trade_ids) > 1 or len({f.position_id for f in fills}) > 1:
            raise ValueError("legacy candidate cannot own multiple independent positions")
        balance = 0.0
        deals = {}
        for f in fills:
            if f.side != c.direction: raise ValueError("fill direction mismatch")
            balance += f.quantity if f.action == "ENTRY" else -f.quantity
            if balance < -1e-10: raise ValueError("exit precedes/exceeds observed entry quantity")
            deals[f.deal_id] = f
        for o in outcomes:
            if o.trade_id not in trade_ids or o.sequence_no <= max(f.sequence_no for f in fills):
                raise ValueError("orphan/premature outcome")
            if abs(o.remaining_quantity - balance) > 1e-10:
                raise ValueError("partial fills and outcome quantity do not reconcile")
        for e in events:
            if e.trade_id is not None and e.trade_id not in trade_ids:
                raise ValueError("orphan event trade reference")
            if e.kind == "MANAGEMENT" and e.rule_id == "PARTIAL_BE_TRAIL" and not e.related_deal_ids:
                raise ValueError("position management needs an actual prior fill reference")
            for deal in e.related_deal_ids:
                if deal not in deals or deals[deal].sequence_no >= e.sequence_no:
                    raise ValueError("management references an absent or future deal")

    @property
    def sha256(self) -> str:
        return sha256_json(self.model_dump(mode="python"))


def project_contract(bundle: ExportBundle) -> dict:
    """Synthetic, in-memory mapping proof; not the M2 file/admission adapter.

    CandidateRecord Boolean decisions summarize only the selected direction/path.
    diagnostic_runs includes reached alternative/rejected populations for branching analytics.
    Complete alternative/audit observations and authoritative terminal states
    remain separate. CandidateRecord.passed is NOT an execution/admission flag.
    """
    bundle = ExportBundle.model_validate(bundle.model_dump(mode="python"))
    m = bundle.manifest
    records, executions, observations = [], [], []
    catalog = observation_catalog()
    canonical_id = lambda cid: sha256_json({"run_id": m.run_id, "source_candidate_id": cid})
    for e in bundle.events:
        eligible = e.kind in ("RULE_DECISION", "BRANCH_RESULT") and e.state in ("PASS", "FAIL")
        metadata = {"run_id": e.run_id, "source_candidate_id": e.candidate_id, "sequence_no": e.sequence_no,
                    "branch_id": e.branch_id, "direction": e.direction, "semantic_phase": e.semantic_phase,
                    "source_state": e.state, "source_kind": e.kind, "reason_code": e.reason_code}
        observations.append(FunnelEvent(event_id=e.event_id, timestamp=e.time.utc, symbol=m.symbol,
            dataset_sha256=m.history_sha256, funnel_sha256=m.funnel_sha256,
            node_id=f"{e.branch_id}:{e.direction or 'NONE'}:{e.rule_id}", rule_version=e.rule_version,
            input_json=canonical_json({"observed_features": e.features, "mt5_provenance": metadata}),
            output=e.state, outcome=e.state if eligible else "AUDIT_ONLY",
            measurements_json=canonical_json({"source_time_ms": e.time.source_time_ms,
                                               "clock_segment_id": e.time.clock_segment_id}), trade_id=e.trade_id))
    for c in bundle.candidates:
        grouped = defaultdict(list)
        for e in bundle.events:
            if (e.candidate_id == c.candidate_id and c.selected_branch is not None and
                    e.kind == "RULE_DECISION" and e.state in ("PASS", "FAIL") and
                    e.branch_id in (Path.SHARED, c.selected_branch) and e.direction == c.direction):
                stage = catalog[e.rule_id]["code_stage"]
                if stage is None: continue
                grouped[FunnelStage(stage)].append(RuleResult(rule_id=e.rule_id, rule_version=e.rule_version,
                    rule_hash=e.rule_sha256, passed=e.state == "PASS", evaluated_at=e.time.utc,
                    features={"observed_features": e.features, "source_sequence_no": e.sequence_no},
                    failure_reason=e.reason_code if e.state == "FAIL" else None,
                    rejection_code=e.reason_code if e.state == "FAIL" else None))
        stages = tuple(FunnelStageResult(candidate_id=canonical_id(c.candidate_id), stage=stage,
                   passed=all(r.passed for r in grouped[stage]), as_of=max(r.evaluated_at for r in grouped[stage]),
                   rule_results=tuple(grouped[stage])) for stage in WP1.CANONICAL_CODE_STAGE_ORDER if stage in grouped)
        records.append(CandidateRecord(candidate_id=canonical_id(c.candidate_id), instrument=c.symbol,
            strategy_id=m.strategy_id, strategy_version=m.strategy_version, strategy_sha256=m.strategy_binding_sha256,
            dataset_sha256=m.history_sha256, stage_results=stages))
        if c.terminal_status in ("NO_FILL", "OPEN_AT_END", "CLOSED"):
            fills = [f for f in bundle.fills if f.candidate_id == c.candidate_id]
            entries = [f for f in fills if f.action == "ENTRY"]
            exits = [f for f in fills if f.action == "EXIT"]
            outcome = next((o for o in bundle.outcomes if o.candidate_id == c.candidate_id), None)
            entry_price = sum(f.price * f.quantity for f in entries) / sum(f.quantity for f in entries) if entries else None
            exit_price = sum(f.price * f.quantity for f in exits) / sum(f.quantity for f in exits) if exits and c.terminal_status == "CLOSED" else None
            allocation = outcome.remaining_quantity / sum(f.quantity for f in entries) if outcome else 0.0
            executions.append(ExecutionResult(candidate_id=canonical_id(c.candidate_id), instrument=m.symbol, side=c.direction,
                status=ExecutionStatus(c.terminal_status), entry_time=entries[0].time.utc if entries else None,
                entry_price=entry_price, exit_time=outcome.time.utc if outcome and c.terminal_status == "CLOSED" else None,
                exit_price=exit_price, gross_r=outcome.gross_r if outcome else None, remaining_allocation=allocation,
                engine_name="MT5_SYNTHETIC_CONTRACT_PROJECTION", engine_version="M0_V1"))
    # Existing branching analytics counts every input event, including audit rows.
    # Supply only actual reached Boolean decisions/branch returns, once per opportunity.
    # No TradeResult can be inferred from missing R, and no rejected return is invented.
    diagnostic_runs = tuple(FunnelRunResult(
        candidate_id=canonical_id(c.candidate_id), symbol=c.symbol,
        dataset_sha256=m.history_sha256, funnel_sha256=m.funnel_sha256,
        events=tuple(o for e, o in zip(bundle.events, observations)
                     if e.candidate_id == c.candidate_id
                     and e.kind in ("RULE_DECISION", "BRANCH_RESULT")
                     and e.state in ("PASS", "FAIL")
                     and c.terminal_status != "SUPPRESSED"), trades=())
        for c in bundle.candidates)
    return {"status": "SYNTHETIC_CONTRACT_PROJECTION_ONLY", "diagnostic_runs": diagnostic_runs, "candidates": tuple(records),
            "observations": tuple(observations), "executions": tuple(executions),
            "terminal_dispositions": tuple(c.model_dump(mode="json") for c in bundle.candidates),
            "source_outcomes": bundle.outcomes, "source_fills": bundle.fills,
            "counterfactual_returns": None, "verification_authority": False}
