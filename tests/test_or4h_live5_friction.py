import importlib.util
from pathlib import Path
from decimal import Decimal as D
import pytest

ROOT=Path(__file__).resolve().parents[1]/'config/research/or4h_fakeout'
spec=importlib.util.spec_from_file_location('live5_friction',ROOT/'live5_friction.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def fixture():
    trades=[{'trade_id':'one','volume':'.1','planned_risk_usd':'50','net_pnl_usd':'10','commission_usd':'0','swap_usd':'-2'}]
    assumptions={'one':{'contract_size_btc':1,'live_entry_spread_per_btc':'17.11','live_exit_spread_per_btc':'17.11',
        'embedded_roundtrip_spread_usd':'1.711','embedded_slippage_usd':'0','extra_slippage_usd':'0',
        'target_commission_roundtrip_usd':'0','extra_financing_cost_usd':'0'}}
    return trades,assumptions


def test_matching_spread_not_charged_twice():
    trades,a=fixture()
    assert D(module.evaluate_scenario(trades,a,1)['adjusted_net_usd'])==10
    assert D(module.evaluate_scenario(trades,a,'1.5')['adjusted_net_usd'])==D('8.1445')


def test_each_fill_half_spread_and_conservative_no_credit():
    trades,a=fixture();a['one']['live_entry_spread_per_btc']='20';a['one']['live_exit_spread_per_btc']='40'
    assert D(module.evaluate_scenario(trades,a,1)['extra_cash_cost_usd'])==D('1.289')
    a['one']['live_entry_spread_per_btc']='1';a['one']['live_exit_spread_per_btc']='1'
    assert D(module.evaluate_scenario(trades,a,1)['extra_cash_cost_usd'])==0


@pytest.mark.parametrize('field',['embedded_roundtrip_spread_usd','embedded_slippage_usd','extra_slippage_usd',
    'target_commission_roundtrip_usd','extra_financing_cost_usd'])
def test_unknown_cost_never_becomes_zero(field):
    trades,a=fixture();a['one'][field]=None
    with pytest.raises(ValueError):module.evaluate_scenario(trades,a,1)


def test_population_and_nonfinite_rejected():
    trades,a=fixture()
    with pytest.raises(ValueError):module.evaluate_scenario(trades,{},1)
    with pytest.raises(ValueError):module.evaluate_scenario(trades,a,'NaN')


def test_logger_nontrading_surface_and_session_rollover():
    code=(ROOT/'telemetry/BTCUSD_Spread_Session_Logger.mq5').read_text()
    for token in ('OrderSend','OrderCheck','CTrade','SymbolSelect','ShellExecute','WebRequest','EventSetTimer'):
        assert token not in code
    assert 'if(ts<start)start-=86400' in code
    assert 'FileIsExist(path)' in code and 'if(!ContextValid())return rates_total' in code
