import importlib.util
from pathlib import Path
from decimal import Decimal as D
import pytest
import ast

ROOT=Path(__file__).resolve().parents[1]/'config/research/or4h_fakeout'
def load(name):
    s=importlib.util.spec_from_file_location(name,ROOT/(name+'.py'));m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
audit=load('recover_baseline_spreads');sensitivity=load('baseline_spread_sensitivity')


def test_entry_log_rounding_unique_grid_recovery():
    result=audit.recover_entry_spread('1000','800','8.50000000')
    assert D(result['spread_price'])==17
    assert audit.recover_entry_spread('1000000000','0','1.00000000')['spread_price'] is None


def test_exit_candidates_keep_ambiguity():
    rows=[{'time':10,'bid':100,'ask':117},{'time':10,'bid':100,'ask':118},{'time':11,'bid':100,'ask':200}]
    result=audit.exit_candidates(rows,'LONG','100',10)
    assert result['fill_price_matches']==2
    assert result['matching_spread_min']=='17.00' and result['matching_spread_max']=='18.00'
    assert audit.exit_candidates(rows,'SHORT','117',10)['fill_price_matches']==1


def test_spread_delta_not_total_cost_or_fake_live_slippage():
    trades=[{'trade_id':'a','volume':'.1','planned_risk_usd':'50','net_pnl_usd':'10'}]
    quotes={'a':{'conditional_roundtrip_spread_usd_interval':['1.7','1.7']}}
    result=sensitivity.evaluate(trades,quotes,'17.11')
    assert D(result['extra_spread_only_usd'])==D('.011')
    assert D(result['remaining_cash_before_additional_execution_costs'])==D('9.989')
    assert result['execution_cost_bound'] is None
    quotes['a']['conditional_roundtrip_spread_usd_interval']=['1.7','1.8']
    with pytest.raises(ValueError):sensitivity.evaluate(trades,quotes,'17.11')


@pytest.mark.parametrize('name',['recover_baseline_spreads','capture_live5_spread_week','capture_live5_execution_reference'])
def test_new_capture_surface_is_read_only(name):
    tree=ast.parse((ROOT/(name+'.py')).read_text(encoding='utf-8'))
    calls={n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call)
           and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='mt5'}
    assert calls<={'initialize','last_error','terminal_info','account_info','symbol_info','symbol_info_tick',
        'copy_ticks_range','history_deals_get','history_orders_get','shutdown'}
