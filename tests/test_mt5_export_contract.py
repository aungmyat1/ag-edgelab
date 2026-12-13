"""Synthetic M0 evidence only: no donor history, broker or network access."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json

import pytest

from ag_edgelab.contracts import mt5_export as mt5
from ag_edgelab.data.fingerprint import sha256_json


def fixture_payload(sweep=1, confluence=0, terminal="NO_FILL", risk_failure=None):
    """All non-WP1 digests identify explicit synthetic objects, never real artifacts."""
    wp1 = mt5.WP1
    digest = lambda label: sha256_json({"synthetic_fixture": label})
    now = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    def stamp(when=now):
        return dict(source_time_ms=int(when.timestamp()*1000)+7200000,
                    clock_segment_id="synthetic-offset", utc=when.isoformat())
    direction = "LONG" if (sweep or confluence) == 1 else "SHORT" if (sweep or confluence) == -1 else None
    selected = "SWEEP_PATH" if sweep else "CONFLUENCE_PATH" if confluence else None
    manifest = dict(schema_id=mt5.SCHEMA_ID, evidence_kind="SYNTHETIC", run_id="synthetic-run",
        strategy_id=wp1.STRATEGY_ID, strategy_version=wp1.STRATEGY_VERSION,
        strategy_binding_sha256=wp1.validate_binding()["binding_sha256"], funnel_sha256=digest("funnel"),
        source_sha256=wp1.SOURCE_REFERENCE_SHA256, instrumented_source_sha256=digest("instrumented-source"),
        compiled_ea_sha256=digest("compiled-ea"), compiler_build=1, tester_build=1,
        tester_mode_code=4, tester_mode_label="SYNTHETIC_MODE_CAPTION",
        tester_configuration_sha256=wp1.SETTINGS_REFERENCE_SHA256, settings_sha256=wp1.SETTINGS_CANONICAL_SHA256,
        history_sha256=digest("history"), symbol_spec_sha256=digest("spec"), initial_state_sha256=digest("empty-state"),
        initial_positions_and_orders_empty=True, quantity_unit="MT5_LOTS", cost_convention="MT5_SIGNED_CASHFLOW",
        venue="MT5_TESTER_BROKER_SPECIFIC", broker_server_label="SYNTHETIC_FIXTURE", symbol="BTCUSD",
        tester_period="M5", trend_timeframe="H1", signal_bar_shift=1, unified_gate_enabled=False,
        dataset_role="DEVELOPMENT", partition_reference="SYNTHETIC_NOT_REGISTERED",
        population_policy_id="SYNTHETIC_ONE_DECISION_OPPORTUNITY", population_contract_sha256=digest("population"),
        registered_candidate_ids=["candidate-1"], registered_candidate_ids_sha256=sha256_json(["candidate-1"]),
        observation_catalog_sha256=sha256_json(mt5.observation_catalog()),
        clock=dict(policy_id="SYNTHETIC_OFFSET_ONLY", proof_sha256=digest("clock"), proof_kind="SYNTHETIC_FIXTURE",
          source_encoding="MT5_BROKER_CIVIL_EPOCH_MILLISECONDS", segments=[dict(segment_id="synthetic-offset",
          source_start_ms=0, source_end_ms=2000000000000, utc_offset_seconds=7200, evidence_sha256=digest("offset-proof"))]))
    events, fills, outcomes = [], [], []
    seq = 1
    def event(node, branch="SHARED", state="PASS", kind="RULE_DECISION", signal=None, **extra):
        nonlocal seq
        seq += 1
        definition = mt5.observation_catalog()[node]
        events.append(dict(run_id="synthetic-run", candidate_id="candidate-1",
            event_id=mt5.logical_event_id("synthetic-run", "candidate-1", seq), sequence_no=seq, time=stamp(),
            kind=kind, branch_id=branch, direction=direction, rule_id=node, rule_version=mt5.OBSERVATION_VERSION,
            rule_sha256=definition["rule_sha256"], semantic_phase=definition["semantic_phase"], state=state,
            reason_code="SYNTHETIC_"+state, features={}, signal=signal, **extra))
    event("H1_TREND", "SWEEP_PATH")
    event("SWEEP_REJECTION", "SWEEP_PATH", "PASS" if sweep else "FAIL", "BRANCH_RESULT", sweep)
    if not sweep:
        event("EMA_ALIGNMENT", "CONFLUENCE_PATH")
    event("CONFLUENCE_CONFIRMATION", "CONFLUENCE_PATH", "UNREACHED" if sweep else "PASS" if confluence else "FAIL",
          "BRANCH_RESULT", None if sweep else confluence)
    if selected:
        blocked = False
        for node in wp1.RISK_CHECK_ORDER:
            state = "UNREACHED" if blocked else "FAIL" if node == risk_failure else "PASS"
            event(node, state=state)
            blocked |= state == "FAIL"
    if terminal in ("CLOSED", "OPEN_AT_END"):
        def fill(action, qty, deal):
            nonlocal seq
            seq += 1
            fills.append(dict(run_id="synthetic-run", candidate_id="candidate-1", sequence_no=seq, time=stamp(),
                trade_id="trade-1", position_id="position-1", order_id="order-1", deal_id=deal, action=action,
                side=direction, quantity=qty, price=100.0, commission=None, financing=None, currency="USD",
                cost_missing_reason="SYNTHETIC_UNKNOWN_COST", initial_cash_risk=None, risk_missing_reason="SYNTHETIC_UNKNOWN_RISK"))
        fill("ENTRY", 1, "deal-entry")
        fill("EXIT", .4, "deal-partial")
        event("PARTIAL_BE_TRAIL", kind="MANAGEMENT", trade_id="trade-1", related_deal_ids=["deal-entry", "deal-partial"])
        if terminal == "CLOSED": fill("EXIT", .6, "deal-exit")
        seq += 1
        outcomes.append(dict(run_id="synthetic-run", candidate_id="candidate-1", sequence_no=seq, time=stamp(),
            trade_id="trade-1", status=terminal, remaining_quantity=0 if terminal == "CLOSED" else .6,
            gross_r=None, unavailable_reason="SYNTHETIC_NO_ECONOMIC_CLAIM", source_exit_reason=None))
    candidate = dict(run_id="synthetic-run", candidate_id="candidate-1", symbol="BTCUSD", registration_sequence_no=1,
        terminal_sequence_no=seq+1, decision_time=stamp(), signal_bar_open=stamp(now-timedelta(minutes=5)), terminal_time=stamp(),
        entry_gate_passed=True, duplicate_signal_suppressed=False, selected_branch=selected, direction=direction,
        terminal_status=terminal, terminal_reason="SYNTHETIC_DISPOSITION")
    return dict(manifest=manifest, candidates=[candidate], events=events, fills=fills, outcomes=outcomes)


@pytest.mark.parametrize("sweep,confluence,terminal", [(1,0,"NO_FILL"),(-1,0,"NO_FILL"),(0,1,"NO_FILL"),(0,-1,"NO_FILL"),(0,0,"REJECTED"),(1,0,"CLOSED"),(0,1,"OPEN_AT_END")])
def test_route_accounting_and_separate_outcomes(sweep, confluence, terminal):
    bundle = mt5.ExportBundle.model_validate(fixture_payload(sweep, confluence, terminal))
    result = mt5.project_contract(bundle)
    assert len(result["candidates"]) == 1  # two attempted branches never two opportunities
    assert len(result["observations"]) == len(bundle.events)
    assert len(result["executions"]) == (terminal != "REJECTED")
    assert result["counterfactual_returns"] is None
    assert result["verification_authority"] is False
    assert len(result["source_outcomes"]) == (terminal in ("CLOSED", "OPEN_AT_END"))
    if bundle.fills:
        assert all(f.commission is None and f.financing is None for f in bundle.fills)
        assert result["executions"][0].gross_r is None
    assert mt5.ExportBundle.model_validate_json(bundle.model_dump_json()).sha256 == bundle.sha256


def test_distinct_risk_checks_and_frozen_stage_mapping():
    bundle = mt5.ExportBundle.model_validate(fixture_payload(risk_failure="SPREAD_GATE", terminal="REJECTED"))
    risk = [e for e in bundle.events if e.rule_id in mt5.WP1.RISK_CHECK_ORDER]
    assert [e.state for e in risk] == ["PASS", "FAIL", "UNREACHED", "UNREACHED"]
    result = mt5.project_contract(bundle)
    stages = {s.stage.value: s for s in result["candidates"][0].stage_results}
    assert stages["GEOMETRY"].passed
    assert not stages["EXECUTION"].passed
    assert [r.rule_id for r in stages["EXECUTION"].rule_results] == ["SPREAD_GATE"]


@pytest.mark.parametrize("mutation", [
    "source_pin", "settings_pin", "catalog_pin", "inventory", "sequence", "wrong_run", "wrong_symbol",
    "forming_bar", "naive_time", "nonutc_time", "wrong_clock", "unknown_segment", "features_future",
    "features_no_cutoff", "unreached_features", "branch_direction", "fallback_after_success", "branch_after_return",
    "risk_order", "risk_after_failure", "duplicate_event", "unknown_rule", "orphan_candidate", "unknown_field",
])
def test_reject_corrupted_contract(mutation):
    data = fixture_payload()
    e = data["events"]
    c = data["candidates"][0]
    if mutation == "source_pin": data["manifest"]["source_sha256"] = "0"*64
    elif mutation == "settings_pin": data["manifest"]["settings_sha256"] = data["manifest"]["tester_configuration_sha256"]
    elif mutation == "catalog_pin": data["manifest"]["observation_catalog_sha256"] = "0"*64
    elif mutation == "inventory": data["manifest"]["registered_candidate_ids"] = []
    elif mutation == "sequence": c["terminal_sequence_no"] += 1
    elif mutation == "wrong_run": e[0]["run_id"] = "foreign"
    elif mutation == "wrong_symbol": c["symbol"] = "BTCUSDT"
    elif mutation == "forming_bar": c["signal_bar_open"] = deepcopy(c["decision_time"])
    elif mutation == "naive_time": e[0]["time"]["utc"] = "2026-01-01T12:00:00"
    elif mutation == "nonutc_time": e[0]["time"]["utc"] = "2026-01-01T14:00:00+02:00"
    elif mutation == "wrong_clock": e[0]["time"]["source_time_ms"] += 1000
    elif mutation == "unknown_segment": e[0]["time"]["clock_segment_id"] = "unknown"
    elif mutation == "features_future": e[0].update(features={"ema": 1}, feature_asof_utc="2026-01-01T12:00:01Z")
    elif mutation == "features_no_cutoff": e[0]["features"] = {"ema": 1}
    elif mutation == "unreached_features": e[2]["features"] = {"ema": 1}
    elif mutation == "branch_direction": e[1]["direction"] = "SHORT"
    elif mutation == "fallback_after_success": e[2].update(state="PASS", signal=1)
    elif mutation == "branch_after_return": e[0]["branch_id"] = "CONFLUENCE_PATH"
    elif mutation == "risk_order": e[3],e[4] = e[4],e[3]
    elif mutation == "risk_after_failure": e[3]["state"] = "FAIL"
    elif mutation == "duplicate_event": e[1]["event_id"] = e[0]["event_id"]
    elif mutation == "unknown_rule": e[0]["rule_id"] = "STOP_SPREAD_SIZE"
    elif mutation == "orphan_candidate": e[0]["candidate_id"] = "absent"
    elif mutation == "unknown_field": data["manifest"]["admitted"] = True
    with pytest.raises(ValueError): mt5.ExportBundle.model_validate(data)


@pytest.mark.parametrize("mutation", ["no_cost_reason", "future_deal", "orphan_trade", "excess_exit", "missing_outcome", "invented_final_r", "fill_after_reject"])
def test_fill_management_and_outcome_integrity(mutation):
    data = fixture_payload(terminal="OPEN_AT_END")
    if mutation == "no_cost_reason": data["fills"][0]["cost_missing_reason"] = None
    elif mutation == "future_deal": data["events"][-1]["related_deal_ids"] = ["absent-deal"]
    elif mutation == "orphan_trade": data["outcomes"][0]["trade_id"] = "foreign"
    elif mutation == "excess_exit": data["fills"][1]["quantity"] = 2
    elif mutation == "missing_outcome": data["outcomes"] = []
    elif mutation == "invented_final_r": data["outcomes"][0]["gross_r"] = 2
    elif mutation == "fill_after_reject": data["events"][3]["state"] = "FAIL"
    with pytest.raises(ValueError): mt5.ExportBundle.model_validate(data)


def test_actual_tester_evidence_is_not_admitted_by_m0():
    data = fixture_payload()
    data["manifest"]["evidence_kind"] = "MT5_TESTER_EXPORT"
    with pytest.raises(PermissionError, match="synthetic evidence only"):
        mt5.ExportBundle.model_validate(data)


def test_suppression_without_invented_rule_failures():
    data = fixture_payload(0,0,"SUPPRESSED")
    data["events"] = []
    c = data["candidates"][0]
    c.update(entry_gate_passed=False, terminal_sequence_no=2)
    bundle = mt5.ExportBundle.model_validate(data)
    result = mt5.project_contract(bundle)
    assert len(result["candidates"]) == 1
    assert not result["candidates"][0].stage_results
    assert result["executions"] == ()


def test_duplicate_signal_suppression():
    data = fixture_payload(0,0,"SUPPRESSED")
    data["events"] = []
    data["candidates"][0].update(duplicate_signal_suppressed=True, terminal_sequence_no=2)
    assert mt5.ExportBundle.model_validate(data).candidates[0].duplicate_signal_suppressed


def test_checked_in_schema_and_mapping_match_runtime():
    root = Path(__file__).resolve().parents[1]
    assert json.loads((root/"docs/contracts/MT5_FUNNEL_EXPORT_V1.schema.json").read_text()) == mt5.ExportBundle.model_json_schema()
    assert json.loads((root/"docs/contracts/MT5_FUNNEL_EXPORT_V1.mapping.json").read_text())["observations"] == mt5.observation_catalog()


def test_optional_unreached_audit_does_not_create_a_decision():
    data = fixture_payload()
    data["events"].pop(2)
    for event in data["events"][2:]:
        event["sequence_no"] -= 1
        event["event_id"] = mt5.logical_event_id(event["run_id"], event["candidate_id"], event["sequence_no"])
    data["candidates"][0]["terminal_sequence_no"] -= 1
    result = mt5.project_contract(mt5.ExportBundle.model_validate(data))
    assert len(result["candidates"]) == 1
    assert all(e.output != "UNREACHED" for e in result["observations"])


def test_margin_calculation_unavailability_is_never_fabricated_failure():
    data = fixture_payload(terminal="CLOSED")
    margin = next(e for e in data["events"] if e["rule_id"] == "MARGIN_CHECK")
    margin["state"] = "NOT_EVALUABLE"
    margin["reason_code"] = "MARGIN_CALC_UNAVAILABLE"
    result = mt5.project_contract(mt5.ExportBundle.model_validate(data))
    assert result["executions"][0].status.value == "CLOSED"
    assert all(r.rule_id != "MARGIN_CHECK" for s in result["candidates"][0].stage_results for r in s.rule_results)


def test_captured_enabled_margin_cannot_be_declared_disabled():
    data = fixture_payload()
    data["events"][-1]["state"] = "DISABLED"
    with pytest.raises(ValueError, match="enabled in the captured"):
        mt5.ExportBundle.model_validate(data)


def test_disabled_optional_atr_has_no_measured_features():
    data = fixture_payload()
    definition = mt5.observation_catalog()["SL_ATR_FLOOR"]
    e = deepcopy(data["events"][-1])
    e.update(rule_id="SL_ATR_FLOOR", rule_sha256=definition["rule_sha256"],
             semantic_phase=definition["semantic_phase"], state="DISABLED", sequence_no=e["sequence_no"]+1)
    e["event_id"] = mt5.logical_event_id(e["run_id"], e["candidate_id"], e["sequence_no"])
    data["events"].append(e)
    data["candidates"][0]["terminal_sequence_no"] += 1
    assert mt5.ExportBundle.model_validate(data).events[-1].state == "DISABLED"


def test_multiple_candidates_share_one_global_chronology():
    first, second = fixture_payload(), fixture_payload(0,0,"REJECTED")
    offset = first["candidates"][0]["terminal_sequence_no"]
    c = second["candidates"][0]
    c.update(candidate_id="candidate-2", registration_sequence_no=c["registration_sequence_no"]+offset,
             terminal_sequence_no=c["terminal_sequence_no"]+offset)
    for e in second["events"]:
        e.update(candidate_id="candidate-2", sequence_no=e["sequence_no"]+offset)
        e["event_id"] = mt5.logical_event_id(e["run_id"], e["candidate_id"], e["sequence_no"])
    first["candidates"] += second["candidates"]
    first["events"] += second["events"]
    first["manifest"]["registered_candidate_ids"] = ["candidate-1", "candidate-2"]
    first["manifest"]["registered_candidate_ids_sha256"] = sha256_json(["candidate-1", "candidate-2"])
    result = mt5.project_contract(mt5.ExportBundle.model_validate(first))
    assert len(result["candidates"]) == 2
    assert len({c.candidate_id for c in result["candidates"]}) == 2
    assert len(result["executions"]) == 1


def diagnostic_example():
    """Four synthetic opportunities: rejection, fallback, sweep, suppression."""
    from ag_edgelab.analytics.branching import compute_branching_analytics
    payloads = [fixture_payload(0, 0, "REJECTED"), fixture_payload(0, 1),
                fixture_payload(-1, 0), fixture_payload(0, 0, "SUPPRESSED")]
    # A no-signal branch return has no selected direction; actual attempted rule
    # directions remain identifiable independently of that terminal selection.
    payloads[0]["events"][0].update(state="FAIL", direction="LONG", reason_code="SYNTHETIC_H1_REJECT")
    payloads[0]["events"][2].update(state="FAIL", direction="SHORT", reason_code="SYNTHETIC_EMA_REJECT")
    payloads[3]["events"] = []
    payloads[3]["candidates"][0].update(entry_gate_passed=False, terminal_sequence_no=2)
    projections = []
    for i, data in enumerate(payloads):
        run_id = f"synthetic-diagnostic-{i}"
        data["manifest"]["run_id"] = run_id
        for record in data["candidates"] + data["events"]:
            record["run_id"] = run_id
        for event in data["events"]:
            event["event_id"] = mt5.logical_event_id(run_id, event["candidate_id"], event["sequence_no"])
        projections.append(mt5.project_contract(mt5.ExportBundle.model_validate(data)))
    runs = tuple(run for projection in projections for run in projection["diagnostic_runs"])
    return projections, compute_branching_analytics(runs)


def test_rejected_and_fallback_populations_use_existing_branching_analytics():
    projections, stats = diagnostic_example()
    nodes = {n.node_id: n for n in stats.node_stats}
    assert stats.candidate_n == 4  # one opportunity each, across attempted branches
    expected = {
        "SWEEP_PATH:LONG:H1_TREND": (2, 1, 1),
        "SWEEP_PATH:SHORT:H1_TREND": (1, 1, 0),
        "CONFLUENCE_PATH:SHORT:EMA_ALIGNMENT": (1, 0, 1),
        "CONFLUENCE_PATH:LONG:EMA_ALIGNMENT": (1, 1, 0),
        "SWEEP_PATH:NONE:SWEEP_REJECTION": (1, 0, 1),
        "CONFLUENCE_PATH:NONE:CONFLUENCE_CONFIRMATION": (1, 0, 1),
        "SWEEP_PATH:LONG:SWEEP_REJECTION": (1, 0, 1),
        "CONFLUENCE_PATH:LONG:CONFLUENCE_CONFIRMATION": (1, 1, 0),
    }
    for node, counts in expected.items():
        row = nodes[node]
        assert (row.input_n, row.passed_or_routed_n, row.rejected_n) == counts
    # Sweep success leaves confluence UNREACHED; it does not create a short input.
    assert "CONFLUENCE_PATH:SHORT:CONFLUENCE_CONFIRMATION" not in nodes
    assert projections[3]["diagnostic_runs"][0].events == ()
    assert len(projections[0]["diagnostic_runs"][0].events) == 4
    assert not projections[0]["candidates"][0].stage_results  # documented Boolean adapter gap
    fallback = projections[1]
    assert all(s.passed for s in fallback["candidates"][0].stage_results)
    assert any(e.outcome == "FAIL" for e in fallback["diagnostic_runs"][0].events)
    assert stats.trade_count == 0 and stats.expectancy_r is None
    assert all(n.fail_future_expectancy_r is None and n.pass_future_expectancy_r is None
               and n.terminal_trade_n == 0 for n in stats.node_stats)
    assert all(p["counterfactual_returns"] is None for p in projections)
    assert projections[0]["executions"] == ()


@pytest.mark.parametrize("reason,features", [
    ("INVALID_SL_DISTANCE", {"slDist": 0.01, "point": 0.01}),
    ("SL_BELOW_BROKER_MINIMUM", {"slDist": 0.02, "point": 0.01, "minAllowedDist": 0.03}),
])
def test_both_source_geometry_reasons_survive_projection(reason, features):
    data = fixture_payload(risk_failure="STOP_GEOMETRY", terminal="REJECTED")
    geometry = next(e for e in data["events"] if e["rule_id"] == "STOP_GEOMETRY")
    geometry.update(reason_code=reason, features=features, feature_asof_utc=geometry["time"]["utc"])
    result = mt5.project_contract(mt5.ExportBundle.model_validate(data))
    stage = next(s for s in result["candidates"][0].stage_results if s.stage.value == "GEOMETRY")
    assert len(stage.rule_results) == 1
    assert stage.rule_results[0].failure_reason == reason
    assert stage.rule_results[0].rejection_code == reason
    observation = next(e for e in result["observations"] if e.node_id.endswith(":STOP_GEOMETRY"))
    assert json.loads(observation.input_json)["mt5_provenance"]["reason_code"] == reason
    assert json.loads(observation.input_json)["observed_features"] == features
    assert len([e for e in result["diagnostic_runs"][0].events if e.node_id.startswith("SHARED:")]) == 1
    assert result["executions"] == ()
