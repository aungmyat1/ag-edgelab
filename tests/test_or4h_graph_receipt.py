import importlib.util
from pathlib import Path
import pytest

s = importlib.util.spec_from_file_location('graph', Path(__file__).parents[1]/'scripts/or4h_graph_receipt.py')
m = importlib.util.module_from_spec(s)
s.loader.exec_module(m)


def sample():
    return '\t'.join(m.HEADER)+'\n2026.08.01 00:00\t10000.00\t10000.00\t0.0000\n2026.08.01 00:00\t10000.00\t9999.00\t1.0000\n'


def test_utf16_tied_minutes_preserved_not_per_tick():
    r = m.inspect(sample().encode('utf-16'))
    assert r['point_count'] == 2 and r['same_minute_adjacent_points'] == 1
    assert r['direct_order_calc_margin'] is None


@pytest.mark.parametrize('old,new', [('9999.00','NaN'), ('1.0000','-1'),
                                    ('<EQUITY>','<PROFIT>'),
                                    ('2026.08.01 00:00\t10000.00\t9999','2026.07.31 00:00\t10000.00\t9999')])
def test_invalid_export_fails(old,new):
    with pytest.raises(ValueError):
        m.inspect(sample().replace(old,new).encode())
