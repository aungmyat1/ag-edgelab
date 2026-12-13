"""Research packaging and hostile journal regressions; not MQL runtime parity."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / 'config/research/p1485_volspread'
spec = importlib.util.spec_from_file_location('p1485_audit', ROOT / 'audit_run.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def journal():
    lines = []
    for tf in ('PERIOD_M5', 'PERIOD_M15', 'OTHER'):
        n = int(tf == 'PERIOD_M5')
        lines.append(f'VOLSPREAD_V1 tf={tf} candidates_seen={n} passed={n} '
                     'rej_low_atr=0 rej_low_range=0 rej_high_range=0 rej_spread_ratio=0 '
                     'eval_errors=0 bypassed=0 overlap=0 closure=PASS')
    lines += ['VOLSPREAD_MASK tf=PERIOD_M5 mask=0 count=1',
              'VOLSPREAD_LIFECYCLE handles_created=1 release_requests=1 logical_alive_after=0']
    return '\n'.join(lines)


def test_complete_counter_audit_is_only_diagnostic():
    result = audit.audit_text(journal())
    assert result['status'] == 'PASS_DIAGNOSTICS_ONLY'
    assert result['economic_verdict'] == 'NOT_ESTIMABLE'


@pytest.mark.parametrize('suffix', [
    'real ticks discarded for 1123 minutes, every tick generation used',
    'no real ticks available',
])
def test_model4_fallback_must_not_be_admitted(suffix):
    assert audit.audit_text(journal() + '\n' + suffix)['status'] == 'FAIL_OR_INCOMPLETE'


@pytest.mark.parametrize('before,after', [
    ('passed=1', 'passed=2'),
    ('release_requests=1', 'release_requests=0'),
    ('count=1', 'count=2'),
    ('overlap=0', 'overlap=1'),
    ('mask=0', 'mask=8'),
    ('candidates_seen=1 passed=1', 'candidates_seen=0 passed=0'),
])
def test_false_success_and_population_errors_rejected(before, after):
    assert audit.audit_text(journal().replace(before, after))['status'] == 'FAIL_OR_INCOMPLETE'


def test_duplicate_run_and_negative_counts_rejected():
    with pytest.raises(ValueError):
        audit.audit_text(journal() + '\n' + journal())
    with pytest.raises(ValueError):
        audit.audit_text(journal().replace('passed=1', 'passed=-1'))


def test_ablation_sets_preserve_every_parent_parameter():
    parent = ROOT.parent / 'mt5_scalping_backtest/m5_v1432/m5_v1432_candidate.set'
    def params(path):
        return dict(line.split('=', 1) for line in path.read_text(encoding='utf-16').splitlines()
                    if '=' in line and not line.startswith(';'))
    seed = params(parent)
    extras = {'InpUseVolSpreadFilter', 'InpMinAtrPrice', 'InpMinRangeToAtr',
              'InpMaxRangeToAtr', 'InpMaxSpreadToSlPct'}
    for arm in 'ABCD':
        values = params(ROOT / f'run_{arm}.set')
        assert {k: v for k, v in values.items() if k not in extras} == seed
        assert values['InpMagicAuto'].split('||')[0] == '20261266'
        assert values['InpTimeframe'].split('||')[0] == '5'


def test_entry_hook_and_live_execution_guards():
    source = (ROOT / 'PivotEmaRsiScalper_v1485_VolSpreadResearch.mq5').read_text()
    tick = source.split('void OnTick()', 1)[1].split('void ProcessAutoEntry()', 1)[0]
    assert tick.index('ResearchContextAllowed') < tick.index('ManagePendingLimits();')
    assert tick.index('ManagePendingLimits();') < tick.index('ManageOpenPositions();') < tick.index('ProcessAutoEntry();')
    assert source.count('if(!ResearchFilterAllows(candidateTick,') == 3
    assert 'magicNumber!=20261266' in source
    assert 'InpTimeframe!=PERIOD_M5' in source
    assert 'MQLInfoInteger(MQL_FORWARD)' in source
    assert source.count('ResearchPositionModify(ticket,') == 4
    assert 'if(evaluated && !pass && why=="spread_ratio") retryable=true;' in source
    assert 'if(!SymbolInfoTick(_Symbol,candidateTick)' in source
