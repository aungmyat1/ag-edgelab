"""Regression checks for misleading saved M5 research evidence."""
import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    'm5audit', Path(__file__).resolve().parents[1] / 'scripts/audit_m5_spec_a.py')
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


def test_gate_capture_is_bar_count_not_matching_line_count():
    assert AUDIT.gate_counts(['UTC gate summary: blocked_new_entry_bars=49424']) == {
        'summary_lines': 1, 'blocked_bars': 49424, 'ambiguous': False}


def test_missing_gate_summary_is_unknown_not_zero():
    assert AUDIT.gate_counts([])['blocked_bars'] is None


def test_multiple_summaries_are_not_silently_summed():
    result = AUDIT.gate_counts(['UTC gate summary: blocked_new_entry_bars=3'] * 2)
    assert result['ambiguous'] and result['blocked_bars'] is None


def test_inputs_read_effective_value_not_optimizer_bounds(tmp_path):
    path = tmp_path / 'tester.set'
    path.write_text('InpMagicAuto=20261266||20261206||1||202612060||N\n', encoding='utf-16')
    assert AUDIT.inputs(path) == {'InpMagicAuto': '20261266'}


def test_duplicate_effective_inputs_fail_closed(tmp_path):
    path = tmp_path / 'bad.set'
    path.write_text('InpRiskPct=.5\nInpRiskPct=1\n')
    with pytest.raises(ValueError, match='Duplicate'):
        AUDIT.inputs(path)


def test_log_block_does_not_mix_next_run(tmp_path):
    path = tmp_path / 'tester.log'
    path.write_text('a\tb\t12:25:32.034\td\tEA started with input\n'
                    'a\tb\t12:25:33.000\td\tcontrol\n'
                    'a\tb\t12:25:48.016\td\tEA started with input\n'
                    'a\tb\t12:25:49.000\td\tcandidate\n', encoding='utf-16')
    rows = AUDIT.m5_log_block(path, '12:25:32.034')
    assert rows == ['EA started with input', 'control']


def test_missing_run_block_rejected(tmp_path):
    path = tmp_path / 'tester.log'
    path.write_text('a\tb\tother\td\tEA started with input\n')
    with pytest.raises(ValueError, match='missing'):
        AUDIT.m5_log_block(path, '12:25:32.034')
