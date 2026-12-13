import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    'native_cash', Path(__file__).parents[1]/'scripts/or4h_native_cash_receipt.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def rows():
    return [m.HEADERS,
            ['2026.08.01 00:00:00','1','','balance','','','','','0','0','10000','10000',''],
            ['2026.08.02 01:00:00','2','BTCUSD','buy','in','0.1','60000','2','0','0','0','10000','entry'],
            ['2026.08.02 02:00:00','3','BTCUSD','sell','out','0.1','60100','3','0','-1','10','10009','end of test']]


def test_boundary_exit_and_cash_are_preserved():
    r = m.reconcile(rows())
    assert r['net_cash'] == '9'
    assert r['paired_trades'][0]['exit_class'] == 'TESTER_END_OF_TEST_LIQUIDATION'
    assert r['equity_series'] is None and r['planned_risk_r'] is None


@pytest.mark.parametrize('change', ['balance','partial','symbol','duplicate','nonfinite','unpaired', 'malformed_id', 'zero_volume'])
def test_ambiguous_or_corrupt_native_rows_fail(change):
    r = rows()
    if change == 'balance': r[-1][11] = '10010'
    if change == 'partial': r[-1][5] = '0.05'
    if change == 'symbol': r[-1][2] = 'BTCUSD-VIP'
    if change == 'duplicate': r[-1][1] = '2'
    if change == 'nonfinite': r[-1][10] = 'NaN'
    if change == 'unpaired': r = r[:-1]
    if change == 'malformed_id': r[-1][1] = '3a'
    if change == 'zero_volume': r[-1][5] = '0'
    with pytest.raises(ValueError):
        m.reconcile(r)
