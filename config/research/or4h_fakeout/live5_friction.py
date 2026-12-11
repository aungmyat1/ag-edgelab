"""Observed Live 5 binding and explicit-assumption DEVELOPMENT cost diagnostics."""
from decimal import Decimal as D
from pathlib import Path
import argparse
import hashlib
import json
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[2]/'src'))
from ag_edgelab.statistics.performance import compute_performance
from dataclasses import asdict

LIVE=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Live5_Costs/R_20261211_READONLY_V1'


def number(value,name,positive=False):
    if value is None:raise ValueError('Missing '+name)
    value=D(str(value))
    if not value.is_finite() or value<0 or (positive and value<=0):raise ValueError('Invalid '+name)
    return value


def evaluate_scenario(trades, assumptions, multiplier):
    """Conservative positive-cost deltas only; no better-spread credit or defaults."""
    mult=number(multiplier,'multiplier')
    if mult<1:raise ValueError('Multiplier below 1')
    ids=[r['trade_id'] for r in trades]
    if not ids or len(ids)!=len(set(ids)) or set(ids)!=set(assumptions):raise ValueError('Population identity mismatch')
    adjusted=[]; extras=[]
    for trade in trades:
        a=assumptions[trade['trade_id']]
        volume=number(trade['volume'],'volume',True)
        contract=number(a.get('contract_size_btc'),'contract_size_btc',True)
        entry=number(a.get('live_entry_spread_per_btc'),'live_entry_spread_per_btc')
        exit=number(a.get('live_exit_spread_per_btc'),'live_exit_spread_per_btc')
        embedded=number(a.get('embedded_roundtrip_spread_usd'),'embedded_roundtrip_spread_usd')
        old_slip=number(a.get('embedded_slippage_usd'),'embedded_slippage_usd')
        extra_slip=number(a.get('extra_slippage_usd'),'extra_slippage_usd')
        target_comm=number(a.get('target_commission_roundtrip_usd'),'target_commission_roundtrip_usd')
        extra_financing=number(a.get('extra_financing_cost_usd'),'extra_financing_cost_usd')
        risk=number(trade['planned_risk_usd'],'planned_risk_usd',True)
        net=D(trade['net_pnl_usd']); commission=D(trade['commission_usd']); swap=D(trade['swap_usd'])
        if not all(v.is_finite() for v in (net,commission,swap)):raise ValueError('Nonfinite baseline cash')
        old_comm=max(D(0),-commission); old_financing=max(D(0),-swap)
        # Half-spread at each side relative to a common mid-price benchmark.
        target_spread=(entry+exit)/2*volume*contract
        spread_delta=max(D(0),target_spread-embedded)
        commission_delta=max(D(0),target_comm-old_comm)
        delta=spread_delta+commission_delta+extra_slip+extra_financing
        effective_cost=embedded+spread_delta+old_comm+commission_delta+old_slip+extra_slip+old_financing+extra_financing
        extra=delta+(mult-1)*effective_cost
        adjusted.append((net-extra)/risk);extras.append(extra)
    return {'multiplier':str(mult),'extra_cash_cost_usd':str(sum(extras)),
        'adjusted_net_usd':str(sum(D(t['net_pnl_usd']) for t in trades)-sum(extras)),
        'metrics_R':asdict(compute_performance(adjusted)),
        'scope':'Conditional fixed-fill DEVELOPMENT sensitivity, not production friction evidence or execution-delay replay',
        'policy':'Positive cost deltas only; no cheaper-cost credits. Existing rebates/credits remain in baseline net and are not stress-amplified.'}


def build_binding():
    manifest=json.loads((LIVE/'MANIFEST.json').read_text())
    for item in manifest['files']:
        p=LIVE/item['path']
        if p.stat().st_size!=item['bytes'] or hashlib.sha256(p.read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Live evidence hash mismatch')
    s=json.loads((LIVE/'live5_snapshot.json').read_text())
    summary=json.loads((LIVE/'live_cost_summary.json').read_text())
    if s['account']['server']!='VTMarkets-Live 5' or s['account']['trade_mode']!=2 or s['account']['currency']!='USD':
        raise ValueError('Venue identity mismatch')
    return {'campaign':'OR4H_M5_FIXED0700_FAKEOUT_R1','status':'PARTIAL_OBSERVED_VENUE_BINDING',
        'edge_status':'UNVERIFIED','full_friction_qualification':'NOT_ESTIMABLE',
        'venue':s['account'],'symbol':s['symbol'],
        'capture_utc':s['captured_utc'],'source_manifest':str(LIVE/'MANIFEST.json'),
        'source_manifest_sha256':hashlib.sha256((LIVE/'MANIFEST.json').read_bytes()).hexdigest(),
        'observed_fees':summary['cost_history'],
        'future_commission_schedule':None,'spread_observation':s['spread_sample'],
        'spread_semantics':'Total quoted spread, not an additive charge above baseline fills. Quantiles are observed-window anchors, not per-trade historical values.',
        'swap_semantics':'Keep recorded baseline swap once. Current raw specification is not historical financing authority.',
        'remaining':['Representative session/rollover/weekend coverage and historical-transfer policy',
            'Per-position embedded spread/slippage decomposition','Measured or bounded extra execution costs',
            'Live financing difference method','Data qualification and population preregistration'],
        'sprint2_status':'PAUSED','OOS_opened':False,'new_backtests':0}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--write-binding',type=Path)
    p.add_argument('--trades',type=Path);p.add_argument('--assumptions',type=Path);args=p.parse_args()
    result=build_binding()
    if args.write_binding:
        if args.write_binding.exists():raise ValueError('Refuse overwrite; use a new derived record')
        args.write_binding.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    if args.trades or args.assumptions:
        if not(args.trades and args.assumptions):raise ValueError('Both trades and assumptions required')
        trades=[json.loads(line) for line in args.trades.read_text().splitlines() if line.strip()]
        if len(trades)!=92:raise ValueError('Expected complete 92-position baseline')
        assumptions=json.loads(args.assumptions.read_text())
        result['hypothetical_scenarios']=[evaluate_scenario(trades,assumptions,m) for m in ('1','1.25','1.5')]
    print(json.dumps(result,indent=2,allow_nan=False))
