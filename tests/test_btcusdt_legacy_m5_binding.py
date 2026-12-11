"""WP1 binding tests for BYBIT_BTCUSDT_PIVOT_EMA_RSI_LEGACY_M5_V1.

These tests lock the *identity* contract only: source/settings pins, the
declared semantic phase mapping, and fail-closed behaviour while owner
decisions remain unresolved. They assert no market data, no replay, no
economics and no execution capability.
"""

from __future__ import annotations

import json
import hashlib
from pathlib import Path

import pytest

from ag_edgelab.contracts.funnel import FunnelStage
from ag_edgelab.strategies import btcusdt_legacy_m5_binding as B
from ag_edgelab.optimization.funnel_optimizer import RuleCell, RuleState

ROOT = Path(__file__).resolve().parents[1]
GOVERNANCE_RECORD = ROOT / "config" / "governance" / "btcusdt_legacy_m5_binding.json"
RULINGS_DIR = ROOT / "docs" / "governance" / "rulings"


# ---------------------------------------------------------------------------
# settings binding
# ---------------------------------------------------------------------------

def test_settings_count_and_canonical_hash_are_locked():
    assert len(B.SETTINGS) == B.EXPECTED_SETTINGS_COUNT == 55
    assert B.settings_canonical_sha256() == B.SETTINGS_CANONICAL_SHA256


def test_validate_settings_reports_both_identities():
    report = B.validate_settings()
    assert report["settings_count"] == 55
    assert report["settings_canonical_sha256"] == B.SETTINGS_CANONICAL_SHA256
    assert report["settings_reference_sha256"] == B.SETTINGS_REFERENCE_SHA256
    assert report["settings_canonical_sha256"] != report["settings_reference_sha256"]


def test_owner_selected_settings_are_bound():
    for key, expected in B.OWNER_SELECTED_SETTINGS.items():
        assert B.SETTINGS[key] == expected, key
    assert B.SETTINGS["InpUseUnifiedGate"] == "false"
    assert B.UNIFIED_GATE_ENABLED is False
    assert B.SIGNAL_PATH == "LEGACY_M5"


def test_settings_tamper_fails_closed(monkeypatch):
    monkeypatch.setitem(B.SETTINGS, "InpEmaFast", "22")
    with pytest.raises(B.BindingError, match="canonical hash drift"):
        B.validate_settings()


def test_unified_gate_enabled_fails_closed(monkeypatch):
    monkeypatch.setitem(B.SETTINGS, "InpUseUnifiedGate", "true")
    with pytest.raises(B.BindingError):
        B.validate_settings()


def test_preparation_settings_pin_identifies_a_distinct_object():
    assert B.PREPARATION_SETTINGS_PIN_SHA256 != B.SETTINGS_CANONICAL_SHA256
    assert B.PREPARATION_SETTINGS_PIN_STATUS == "DISTINCT_OBJECT_IDENTITIES"
    assert "mt5_reference_inputs.json" in B.PREPARATION_SETTINGS_PIN_KIND


# ---------------------------------------------------------------------------
# source binding
# ---------------------------------------------------------------------------

def test_source_pin_is_well_formed_and_agrees_with_preparation():
    report = B.describe_reference_pins()
    assert report["source_reference_sha256"] == B.SOURCE_REFERENCE_SHA256
    assert report["source_reference_bytes"] == 59908
    assert B.PREPARATION_SOURCE_PIN_SHA256 == B.SOURCE_REFERENCE_SHA256


def test_version_label_discrepancy_is_declared_not_resolved():
    report = B.describe_reference_pins()
    assert report["source_version_label"] == "1.43"
    assert "1.43b" in report["source_header_version_markers"]
    assert report["version_label_discrepancy"] == "DECLARED_NOT_RESOLVED"


def test_source_pin_disagreement_fails_closed(monkeypatch):
    monkeypatch.setattr(B, "PREPARATION_SOURCE_PIN_SHA256", "0" * 64)
    with pytest.raises(B.BindingError, match="disagrees"):
        B.describe_reference_pins()


# ---------------------------------------------------------------------------
# semantic phase mapping
# ---------------------------------------------------------------------------

def test_every_semantic_phase_is_mapped_at_least_once():
    phases = [binding.semantic_phase for binding in B.PHASE_BINDINGS]
    assert set(phases) == set(B.SemanticPhase)
    # TRIGGER legitimately holds several rules; node identity is what must be unique.
    assert len(B.PHASE_BINDINGS) == len({b.node_id for b in B.PHASE_BINDINGS})


def test_risk_can_span_existing_code_stages_without_enum_changes():
    by_phase: dict[B.SemanticPhase, set[FunnelStage | None]] = {}
    for binding in B.PHASE_BINDINGS:
        by_phase.setdefault(binding.semantic_phase, set()).add(binding.code_stage)
    for phase, stages in by_phase.items():
        assert stages == ({FunnelStage.GEOMETRY, FunnelStage.EXECUTION} if phase is B.SemanticPhase.RISK else {next(iter(stages))})


def test_risk_phase_is_carried_by_the_frozen_geometry_stage():
    risk = [b for b in B.PHASE_BINDINGS if b.semantic_phase is B.SemanticPhase.RISK]
    assert len(risk) == 4
    assert [b.node_id for b in risk] == list(B.RISK_CHECK_ORDER)
    assert risk[0].code_stage is FunnelStage.GEOMETRY
    assert all(b.code_stage is FunnelStage.EXECUTION for b in risk[1:])
    assert B.RISK_PHASE_CODE_STAGE is FunnelStage.GEOMETRY


def test_outcome_is_a_separate_record_not_a_filter_stage():
    outcome = [b for b in B.PHASE_BINDINGS if b.semantic_phase is B.SemanticPhase.OUTCOME]
    assert len(outcome) == 1
    assert outcome[0].code_stage is None
    assert outcome[0].measurement_type is B.MeasurementType.TRADE_OUTCOME


def test_outcome_cannot_be_given_a_code_stage():
    with pytest.raises(ValueError, match="separate outcome record"):
        B.PhaseBinding(
            sequence=0, semantic_phase=B.SemanticPhase.OUTCOME,
            code_stage=FunnelStage.EXECUTION, node_id="X",
            source_function="f", evaluation_path=B.EvaluationPath.SHARED,
            measurement_type=B.MeasurementType.TRADE_OUTCOME,
        )


def test_filter_phase_requires_a_code_stage():
    with pytest.raises(ValueError, match="requires a code stage"):
        B.PhaseBinding(
            sequence=0, semantic_phase=B.SemanticPhase.CONTEXT,
            code_stage=None, node_id="X", source_function="f",
            evaluation_path=B.EvaluationPath.SHARED,
            measurement_type=B.MeasurementType.DECISION_OR_EXECUTION_EVENT,
        )


def test_phase_bindings_are_contiguous_and_uniquely_identified():
    report = B.validate_phase_bindings()
    assert report["binding_count"] == len(B.PHASE_BINDINGS)
    assert len(report["node_ids"]) == len(set(report["node_ids"]))
    assert report["outcome_is_separate_record"] is True


def test_code_stages_follow_the_canonical_funnel_order():
    order = {stage: i for i, stage in enumerate(B.CANONICAL_CODE_STAGE_ORDER)}
    seen = [order[b.code_stage] for b in B.PHASE_BINDINGS if b.code_stage is not None]
    assert seen == sorted(seen)


def test_legacy_branching_paths_are_declared():
    paths = {b.evaluation_path for b in B.PHASE_BINDINGS}
    assert paths == set(B.EvaluationPath)
    sweep = [b for b in B.PHASE_BINDINGS if b.evaluation_path is B.EvaluationPath.SWEEP_PATH]
    assert [b.node_id for b in sweep] == ["SWEEP_REJECTION"]


# ---------------------------------------------------------------------------
# closed-bar semantics and warmup
# ---------------------------------------------------------------------------

def test_closed_bar_semantics_never_use_the_forming_bar():
    assert B.CLOSED_BAR_SEMANTICS["forming_bar_used"] == "false"
    assert B.CLOSED_BAR_SEMANTICS["signal_bar_shift"] == "1"
    assert B.CLOSED_BAR_SEMANTICS["trend_bars_read"] == "2"


def test_warmup_is_excluded_from_candidates():
    assert B.WARMUP["warmup_excluded_from_candidates"] is True
    assert B.WARMUP["declared_minimum_signal_bars"] >= B.WARMUP["slow_ema_period"]


# ---------------------------------------------------------------------------
# fail-closed authorization
# ---------------------------------------------------------------------------

def test_replay_is_not_authorized_while_decisions_are_unresolved():
    with pytest.raises(B.BindingBlockedError):
        B.assert_replay_authorized()


def test_required_blocked_decisions_are_declared():
    ids = set(B.unresolved_blockers())
    for required in (
        "DAILY_PIVOT_BOUNDARY",
        "MT5_POINT_CONTRACT",
        "OPPORTUNITY_UNIT",
        "CRYPTO_PRICE_DECIMALS",
        "CRYPTO_SESSION_CONTRACT",
        "FUNNEL_DEFINITION_AUTHORITY",
        "FUNNEL_EVENT_IDENTITY",
        "CRYPTO_FRICTION_AUTHORITY",
    ):
        assert required in ids, required


def test_every_blocked_decision_names_a_proposal_or_a_reason():
    for decision in B.BLOCKED_DECISIONS:
        assert decision.status.startswith("BLOCKED_")
        assert decision.blocks
        assert decision.proposal


# ---------------------------------------------------------------------------
# binding report
# ---------------------------------------------------------------------------

def test_binding_report_is_deterministic_and_claims_no_edge():
    first = B.validate_binding()
    second = B.validate_binding()
    assert first == second
    assert first["binding_sha256"] == second["binding_sha256"]
    assert first["edge_status"] == "UNVERIFIED"
    assert first["edge_verified"] is False
    assert first["replay_authorized"] is False
    assert first["verification_stage"] == "ADAPTER_CONTRACT_PREPARATION"


def test_binding_report_has_no_execution_or_oos_authority():
    report = B.validate_binding()
    assert report["unified_gate_enabled"] is False
    assert report["signal_path"] == "LEGACY_M5"
    assert report["instrument"] == "BTCUSDT"
    assert report["venue"] == "BYBIT"


# ---------------------------------------------------------------------------
# governance record consistency
# ---------------------------------------------------------------------------

def test_governance_record_matches_the_module():
    record = json.loads(GOVERNANCE_RECORD.read_text(encoding="utf-8"))
    assert record["strategy_id"] == B.STRATEGY_ID
    assert record["strategy_version"] == B.STRATEGY_VERSION
    assert record["edge_status"] == "UNVERIFIED"
    assert record["edge_verified"] is False
    assert record["source_binding"]["reference_sha256"] == B.SOURCE_REFERENCE_SHA256
    assert record["settings_binding"]["settings_canonical_sha256"] == B.SETTINGS_CANONICAL_SHA256
    assert record["settings_binding"]["captured_input_count"] == len(B.SETTINGS)
    assert record["wp1_corrections_r2"]["binding_sha256"] == B.validate_binding()["binding_sha256"]


def test_governance_record_declares_no_partition_and_no_access():
    record = json.loads(GOVERNANCE_RECORD.read_text(encoding="utf-8"))
    assert record["partitions"]["status"] == "NOT_DEFINED"
    assert record["partitions"]["sealed_holdout_accessed"] is False
    assert record["partitions"]["oos_accessed"] is False
    assert record["authorization"]["replay_authorized"] is False
    assert record["authorization"]["optimization_enabled"] is False
    assert record["authorization"]["execution_capability_added"] is False


def test_governance_record_blockers_match_the_module():
    record = json.loads(GOVERNANCE_RECORD.read_text(encoding="utf-8"))
    recorded = {item["decision_id"] for item in record["wp1_corrections_r2"]["unresolved_dependencies"]}
    assert recorded == set(B.unresolved_blockers())


def test_every_referenced_ruling_proposal_exists():
    record = json.loads(GOVERNANCE_RECORD.read_text(encoding="utf-8"))
    for item in record["blocked_decisions"]:
        proposal = item["proposal"]
        if not proposal.startswith("docs/governance/rulings/"):
            continue
        assert (ROOT / proposal).is_file(), proposal


def test_ruling_proposals_are_unanswered():
    proposals = sorted(RULINGS_DIR.glob("PROPOSED_*.md"))
    assert proposals, "at least one ruling proposal must exist"
    for path in proposals:
        text = path.read_text(encoding="utf-8")
        assert "## Owner answer" in text
        assert text.rstrip().endswith("`null`"), path.name


# ---------------------------------------------------------------------------
# no execution capability
# ---------------------------------------------------------------------------

def test_binding_module_has_no_execution_or_broker_surface():
    source = (ROOT / "src" / "ag_edgelab" / "strategies"
              / "btcusdt_legacy_m5_binding.py").read_text(encoding="utf-8")
    for forbidden in (
        "MetaTrader5", "import requests", "OrderIntent", "place_order",
        "api_key", "api_secret", "private_key", "create_order",
    ):
        assert forbidden not in source, forbidden


@pytest.fixture
def references(tmp_path, monkeypatch):
    """Temporary evidence with explicit fixture pins; historical pins untouched."""
    source = tmp_path / "source.mq5"
    tester = tmp_path / "saved.ini"
    source.write_bytes(b'// fixture only\n#property version "1.43"\n')
    text = "[TesterInputs]\n" + "\n".join(f"{k}={v}||0||0||0||N" for k, v in B.SETTINGS.items())
    tester.write_bytes(text.encode("utf-16"))

    def pin():
        for path, prefix in ((source, "SOURCE"), (tester, "SETTINGS")):
            raw = path.read_bytes()
            digest = hashlib.sha256(raw).hexdigest()
            monkeypatch.setattr(B, prefix + "_REFERENCE_SHA256", digest)
            monkeypatch.setattr(B, prefix + "_REFERENCE_BYTES", len(raw))
            if prefix == "SOURCE":
                monkeypatch.setattr(B, "PREPARATION_SOURCE_PIN_SHA256", digest)
    pin()
    return source, tester, text, pin


def test_actual_references_validate_all_55_and_path_independent_identity(references, tmp_path):
    source, tester, _, _ = references
    first = B.validate_source_pin(source, tester)
    assert first["references_validated"] and first["settings_compared"] == 55
    assert first["canonical_settings_sha256"] == B.SETTINGS_CANONICAL_SHA256
    relocated = tmp_path / "relocated"
    relocated.mkdir()
    for p in (source, tester):
        (relocated / p.name).write_bytes(p.read_bytes())
    assert first == B.validate_source_pin(relocated / source.name, relocated / tester.name)
    assert first == B.validate_source_pin(source.read_bytes(), tester.read_bytes())
    assert str(tmp_path) not in json.dumps(first)


@pytest.mark.parametrize("which", ["source", "tester"])
def test_reference_edited_bytes_rejected(references, which):
    source, tester, _, _ = references
    p = source if which == "source" else tester
    p.write_bytes(p.read_bytes() + b"changed")
    with pytest.raises(B.BindingError, match="file bytes fail declared hash"):
        B.validate_source_pin(source, tester)


@pytest.mark.parametrize("which", ["source", "tester"])
def test_missing_reference_rejected(references, which):
    source, tester, _, _ = references
    (source if which == "source" else tester).unlink()
    with pytest.raises(B.BindingError, match="missing/unreadable"):
        B.validate_source_pin(source, tester)


def test_explicit_references_required():
    with pytest.raises(B.BindingError, match="explicit path or bytes"):
        B.validate_source_pin()
    assert B.validate_binding()["reference_validation"] == "NOT_RUN_EXPLICIT_REFERENCES_REQUIRED"


@pytest.mark.parametrize("mutation", ["altered", "missing", "extra", "duplicate", "conflicting"])
def test_parser_and_all_settings_comparison_reject_malformed_capture(references, mutation):
    source, tester, text, pin = references
    if mutation == "altered":
        text = text.replace("InpEmaFast=21", "InpEmaFast=22")
    elif mutation == "missing":
        text = "\n".join(l for l in text.splitlines() if not l.startswith("InpEmaFast="))
    elif mutation == "extra":
        text += "\nInpUnexpected=true"
    else:
        text += "\nInpEmaFast=" + ("21" if mutation == "duplicate" else "22")
    tester.write_bytes(text.encode("utf-16"))
    pin()  # Reach parsing independently of byte-drift detection.
    with pytest.raises(B.BindingError, match="invalid tester configuration|tester settings differ"):
        B.validate_source_pin(source, tester)


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "utf-16", "utf-16-be", "utf-16-le"])
def test_explicit_encoding_handling(references, encoding):
    source, tester, text, pin = references
    tester.write_bytes(text.encode(encoding))
    pin()
    assert B.validate_source_pin(source, tester, tester_encoding=encoding)["settings_compared"] == 55


def test_encoding_is_not_guessed_or_replacement_decoded(references):
    _, _, text, _ = references
    for raw in (text.encode("utf-16-le"), b"\xffbroken", b"[Other]\nx=1"):
        with pytest.raises(B.BindingError):
            B.parse_tester_settings(raw)


def test_preparation_file_is_checked_against_its_own_pin(references, monkeypatch):
    source, tester, _, _ = references
    raw = b'{"fixture":true}'
    monkeypatch.setattr(B, "PREPARATION_SETTINGS_PIN_SHA256", hashlib.sha256(raw).hexdigest())
    assert B.validate_source_pin(source, tester, preparation_inputs=raw)["preparation_inputs_file_sha256"]
    with pytest.raises(B.BindingError, match="preparation inputs file"):
        B.validate_source_pin(source, tester, preparation_inputs=raw + b" ")


@pytest.mark.parametrize("sweep_value,confluence_value,expected_calls,selected", [
    (1, -1, ["sweep"], B.EvaluationPath.SWEEP_PATH),
    (0, -1, ["sweep", "confluence"], B.EvaluationPath.CONFLUENCE_PATH),
    (0, 0, ["sweep", "confluence"], None),
])
def test_actual_routing_contract_success_fallback_rejection(sweep_value, confluence_value,
                                                           expected_calls, selected):
    calls = []
    def sweep():
        calls.append("sweep")
        return sweep_value
    def confluence():
        calls.append("confluence")
        return confluence_value
    route = B.route_legacy_signal("one-opportunity", "bar1", sweep, confluence)
    assert calls == expected_calls
    assert route.opportunity_id == "one-opportunity"
    assert route.selected_path is selected
    assert [e.sequence for e in route.events] == [0, 1]
    assert route.events[0].state == ("REACHED_SIGNAL" if sweep_value else "REACHED_NO_SIGNAL")
    assert route.events[1].state == ("UNREACHED" if sweep_value else
                                    "REACHED_SIGNAL" if confluence_value else "REACHED_NO_SIGNAL")
    assert route.events[1].direction == ("SHORT" if not sweep_value and confluence_value else None)


def test_duplicate_signal_is_suppressed_before_either_callback():
    def fail():
        pytest.fail("suppressed branch was evaluated")
    first = B.route_legacy_signal("op1", "bar1", lambda: 1, fail)
    second = B.route_legacy_signal("op1", "bar1", fail, fail, last_signal_bar=first.last_signal_bar)
    assert second.signal == 0
    assert {e.state for e in second.events} == {"SUPPRESSED"}
    assert second.last_signal_bar == "bar1"


def test_ontick_ineligible_paths_unreached_and_invalid_signal_rejected():
    def fail():
        pytest.fail("unreached branch was evaluated")
    route = B.route_legacy_signal("op1", "bar1", fail, fail, eligible=False)
    assert {e.state for e in route.events} == {"UNREACHED"}
    with pytest.raises(B.BindingError, match="-1, 0 or 1"):
        B.route_legacy_signal("op1", "bar1", lambda: 2, fail)


@pytest.mark.parametrize("failed", [None, *B.RISK_CHECK_ORDER])
def test_risk_source_order_and_short_circuit(failed):
    calls = []
    def observe(node):
        calls.append(node)
        return RuleCell(node, RuleState.FAIL if node == failed else RuleState.PASS,
                        "OBSERVED_FAILURE" if node == failed else "OBSERVED_PASS")
    cells = B.risk_diagnostics(observe, reached=True)
    reached_n = len(B.RISK_CHECK_ORDER) if failed is None else B.RISK_CHECK_ORDER.index(failed) + 1
    assert calls == list(B.RISK_CHECK_ORDER[:reached_n])
    assert all(c.reason_code == "UNREACHED" for c in cells[reached_n:])
    if failed:
        assert cells[reached_n - 1].state is RuleState.FAIL


def test_risk_disabled_unreached_and_margin_calculation_unavailable():
    def observe(node):
        return RuleCell(node, RuleState.PASS, "OBSERVED_PASS")
    disabled = B.risk_diagnostics(observe, reached=True, check_margin=False)
    assert disabled[-1].reason_code == "DISABLED"
    assert disabled[-1].state is RuleState.NOT_EVALUABLE
    assert all(c.reason_code == "UNREACHED" for c in B.risk_diagnostics(observe, reached=False))
    def unavailable(node):
        return (RuleCell(node, RuleState.NOT_EVALUABLE, "MARGIN_CALC_UNAVAILABLE")
                if node == "MARGIN_CHECK" else observe(node))
    assert B.risk_diagnostics(unavailable, reached=True)[-1].reason_code == "MARGIN_CALC_UNAVAILABLE"


def test_readiness_is_operation_specific_and_does_not_authorize_replay():
    r = B.operation_readiness(references_validated=True)
    assert r["contract_instrumentation"]["status"] == "AVAILABLE"
    assert r["dependent_replay"]["status"] == "NOT_AUTHORIZED"
    assert "CRYPTO_FRICTION_AUTHORITY" not in r["dependent_replay"]["blockers"]
    assert r["qualified_economic_claims"]["status"] == "NOT_ESTIMABLE"
    assert "explicit_historical_references_required" not in r["historical_parity_claims"]["blockers"]
    assert "WORKING_TREE_EOL" not in B.unresolved_blockers()
