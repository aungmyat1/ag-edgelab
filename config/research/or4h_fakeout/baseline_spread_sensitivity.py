"""Conditional spread-only diagnostics, never a full friction qualification."""
from decimal import Decimal as D


def evaluate(trades,quotes,spread_per_btc):
    ids=[r['trade_id'] for r in trades]
    if len(ids)!=len(set(ids)) or set(ids)!=set(quotes):raise ValueError('Population mismatch')
    anchor=D(str(spread_per_btc))
    if not anchor.is_finite() or anchor<0:raise ValueError('Invalid anchor')
    embedded=D(0);delta=D(0);net=D(0);rs=D(0);lots=D(0);normalized_lots=D(0)
    for t in trades:
        q=quotes[t['trade_id']]
        interval=q.get('conditional_roundtrip_spread_usd_interval')
        if not interval or D(interval[0])!=D(interval[1]):raise ValueError('Ambiguous/missing spread decomposition')
        old=D(interval[0]);volume=D(t['volume']);risk=D(t['planned_risk_usd'])
        if old<0 or volume<=0 or risk<=0:raise ValueError('Invalid spread/risk/volume')
        extra=max(D(0),anchor*volume-old)
        embedded+=old;delta+=extra;net+=D(t['net_pnl_usd'])-extra
        rs+=(D(t['net_pnl_usd'])-extra)/risk;lots+=volume;normalized_lots+=volume/risk
    return {'anchor_total_spread_per_btc':str(anchor),'positions':len(trades),
        'conditional_embedded_spread_usd':str(embedded),'extra_spread_only_usd':str(delta),
        'remaining_cash_before_additional_execution_costs':str(net),
        'mean_R_before_additional_execution_costs':str(rs/len(trades)),
        'additional_roundtrip_adverse_price_units_break_even_cash':str(net/lots),
        'additional_roundtrip_adverse_price_units_break_even_R':str(rs/normalized_lots),
        'scope':'Conditional fixed-fill spread-only scenario using one short Live 5 sample; no measured live slippage, no historical-transfer or full-friction PASS',
        'known_costs_preserved':'Baseline swap/commission/embedded spread retained once; no better-spread credit',
        'execution_cost_bound':None,'edge_status':'UNVERIFIED'}
