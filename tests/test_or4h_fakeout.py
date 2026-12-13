import importlib.util
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[1]/'config/research/or4h_fakeout'
spec=importlib.util.spec_from_file_location('or4h_audit',ROOT/'audit_log.py')
audit=importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)


def journal():
    return '\n'.join(['OR4H_SELFTEST PASS cases=9','OR4H_RANGE session=2026.08.01 low=90 high=110 bars=48',
       'OR4H_SIGNAL id=1 bar=2026.08.01 side=BUY extreme=95',
       'OR4H_PLAN id=1 entry=100 sl=95 tp=110 lots=0.1 planned_risk=49 budget=50 spread_pct=10 tightened=0',
       'OR4H_END id=1 reason=REQUEST_ACCEPTED request_called=1 api_bool=1 retcode=10009 order=1 deal=2',
       'OR4H_SUMMARY candidates=1 terminals=1 requests=1 accepted=1 ranges=1'])


def test_encoding_and_capture_closure():
    for encoding in ('utf-16','utf-8-sig'):
        assert audit.audit(audit.decode(journal().encode(encoding)))['status']=='PASS_RECORDED_CLOSURE'


@pytest.mark.parametrize('before,after',[
    ('planned_risk=49','planned_risk=51'),('spread_pct=10','spread_pct=13'),
    ('sl=95','sl=105'),('retcode=10009','retcode=10006'),('terminals=1','terminals=2'),
    ('OR4H_SELFTEST PASS cases=9','OR4H_SELFTEST FAIL'),('OR4H_END id=1','OR4H_END id=2')])
def test_capture_contradictions_fail_closed(before,after):
    with pytest.raises(ValueError): audit.audit(journal().replace(before,after))


def test_rejection_does_not_get_invented_broker_fields():
    text=journal().replace('OR4H_PLAN id=1 entry=100 sl=95 tp=110 lots=0.1 planned_risk=49 budget=50 spread_pct=10 tightened=0\n','')
    text=text.replace('reason=REQUEST_ACCEPTED request_called=1 api_bool=1 retcode=10009 order=1 deal=2',
                      'reason=SPREAD_TO_STOP request_called=0 api_bool=0 retcode=0 order=0 deal=0')
    text=text.replace('requests=1 accepted=1','requests=0 accepted=0')
    assert audit.audit(text)['counts']['accepted']==0
    with pytest.raises(ValueError): audit.audit(text.replace('order=0','order=9'))


def test_source_boundaries_and_supplier_retained():
    source=(ROOT/'OR4H_Fakeout_Research_v100.mq5').read_text()
    assert 'MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_OPTIMIZATION)' in source
    assert 'if(count!=48)' in source and 'bars[k].time!=sessionStart+k*300' in source
    assert 'bar.time<sessionStart+14400' in source
    assert source.index('lastBar=forming')<source.index('if(Occupied())')
    assert 'MathMax(minLot, lots)' not in source
    assert 'trade.PositionClosePartial' not in source
    assert (ROOT/'supplier_original.mq5.txt').read_text().startswith('//+')
