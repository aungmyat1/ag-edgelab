import csv
from decimal import Decimal
import json

import pytest

from ag_edgelab.data.fingerprint import sha256_file
from ag_edgelab.diagnostics.backtestloop import IntakeError
from ag_edgelab.diagnostics.lsr_pinning import (
    BAR_COLUMNS, TICK_COLUMNS, audit_m1, audit_ticks, coverage, inspect_inputs, utc_time,
)


def write_csv(path, fields, rows):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.writer(stream)
        writer.writerow(fields)
        writer.writerows(rows)
    return path


BAR = ['2025-01-01T00:00:00Z', '100', '101', '99', '100', '2', '', '10']
TICK = ['2025-01-01T00:00:00.001Z', '100', '100.10', '0', '0']


def test_duplicate_bar_is_reported_without_repair(tmp_path):
    path = write_csv(tmp_path/'m1.csv', BAR_COLUMNS, [BAR, BAR])
    before = sha256_file(path)
    report, minutes = audit_m1(path)
    assert report['rows'] == 2 and report['duplicate_bar_timestamps'] == 1
    assert not report['bar_timestamp_uniqueness_pass'] and len(minutes) == 1
    assert sha256_file(path) == before


def test_same_timestamp_different_quotes_and_identical_ticks_preserved(tmp_path):
    changed = TICK.copy()
    changed[2] = '100.20'
    path = write_csv(tmp_path/'ticks.csv', TICK_COLUMNS, [TICK, changed, changed])
    report, _ = audit_ticks(path)
    assert report['rows'] == 3
    assert report['additional_ticks_sharing_timestamp'] == 2
    assert report['repeated_payloads_at_same_timestamp'] == 1
    assert not report['deduplication_performed']


@pytest.mark.parametrize('row', [
    ['2025-01-01T00:00:01Z', *BAR[1:]],
    [BAR[0], '102', *BAR[2:]],
    [BAR[0], *BAR[1:4], '102', *BAR[5:]],
    [BAR[0], 'NaN', *BAR[2:]],
    [BAR[0], '0', *BAR[2:]],
])
def test_invalid_bars_fail_closed(tmp_path, row):
    path = write_csv(tmp_path/'bars.csv', BAR_COLUMNS, [row])
    with pytest.raises(IntakeError): audit_m1(path)


@pytest.mark.parametrize('row', [
    [TICK[0], '101', '100', '0', '0'],
    [TICK[0], '', '100', '0', '0'],
    [TICK[0], '100', 'Infinity', '0', '0'],
    [TICK[0], '100', '100.1', '0', '-1'],
    ['2025-01-01T00:00:00.000001Z', *TICK[1:]],
])
def test_invalid_ticks_fail_closed(tmp_path, row):
    path = write_csv(tmp_path/'ticks.csv', TICK_COLUMNS, [row])
    with pytest.raises(IntakeError): audit_ticks(path)


def test_nonmonotonic_ticks_rejected(tmp_path):
    later = TICK.copy()
    later[0] = '2025-01-01T00:01:00Z'
    path = write_csv(tmp_path/'ticks.csv', TICK_COLUMNS, [later, TICK])
    with pytest.raises(IntakeError, match='out of order'): audit_ticks(path)


@pytest.mark.parametrize('value', ['2025-01-01T00:00:00', '2025-01-01T00:00:00+02:00'])
def test_clock_is_not_guessed(value):
    with pytest.raises(IntakeError, match='UTC'): utc_time(value)


def test_quote_tick_size_can_differ_from_point(tmp_path):
    path = write_csv(tmp_path/'ticks.csv', TICK_COLUMNS, [TICK])
    report, _ = audit_ticks(path, Decimal('0.05'))
    assert report['tick_grid_checked']  # not assumed equal to 0.01 from digits
    with pytest.raises(IntakeError, match='tick grid'): audit_ticks(path, Decimal('0.03'))


def test_optional_absence_does_not_become_zero(tmp_path):
    path = write_csv(tmp_path/'m1.csv', BAR_COLUMNS, [BAR])
    report, _ = audit_m1(path)
    assert report['missing_optional_observations']['real_volume'] == 1
    assert not report['tick_grid_checked']


def test_declared_quote_sessions_prevent_assumed_24_7_gaps():
    minutes = {utc_time('2025-01-01T00:00:00Z'), utc_time('2025-01-01T02:00:00Z')}
    windows = [{'start': '2025-01-01T00:00:00Z', 'end_exclusive': '2025-01-01T00:01:00Z'},
               {'start': '2025-01-01T02:00:00Z', 'end_exclusive': '2025-01-01T02:01:00Z'}]
    report = coverage(minutes, {min(minutes)}, windows)
    assert report['expected_quote_minutes'] == 2
    assert report['missing_m1_minutes'] == 0
    assert report['expected_minutes_without_ticks'] == 1
    assert report['real_tick_fraction_in_tester'] is None


def test_overlapping_sessions_rejected():
    window = {'start': '2025-01-01T00:00:00Z', 'end_exclusive': '2025-01-01T00:01:00Z'}
    with pytest.raises(IntakeError, match='overlap'): coverage(set(), set(), [window, window])


def template(tmp_path):
    path = tmp_path/'environment.json'
    value = {'schema': 'LSR_ENVIRONMENT_PIN_TEMPLATE_V1', 'specification': {'tick_size': None},
             'cost_model': {'commission_rates': None}, 'history': {'m1_path': None, 'tick_path': None},
             'tester_ini': {'path': None}, 'cost_settings': {'path': None}}
    path.write_text(json.dumps(value))
    return path, value


def test_empty_pins_stay_blocked_without_fabricated_data(tmp_path):
    path, _ = template(tmp_path)
    result = inspect_inputs(path, tmp_path)
    assert 'cost_model.commission_rates' in result['missing_fields']
    assert result['data'] == {} and not result['pin_generation_allowed']
    assert not result['smoke_allowed'] and not result['evidence_admitted']


def test_history_path_cannot_escape_selected_root(tmp_path):
    path, value = template(tmp_path)
    value['history']['m1_path'] = '../outside.csv'
    path.write_text(json.dumps(value))
    with pytest.raises(IntakeError, match='escapes'): inspect_inputs(path, tmp_path)


def test_declared_history_hash_mismatch_rejected(tmp_path):
    write_csv(tmp_path/'m1.csv', BAR_COLUMNS, [BAR])
    path, value = template(tmp_path)
    value['history'].update(m1_path='m1.csv', m1_sha256='a'*64)
    path.write_text(json.dumps(value))
    with pytest.raises(IntakeError, match='differs'): inspect_inputs(path, tmp_path)
