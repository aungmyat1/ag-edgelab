import ast
import importlib.util
from pathlib import Path
import pytest

ROOT=Path(__file__).resolve().parents[1]/'config/research/or4h_fakeout'
spec=importlib.util.spec_from_file_location('or4h_history',ROOT/'diagnose_readonly_history.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def test_failed_query_is_not_absence():
    assert module.summarize_ticks(None,10,20)=={'status':'API_ERROR','count':None}
    assert module.summarize_ticks([],10,20)['status']=='EMPTY_RESPONSE_NOT_RETENTION_PROOF'


def test_timestamp_bounds_and_order_fail_closed():
    assert module.summarize_ticks([{'time':21}],10,20)['status']=='OUT_OF_REQUEST_RANGE'
    assert module.summarize_ticks([{'time':20},{'time':10}],10,20)['status']=='NONCHRONOLOGICAL_RESPONSE'


def test_invalid_quotes_do_not_enter_spread_distribution():
    rows=[{'time':10,'bid':100,'ask':102},{'time':11,'bid':101,'ask':105},
          {'time':12,'bid':float('nan'),'ask':102},{'time':13,'bid':100,'ask':float('inf')}]
    result=module.summarize_ticks(rows,10,20)
    assert result['count']==4 and result['valid_bid_ask_quotes']==2
    assert result['spread_price_units']['median']==3


def test_native_API_surface_is_read_only():
    tree=ast.parse((ROOT/'diagnose_readonly_history.py').read_text(encoding='utf-8'))
    calls={node.func.attr for node in ast.walk(tree) if isinstance(node,ast.Call)
           and isinstance(node.func,ast.Attribute) and isinstance(node.func.value,ast.Name)
           and node.func.value.id=='mt5'}
    assert calls<={'initialize','last_error','terminal_info','account_info','symbol_info','symbol_info_tick',
                   'copy_rates_range','copy_ticks_range','shutdown'}


def test_explicit_research_controls_confirmed():
    assert module.research_guards_confirmed({'terminal':{'trade_allowed':False,'tradeapi_disabled':True,'dlls_allowed':False}})


@pytest.mark.parametrize('field,value',[('trade_allowed',True),('trade_allowed',None),
    ('tradeapi_disabled',False),('tradeapi_disabled',None),('dlls_allowed',True),('dlls_allowed',None)])
def test_missing_or_unsafe_guard_never_passes(field,value):
    flags={'trade_allowed':False,'tradeapi_disabled':True,'dlls_allowed':False}
    flags[field]=value
    assert not module.research_guards_confirmed({'terminal':flags})
