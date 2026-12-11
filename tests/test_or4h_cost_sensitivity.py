import importlib.util
from pathlib import Path
from decimal import Decimal as D
import pytest

ROOT=Path(__file__).resolve().parents[1]/'config/research/or4h_fakeout'
spec=importlib.util.spec_from_file_location('or4h_costs',ROOT/'check_btcusd_costs.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_spread_units_and_geometry():
    result=module.spread_diagnostic({'point':'.01','tick_size':'.01','tick_value_usd_per_lot':'.01'},
        lots='.1',spread_points=1200,stop_distance=150)
    assert D(result['spread_usd'])==D('1.2')
    assert D(result['spread_to_stop_ratio'])==D('.08')
    assert result['passes_12pct_geometry_gate']


def test_swap_360_and_legitimate_zero():
    spec={'swap_mode':'INTEREST_CURRENT','contract_size_btc':1,'swap_long_pct':-20,'swap_short_pct':0}
    events=[{'rollover_time_broker':'2026.09.04 00:00','price_usd':50000,'multiplier':3}]
    assert D(module.financing_events(spec,side='LONG',lots='.1',events=events)['signed_swap_usd'])==D(-25)/3
    assert D(module.financing_events(spec,side='SHORT',lots='.1',events=events)['signed_swap_usd'])==0
    del spec['swap_short_pct']
    with pytest.raises(ValueError):module.financing_events(spec,side='SHORT',lots='.1',events=events)


def test_no_double_counting_or_absolute_cost_credit():
    row={'trade_id':'1','spread_delta_usd':0,'commission_delta_usd':0,'slippage_delta_usd':0,'financing_cost_delta_usd':0}
    result=module.fixed_population_incremental([row],expected_positions=1)
    assert D(result['adjusted_net_usd'])==D('319.66')
    row['financing_cost_delta_usd']=-2
    assert D(module.fixed_population_incremental([row],expected_positions=1)['adjusted_net_usd'])==D('321.66')
    row['commission_delta_usd']=None
    with pytest.raises(ValueError):module.fixed_population_incremental([row],expected_positions=1)


@pytest.mark.parametrize('point,stop',[(0,100),('.01',0),('NaN',100)])
def test_invalid_geometry_rejected(point,stop):
    with pytest.raises(ValueError):module.spread_diagnostic({'point':point,'tick_size':'.01','tick_value_usd_per_lot':'.01'},lots='.1',spread_points=1200,stop_distance=stop)


def test_population_identity_required():
    with pytest.raises(ValueError):module.fixed_population_incremental([])
