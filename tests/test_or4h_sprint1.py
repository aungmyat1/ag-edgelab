import importlib.util
import json
from pathlib import Path
from decimal import Decimal as D

import pytest

ROOT=Path(__file__).resolve().parents[1]/'config/research/or4h_fakeout'
spec=importlib.util.spec_from_file_location('or4h_sprint1',ROOT/'sprint1_gate.py')
gate=importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)
spec=importlib.util.spec_from_file_location('or4h_sprint1_closure',ROOT/'sprint1_closure.py')
closure=importlib.util.module_from_spec(spec); spec.loader.exec_module(closure)


def fixture():
    deals=[{'Time':'2026.08.02 04:15:00','Deal':'2','Order':'2','Symbol':'BTCUSD','Type':'buy',
        'Direction':'in','Volume':'0.22','Price':'100','Profit':'0','Commission':'-1','Swap':'0','Comment':''},
        {'Time':'2026.08.02 05:08:03','Deal':'3','Order':'3','Symbol':'BTCUSD','Type':'sell',
        'Direction':'out','Volume':'0.22','Price':'110','Profit':'10','Commission':'-1','Swap':'-2','Comment':'tp 110'}]
    bindings={'2':('3',{'entry':'100','sl':'95','tp':'110','lots':'0.22','planned_risk':'5','budget':'5'})}
    return deals,bindings


def test_position_cash_costs_and_documented_clock():
    deals,bindings=fixture()
    row=gate.adapt(deals,bindings,offset_hours=3,source_sha='a'*64)[0]
    assert D(row['net_pnl_usd'])==6 and D(row['net_r'])==D('1.2')
    assert row['entry_time_utc']=='2026-08-02T01:15:00+00:00'
    assert row['native_position_id'] is None


@pytest.mark.parametrize('damage',['partial','duplicate','orphan','overlap','risk','volume','geometry','time','unbound'])
def test_bad_pairings_fail_closed(damage):
    deals,bindings=fixture()
    if damage=='partial': deals[1]['Volume']='0.11'
    elif damage=='duplicate': deals[1]['Deal']='2'
    elif damage=='orphan': deals=deals[1:]
    elif damage=='overlap': deals.insert(1,dict(deals[0],Deal='4'))
    elif damage=='risk': bindings['2'][1]['planned_risk']='6'
    elif damage=='volume': bindings['2'][1]['lots']='0.1'
    elif damage=='geometry': bindings['2'][1]['sl']='105'
    elif damage=='time': deals[1]['Time']='2026.08.01 01:00:00'
    elif damage=='unbound': deals[0]['Order']='99'
    with pytest.raises(ValueError): gate.adapt(deals,bindings,offset_hours=3,source_sha='a'*64)


def test_cash_and_R_break_even_are_distinct():
    rows=[{'net_pnl_usd':'10','planned_risk_usd':'10','volume':'1','gross_price_pnl_usd':'10','commission_usd':'0','swap_usd':'0'},
          {'net_pnl_usd':'-5','planned_risk_usd':'20','volume':'2','gross_price_pnl_usd':'-5','commission_usd':'0','swap_usd':'0'}]
    result=gate.economics(rows)
    assert D(result['break_even_incremental_flat_USD_per_position_cash'])==D('2.5')
    assert D(result['break_even_incremental_flat_USD_per_position_R'])==5
    assert D(result['total_entry_lots'])==3 and D(result['total_fill_lots'])==6
    assert D(result['break_even_incremental_USD_per_lot_round_turn_cash'])==D(5)/3


def test_unavailable_ticks_and_bad_M1_are_not_zero_observations():
    later={'days':{'2026-08-15':{'m1':{'rows':[{'time':1790949720}]},
                               'ticks':{'status':'UNAVAILABLE','error':[-1,'Call failed']}}}}
    result=gate.coverage('',[],later)['sessions'][0]
    assert result['new_read_M1_count'] is None
    assert result['new_read_ticks_in_raw_label_window'] is None
    assert result['baseline_later_M5_count']==0
    assert result['first_missing_M5']=='2026.08.15 07:00'


def test_duplicate_accepted_order_fails():
    log='\n'.join(['OR4H_PLAN id=1 entry=100','OR4H_PLAN id=2 entry=101',
        'OR4H_END id=1 reason=REQUEST_ACCEPTED order=2','OR4H_END id=2 reason=REQUEST_ACCEPTED order=2'])
    with pytest.raises(ValueError,match='Duplicate accepted order'): gate.parse_records(log)


def closure_fixture():
    """Minimal two-position slice: one adverse stop exit and one clean target exit."""
    trades=[
        {'trade_id':'t-sl','side':'LONG','volume':'0.50','entry_price':'100.00','exit_price':'94.80',
         'planned_sl_price':'95.00','planned_tp_price':'110.00','exit_comment':'sl 95.00',
         'entry_time_broker':'2026.08.02 07:00:00','exit_time_broker':'2026.08.03 09:00:00',
         'swap_usd':'0.00','net_pnl_usd':'-2.60'},
        {'trade_id':'t-tp','side':'LONG','volume':'0.25','entry_price':'200.00','exit_price':'210.00',
         'planned_sl_price':'190.00','planned_tp_price':'210.00','exit_comment':'tp 210.00',
         'entry_time_broker':'2026.08.02 07:00:00','exit_time_broker':'2026.08.02 12:00:00',
         'swap_usd':'-1.00','net_pnl_usd':'2.50'},
    ]
    for trade in trades:
        trade['commission_usd']='0'
        trade['planned_risk_usd']='2.5'
    quotes=[{'trade_id':'t-sl','conditional_roundtrip_spread_usd_interval':['0.50','0.50']},
            {'trade_id':'t-tp','conditional_roundtrip_spread_usd_interval':['0.25','0.25']}]
    return trades,quotes


def test_reference_dispersion_signs_and_buckets():
    trades,_=closure_fixture()
    result=closure.reference_dispersion(trades)
    assert result['sl_exits']==1 and result['tp_exits']==1
    assert D(result['sl_max_price_per_btc'])==D('0.20')


def test_swap_authority_missing_never_becomes_guessed_surcharge():
    trades,_=closure_fixture()
    result=closure.swap_reconciliation(trades)
    assert result['expected_swap_usd'] is None
    assert D(result['recorded_swap_usd'])==D('-1.00')
    assert result['extra_financing_cost_usd'] is None
    assert result['calendar_midnight_exposures']['t-sl']==1


def test_partial_grid_scales_explicit_costs_without_proxy_financing():
    trades,quotes=closure_fixture()
    by_id={q['trade_id']:q for q in quotes}
    one=closure.partial_stress(trades,by_id,sl_buffer=1,uniform_buffer=0,multiplier=1)
    stressed=closure.partial_stress(trades,by_id,sl_buffer=1,uniform_buffer=0,multiplier='1.5')
    assert D(stressed['adjusted_net_usd'])<D(one['adjusted_net_usd'])
    assert stressed['historical_financing_delta_usd'] is None


def test_reference_population_closure_without_machine_local_files():
    trades,_=closure_fixture()
    dispersion=closure.reference_dispersion(trades)
    assert dispersion['sl_exits']+dispersion['tp_exits']+len(dispersion['non_level_exits'])==len(trades)


def test_calendar_boundary_crosses_month_and_year():
    assert closure.calendar_midnights('2026.08.31 23:00:00','2026.09.01 01:00:00')==1
    assert closure.calendar_midnights('2026.12.31 23:00:00','2027.01.01 01:00:00')==1


def test_uniform_price_buffer_is_lot_scaled_and_not_stacked():
    trades,_=closure_fixture();trades=trades[:1];trades[0]['volume']='.1'
    quotes={'t-sl':{'conditional_roundtrip_spread_usd_interval':['1.711','1.711']}}
    result=closure.partial_stress(trades,quotes,sl_buffer='21.85',uniform_buffer='21.85',multiplier=1)
    assert D(result['extra_cost_usd'])==D('2.185')


def test_regenerated_manifest_does_not_bypass_pinned_root(tmp_path):
    payload=tmp_path/'data';payload.write_bytes(b'original')
    manifest=tmp_path/'manifest.json'
    def emit():
        manifest.write_text(json.dumps({'files':[{'path':'data','bytes':payload.stat().st_size,'sha256':closure.sha(payload)}]}))
    emit();pin=closure.sha(manifest)
    assert closure.verify_manifest(manifest,pin,1)['verified_files']==1
    payload.write_bytes(b'replaced');emit()
    with pytest.raises(ValueError,match='root hash'):closure.verify_manifest(manifest,pin,1)


def test_wrong_manifest_count_fails(tmp_path):
    p=tmp_path/'manifest.json';p.write_text('{"files":[]}')
    with pytest.raises(ValueError,match='population'):closure.verify_manifest(p,closure.sha(p),1)
