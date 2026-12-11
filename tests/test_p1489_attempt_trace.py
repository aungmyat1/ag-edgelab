"""Synthetic hostile-log and parity fixtures; never substitute for native runtime evidence."""
import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT=Path(__file__).resolve().parents[1]/'config/research/p1489_attempt_trace'
spec=importlib.util.spec_from_file_location('p1489_audit',ROOT/'audit_trace.py')
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def events():
    item={'type':'attempt','attempt':1,'signal':1,'retry':1,'reason':'SPREAD_TO_STOP',
          'returned':False,'request_called':False,'retcode':0,'order':0,'deal':0,
          **{k:False for k in ['request_bool','quote_read','risk_entered','risk_quote_read',
                              'risk_passed','broker_min_read','margin_called','margin_ok']},
          **{k:'1.0' for k in ['entry','stop','tp','ask','bid','risk_ask','risk_bid',
                               'spread_to_stop_pct','raw_lots','lots']}}
    item.update(risk_entered=True,risk_quote_read=True,quote_read=True,spread_to_stop_pct='20')
    return [{'type':'signal','signal':1},item,
            {'type':'signal_end','signal':1,'disposition':'RETRIES_CONSUMED'},
            {'type':'summary','signals':1,'signal_ends':1,'attempts':1,'results':1,
             'returned_true':0,'parent_signals':1,'parent_attempts':1}]


def wire(rows):
    return '\n'.join('native-prefix '+audit.PREFIX+json.dumps(row) for row in rows)


def test_trace_closes_without_claiming_parity():
    result=audit.audit_text(wire(events()))
    assert result['status']=='PASS_TRACE_CLOSURE'
    assert result['parity']=='NOT_CHECKED'
    assert result['first_failure_counts']=={'SPREAD_TO_STOP':1}


@pytest.mark.parametrize('mutation',[
    lambda rows:rows.pop(1),
    lambda rows:rows.pop(2),
    lambda rows:rows[1].update(reason='UNCLASSIFIED_RETURN_FALSE'),
    lambda rows:rows[1].update(retcode=10008),
    lambda rows:rows[1].update(retry=2),
    lambda rows:rows[1].update(attempt=2),
    lambda rows:rows[1].update(lots='NaN'),
    lambda rows:rows[-1].update(parent_attempts=2),
    lambda rows:rows.append({'type':'signal','signal':2}),
    lambda rows:rows[1].update(request_called='false'),
])
def test_incomplete_or_contradictory_capture_fails(mutation):
    rows=events();mutation(rows)
    with pytest.raises((ValueError,KeyError)):
        audit.audit_text(wire(rows))


def test_encoding_is_explicit_and_fallback_stays_visible():
    value=wire(events())
    assert audit.decode(value.encode('utf-16'))[0]==value
    assert audit.decode(value.encode('utf-8-sig'))[0]==value
    with pytest.raises(ValueError):audit.decode(value.encode('utf-16-le'))
    assert audit.audit_text(value+'\nreal ticks discarded; every tick generation used')['status']=='TRACE_CLOSED_MIXED_TICK_DISCLOSURES'


def test_patches_reverse_to_exact_normalized_parent():
    child=(ROOT/'PivotEmaRsiScalper_v1489_AttemptTraceResearch.mq5').read_text()
    for item in reversed(json.loads((ROOT/'instrumentation_patches.json').read_text())):
        assert child.count(item['after'])==1
        child=child.replace(item['after'],item['before'],1)
    parent=(ROOT.parent/'p1488_pivot_ema_rsi_only/PivotEmaRsiScalper_v1488_PivotOnlyResearch.mq5').read_text()
    assert child==parent
    assert (ROOT/'TRACE_M5_ALL_HOURS.set').read_bytes()==(ROOT.parent/'p1488_pivot_ema_rsi_only/FIRST_M5_ALL_HOURS.set').read_bytes()


def test_thin_proxies_return_parent_results_and_do_not_add_trade_methods():
    helper=(ROOT/'P1489_AttemptTrace.mqh').read_text()
    assert 'bool result=SymbolInfoTick(symbol,quote);' in helper
    assert 'bool result=OrderCalcMargin(type,symbol,volume,price,margin);' in helper
    assert helper.count('trade.BuyLimit(')==1 and helper.count('trade.SellLimit(')==1
    assert 'trade.Buy(' not in helper and 'trade.Sell(' not in helper
    assert 'PositionModify(' not in helper and 'PositionClose' not in helper
    assert 'g_pendActive=' not in helper and 'g_pendTries=' not in helper
    assert 'ResetLastError' not in helper


def native_fixture():
    # Explicit synthetic row layout, including two half-close winners.
    rows=[];orders=[]
    exits=[[24.24,17.36],[-52.44],[-50.63],[-48.85],[22.14,46.96]]
    for index,profits in enumerate(exits,1):
        stamp=f'2026.08.{index:02d} 12:00:00'
        rows.append({'Time':stamp,'Symbol':'BTCUSD','Type':'buy','Direction':'in','Volume':'2',
                     'Price':'100','Commission':'0','Swap':'0','Profit':'0','Comment':'SYNTHETIC'})
        for profit in profits:
            rows.append({'Time':stamp,'Symbol':'BTCUSD','Type':'sell','Direction':'out',
                         'Volume':str(2/len(profits)),'Price':'101','Commission':'0','Swap':'0',
                         'Profit':str(profit),'Comment':'SYNTHETIC'})
        orders.append({'Open Time':stamp,'Symbol':'BTCUSD','Type':'buy limit','Volume':'2 / 2',
                       'Price':'100','S / L':'99','T / P':'103','Comment':'SYNTHETIC'})
    report={key:1 for key in ['profit','gross_profit','gross_loss','profit_factor','generated_ticks',
                             'generated_bars','deals','trades','max_drawdown_equity',
                             'drawdown_percent_equity','max_drawdown_balance','drawdown_percent_balance']}
    return {'records':rows},{'records':orders},report


def test_native_parity_does_not_use_ticket_ids_or_aggregates_alone():
    deals,orders,report=native_fixture()
    assert audit.compare_native(deals,copy.deepcopy(deals),orders,copy.deepcopy(orders),report,report)['status']=='PASS_OBSERVED_NATIVE_PARITY'
    changed=copy.deepcopy(deals);changed['records'][1]['Price']='102'
    assert 'native_deal_rows' in audit.compare_native(deals,changed,orders,orders,report,report)['mismatches']
    changed=copy.deepcopy(orders);changed['records'][0]['S / L']='98'
    assert 'entry_order_plans' in audit.compare_native(deals,deals,orders,changed,report,report)['mismatches']


def test_partial_volume_loss_and_empty_capture_rejected():
    deals,orders,report=native_fixture();deals['records'][1]['Volume']='3'
    with pytest.raises(ValueError):audit.deal_rows(deals)
    with pytest.raises(ValueError):audit.audit_text('')
