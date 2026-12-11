import importlib.util
from datetime import datetime
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / 'config/research/p1487_server_weekday'
spec = importlib.util.spec_from_file_location('weekend_attribution', ROOT / 'analyze_weekends.py')
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)


@pytest.mark.parametrize('stamp,weekend', [
    ('2026.08.22 02:59:59', False),  # Friday UTC, Saturday broker
    ('2026.08.22 03:00:00', True),
    ('2026.08.24 02:59:59', True),  # Sunday UTC, Monday broker
    ('2026.08.24 03:00:00', False),
    ('2026.01.03 01:59:59', False),
    ('2026.01.03 02:00:00', True),
])
def test_utc_weekend_boundaries(stamp, weekend):
    assert (analysis.server_to_utc(stamp, 2, True).weekday() >= 5) == weekend


@pytest.mark.parametrize('stamp,weekend', [
    ('2026.08.21 23:59:59', False),
    ('2026.08.22 00:00:00', True),
    ('2026.08.23 23:59:59', True),
    ('2026.08.24 00:00:00', False),
    ('2026.01.03 00:00:00', True),
    ('2026.01.05 00:00:00', False),
])
def test_server_calendar_boundaries(stamp, weekend):
    d = capture()
    d['round_trips'][0].update(entry_time=stamp, exit_time=stamp)
    result = analysis.analyze(d)
    assert result['clock_basis'] == 'BROKER_SERVER'
    assert bool(result['weekend']['trades']) == weekend


def test_server_basis_does_not_subtract_dst_offset():
    d = capture()
    d['round_trips'][0].update(entry_time='2026.08.22 01:30:00', exit_time='2026.08.22 01:30:00')
    server = analysis.analyze(d)
    utc = analysis.analyze(d, time_basis='utc_model')
    assert server['weekend']['trades'] == 1
    assert utc['weekend']['trades'] == 0
    assert not server['rows'][0]['entry_classification_time'].endswith('Z')


def capture():
    return {'round_trips': [
        {'entry_time': '2026.08.23 16:41:13', 'exit_time': '2026.08.23 17:07:39',
         'profit': '-49.61', 'commission': '-1', 'swap': '-0.25'}],
        'deals': [{'type': 'buy', 'profit': '0', 'commission': '-1', 'swap': '0'},
                  {'type': 'sell', 'profit': '-49.61', 'commission': '0', 'swap': '-0.25'}]}


def test_costs_included_without_claiming_counterfactual():
    result = analysis.analyze(capture())
    assert result['weekend']['reported_pnl_usd'] == -50.86
    assert result['weekday']['trades'] == 0
    assert result['weekday']['profit_factor'] is None
    assert not result['weekday_counterfactual_established']


def test_population_or_money_drift_rejected():
    d = capture()
    d['deals'][1]['profit'] = '-49.60'
    with pytest.raises(ValueError, match='reconcile'):
        analysis.analyze(d)
    d = capture()
    d['open_at_end'] = [1]
    with pytest.raises(ValueError, match='open'):
        analysis.analyze(d)


def test_pair_changes_only_weekday_switch():
    def read(name):
        return dict(line.split('=', 1) for line in (ROOT / name).read_text(encoding='utf-16').splitlines()
                    if '=' in line and not line.startswith(';'))
    before = read('ALL_DAYS.set')
    after = read('WEEKDAYS.set')
    assert {k for k in before if before[k] != after[k]} == {'InpWeekdaysOnlyServer'}
    assert before['InpUseVolSpreadFilter'] == after['InpUseVolSpreadFilter'] == 'false'
    assert before['InpUtcGateEnable'] == after['InpUtcGateEnable'] == 'true'
    all_24 = read('ALL_DAYS_24H.set')
    weekdays_24 = read('WEEKDAYS_24H.set')
    assert {k for k in all_24 if all_24[k] != weekdays_24[k]} == {'InpWeekdaysOnlyServer'}
    assert {k for k in before if before[k] != all_24[k]} == {'InpUtcGateEnable'}
    assert all_24['InpUtcGateEnable'] == weekdays_24['InpUtcGateEnable'] == 'false'


def test_management_before_submission_gate_and_safe_templates():
    source = (ROOT / 'PivotEmaRsiScalper_v1487_WeekdayResearch.mq5').read_text()
    tick = source.split('void OnTick()', 1)[1].split('void ProcessAutoEntry()', 1)[0]
    assert tick.index('ManagePendingLimits();') < tick.index('ManageOpenPositions();') < tick.index('ProcessAutoEntry();')
    assert source.count('if(!WeekdaySubmissionAllowed(TimeCurrent()))') == 2
    assert 'return IsWeekdayServer(server_now);' in source
    gate = source.split('bool WeekdaySubmissionAllowed', 1)[1].split('bool ResearchContextAllowed', 1)[0]
    assert 'ServerTimeToUtc' not in gate and 'TimeGMT' not in gate and 'TimeLocal' not in gate
    assert 'if(!WeekdayBoundarySelfTest())' in source
    assert '      InpUseVolSpreadFilter)' in source
    assert '!InpUtcGateEnable || InpUseVolSpreadFilter' not in source
    for arm in ['ALL_DAYS', 'WEEKDAYS', 'ALL_DAYS_24H', 'WEEKDAYS_24H']:
        raw = (ROOT / f'{arm}.ini.template').read_bytes()
        assert raw.startswith(b'\xff\xfe')
        text = raw.decode('utf-16')
        assert 'ShutdownTerminal=0' in text and '\r\n' in text
