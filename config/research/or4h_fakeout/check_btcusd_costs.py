"""Offline, explicit-input cost sensitivity. Not live-cost or verification authority."""
import argparse
from decimal import Decimal as D
import json
from pathlib import Path

BASELINE_NET=D('319.66')
BASELINE_POSITIONS=92


def numeric(value, name, *, positive=False, nonnegative=False):
    if value is None: raise ValueError(name+' is required')
    value=D(str(value))
    if not value.is_finite() or (positive and value<=0) or (nonnegative and value<0):
        raise ValueError('Invalid '+name)
    return value


def spread_diagnostic(spec, *, lots, spread_points, stop_distance):
    point=numeric(spec.get('point'),'point',positive=True)
    tick=numeric(spec.get('tick_size'),'tick_size',positive=True)
    value=numeric(spec.get('tick_value_usd_per_lot'),'tick_value_usd_per_lot',positive=True)
    lots=numeric(lots,'lots',positive=True)
    points=numeric(spread_points,'spread_points',nonnegative=True)
    stop=numeric(stop_distance,'stop_distance',positive=True)
    spread=points*point
    return {'spread_price_units':str(spread),'spread_usd':str(points*lots*value*point/tick),
        'spread_to_stop_ratio':str(spread/stop),'passes_12pct_geometry_gate':spread/stop<=D('.12'),
        'scope':'Observed/assumed quote geometry only. Not an order permission, net edge or live-cost gate.'}


def financing_events(spec, *, side, lots, events):
    """Signed cash for explicit rollover events; no inferred weekend schedule."""
    if side not in ('LONG','SHORT'):raise ValueError('Invalid side')
    if spec.get('swap_mode')!='INTEREST_CURRENT':raise ValueError('Explicit INTEREST_CURRENT mode required')
    contract=numeric(spec.get('contract_size_btc'),'contract_size_btc',positive=True)
    lots=numeric(lots,'lots',positive=True)
    rate=numeric(spec.get('swap_long_pct' if side=='LONG' else 'swap_short_pct'),'annual rate')
    total=D(0)
    for event in events:
        if not event.get('rollover_time_broker'):raise ValueError('Rollover timestamp required')
        price=numeric(event.get('price_usd'),'rollover price',positive=True)
        multiplier=numeric(event.get('multiplier'),'rollover multiplier',nonnegative=True)
        total+=lots*contract*price*rate/D(100)*multiplier/D(360)
    return {'signed_swap_usd':str(total),'bank_year_days':360,
        'scope':'Conditional financing calculation for supplied events, not recovered historical charges.'}


def fixed_population_incremental(rows, *, baseline_net=BASELINE_NET, expected_positions=BASELINE_POSITIONS):
    """Only deltas above baseline costs; null is unknown, never a zero default."""
    if expected_positions<=0 or len(rows)!=expected_positions:raise ValueError('Population must include every baseline position')
    ids=[row.get('trade_id') for row in rows]
    if any(not i for i in ids) or len(set(ids))!=len(ids):raise ValueError('Unique trade IDs required')
    delta=D(0)
    for row in rows:
        # Cost deltas may be signed: a justified cost reduction is not turned
        # into a cost by abs(). Every component must be explicitly provided.
        delta+=sum(numeric(row.get(key),key) for key in ('spread_delta_usd','commission_delta_usd',
                   'slippage_delta_usd','financing_cost_delta_usd'))
    net=numeric(baseline_net,'baseline_net')-delta
    return {'baseline_positions':len(rows),'baseline_net_usd':str(baseline_net),
        'incremental_cost_usd':str(delta),'adjusted_net_usd':str(net),
        'average_incremental_cost_usd':str(delta/len(rows)),
        'cash_positive_fixed_fills':net>0,
        'scope':'Hypothetical fixed-population cash sensitivity only. No cost-authority, R-expectancy, latency-path or production verdict is established.'}


def evaluate(data):
    result={'edge_status':'UNVERIFIED','cost_authority':'NOT_ESTABLISHED_BY_THIS_CALCULATOR',
        'input_scope':data.get('scope','UNDECLARED'),
        'source_binding':data.get('source_binding'), 'new_backtests':0}
    if 'quote' in data:
        result['quote']=spread_diagnostic(data['spec'],**data['quote'])
    if 'financing' in data:
        result['financing']=financing_events(data['spec'],**data['financing'])
    if 'incremental_population' in data:
        result['population']=fixed_population_incremental(data['incremental_population'])
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);args=p.parse_args()
    print(json.dumps(evaluate(json.loads(args.input.read_text(encoding='utf-8-sig'))),indent=2,allow_nan=False))
