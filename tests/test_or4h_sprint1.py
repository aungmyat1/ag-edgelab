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
    quotes=[{'trade_id':'t-sl','conditional_roundtrip_spread_usd_interval':['0.50','0.50']},
            {'trade_id':'t-tp','conditional_roundtrip_spread_usd_interval':['0.25','0.25']}]
    return trades,quotes


def test_reference_dispersion_signs_and_buckets():
    trades,_=closure_fixture()
    result=closure.reference_dispersion(trades)
    assert result['sl_exits']==1 and result['tp_exits']==1
    assert D(result['sl_adverse_positive_only']['max_price_units_per_btc'])==D('0.20')
    assert D(result['tp_adverse_max_price_units_per_btc'])==0


def test_swap_reconciliation_only_charges_undercharged_nights():
    trades,_=closure_fixture()
    result=closure.swap_reconciliation(trades)
    # Long overnight: 20% * 100.00 * 0.50 / 360 = 0.0277.., negative for a long.
    assert D(result['expected_swap_usd'])==D('-0.02777777777777777777777777778')
    assert D(result['recorded_swap_usd'])==D('-1.00')
    # Only the undercharged position is carried: recorded 0.00 minus expected -0.0277..
    assert D(result['conservative_extra_financing_if_current_schedule_applies_usd'])==\
        D('0.02777777777777777777777777778')
    assert result['friday_triple_multiplier_applied'] is False


def test_assumptions_charge_undercharge_never_credit_overcharge():
    trades,quotes=closure_fixture()
    rows=[{'trade_id':'t-sl','recorded_usd':'0.00','expected_usd':'-0.50'},
          {'trade_id':'t-tp','recorded_usd':'-2.00','expected_usd':'-0.10'}]
    built=closure.build_assumptions(trades,quotes,D('1'),D(0),rows)
    assert D(built['t-sl']['extra_financing_cost_usd'])==D('0.50')
    assert D(built['t-tp']['extra_financing_cost_usd'])==0
    # Stop exits take the per-BTC extra slippage scaled by their own volume.
    assert D(built['t-sl']['extra_slippage_usd'])==D('0.50')
    assert D(built['t-tp']['extra_slippage_usd'])==0


def test_known_pins_match_committed_records():
    trades=[json.loads(line) for line in
            (closure.SPRINT1/'canonical_trades.jsonl').read_text().splitlines() if line.strip()]
    assert closure.sha(closure.SPRINT1/'canonical_trades.jsonl')==closure.PIN_CANONICAL_TRADES
    assert len(trades)==92
    dispersion=closure.reference_dispersion(trades)
    assert dispersion['sl_exits']+dispersion['tp_exits']+len(dispersion['non_level_exits'])==92
