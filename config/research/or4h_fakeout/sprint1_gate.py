"""Reconcile known OR4H DEVELOPMENT evidence; no terminal, broker or OOS calls."""
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal as D
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import re
import sys

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[2]
sys.path.insert(0,str(REPO/'src'))
from ag_edgelab.statistics.bootstrap import bootstrap_expectancy_ci, _quantile
from ag_edgelab.statistics.performance import compute_performance
from ag_edgelab.verification.evidence import TradeOutcome, TradeListRecord

BASE=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Isolated_Execution/R_20261211T054051Z'
OUT=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Sprint1/R_20261211_COST_DATA_V1'
STRATEGY='OR4H_M5_FIXED0700_FAKEOUT_R1'


def load(path): return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value): path.write_text(json.dumps(value,indent=2,default=str,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
def stamp(value): return datetime.strptime(value,'%Y.%m.%d %H:%M:%S')


def parse_records(text):
    plans={}; accepted={}
    for line in text.splitlines():
        for tag,dest in [('OR4H_PLAN ',plans),('OR4H_END ',accepted)]:
            if tag not in line: continue
            values=dict(re.findall(r'(\w+)=([^\s]+)',line.split(tag,1)[1]))
            if tag=='OR4H_END ' and values['reason']!='REQUEST_ACCEPTED': continue
            if values['id'] in dest: raise ValueError('Duplicate candidate record')
            dest[values['id']]=values
    if plans.keys()!=accepted.keys(): raise ValueError('Plan/accepted identity mismatch')
    if len({r['order'] for r in accepted.values()})!=len(accepted): raise ValueError('Duplicate accepted order')
    return {accepted[key]['order']:(key,plan) for key,plan in plans.items()}


def adapt(deals, bindings, *, offset_hours, source_sha):
    """Strict one-entry/one-exit adapter for the current OR4H full-exit contract."""
    rows=[]; active=None; seen=set(); last=None
    for deal in deals:
        if deal.get('Direction') not in ('in','out'): continue
        time=stamp(deal['Time'])
        if last is not None and time<last: raise ValueError('Nonchronological deals')
        last=time
        if deal['Deal'] in seen: raise ValueError('Duplicate deal')
        seen.add(deal['Deal'])
        if deal['Symbol']!='BTCUSD': raise ValueError('Wrong symbol')
        if deal['Direction']=='in':
            if active is not None: raise ValueError('Overlapping positions')
            if deal['Order'] not in bindings: raise ValueError('Unbound native entry')
            active=deal
            continue
        if active is None: raise ValueError('Orphan exit')
        if D(deal['Volume'])!=D(active['Volume']): raise ValueError('Partial/mismatched volume unsupported')
        if deal['Type']==active['Type']: raise ValueError('Exit direction mismatch')
        key,plan=bindings[active['Order']]
        risk=D(plan['planned_risk']); volume=D(active['Volume'])
        if not risk.is_finite() or risk<=0 or risk>D(plan['budget']): raise ValueError('Invalid planned risk')
        if not volume.is_finite() or volume<=0 or volume!=D(plan['lots']): raise ValueError('Plan/fill volume mismatch')
        entry_price=D(plan['entry']); sl=D(plan['sl']); tp=D(plan['tp'])
        if not (sl<entry_price<tp if active['Type']=='buy' else tp<entry_price<sl): raise ValueError('Invalid plan geometry')
        price=sum(D(r['Profit']) for r in (active,deal))
        commission=sum(D(r['Commission']) for r in (active,deal))
        swap=sum(D(r['Swap']) for r in (active,deal))
        net=price+commission+swap
        if not all(v.is_finite() for v in (price,commission,swap,net)): raise ValueError('Nonfinite cash')
        entry=stamp(active['Time']); exit=stamp(deal['Time'])
        utc=lambda dt:(dt.replace(tzinfo=timezone(timedelta(hours=offset_hours)))).astimezone(timezone.utc).isoformat()
        rows.append({'trade_id':STRATEGY+':entry_order:'+active['Order'],
            'candidate_id':key,'native_position_id':None,
            'position_identity_note':'Native HTML does not expose POSITION_ID; entry order plus entry/exit deal IDs form an explicit surrogate.',
            'entry_order':active['Order'],'entry_deal':active['Deal'],'exit_order':deal['Order'],'exit_deal':deal['Deal'],
            'side':'LONG' if active['Type']=='buy' else 'SHORT','entry_time_broker':active['Time'],
            'exit_time_broker':deal['Time'],'entry_time_utc':utc(entry),'exit_time_utc':utc(exit),
            'entry_price':active['Price'],'exit_price':deal['Price'],'planned_entry_price':plan['entry'],
            'planned_sl_price':plan['sl'],'planned_tp_price':plan['tp'],'volume':str(volume),
            'planned_risk_usd':str(risk),'risk_budget_usd':plan['budget'],
            'gross_price_pnl_usd':str(price),'commission_usd':str(commission),'swap_usd':str(swap),
            'net_pnl_usd':str(net),'net_r':str(net/risk),'exit_comment':deal['Comment'],
            'native_deals_sha256':source_sha})
        active=None
    if active is not None: raise ValueError('Unclosed position')
    if len(rows)!=len(bindings) or len({r['entry_order'] for r in rows})!=len(rows): raise ValueError('Missing/duplicate position binding')
    return rows


def economics(rows):
    nets=[D(r['net_pnl_usd']) for r in rows]; risks=[D(r['planned_risk_usd']) for r in rows]
    lots=[D(r['volume']) for r in rows]; rs=[n/r for n,r in zip(nets,risks)]
    cash=sum(nets); total_r=sum(rs)
    inverse=sum(1/r for r in risks); normalized_lots=sum(v/r for v,r in zip(lots,risks))
    pf=lambda values:sum(v for v in values if v>0)/(-sum(v for v in values if v<0))
    return {'trades':len(rows),'net_usd':str(cash),
        'price_pnl_usd':str(sum(D(r['gross_price_pnl_usd']) for r in rows)),
        'commission_usd':str(sum(D(r['commission_usd']) for r in rows)),
        'swap_usd':str(sum(D(r['swap_usd']) for r in rows)),
        'cash_profit_factor':str(pf(nets)), 'canonical_R_metrics':asdict(compute_performance(rs)),
        'drawdown_scope':'Closed-position cumulative R only; not mark-to-market equity DD or intratrade MAE.',
        'canonical_trade_bootstrap_95':asdict(bootstrap_expectancy_ci(rs,samples=5000,seed=0)),
        'total_entry_lots':str(sum(lots)), 'total_fill_lots':str(2*sum(lots)),
        'break_even_incremental_flat_USD_per_position_cash':str(cash/len(rows)),
        'break_even_incremental_flat_USD_per_position_R':str(total_r/inverse),
        'break_even_incremental_USD_per_lot_round_turn_cash':str(cash/sum(lots)),
        'break_even_incremental_USD_per_lot_round_turn_R':str(total_r/normalized_lots),
        'break_even_note':'Fixed fills only. Cash and R thresholds differ. Round-turn fee applies once per entry lot, not twice to both fill legs.',
        'hypothetical_flat_extra_costs':[{'USD_per_position':str(c),'net_usd':str(cash-c*len(rows)),
            'expectancy_R':str((total_r-c*inverse)/len(rows))} for c in map(D,['0','1','2','3','4','5'])],
        'hypothetical_cost_scope':'Sensitivity only; these values are not measured account fees or execution costs.'}


def block_bootstrap(rows):
    groups=defaultdict(list)
    for row in rows:
        entry=stamp(row['entry_time_broker'])
        session=(entry-timedelta(hours=7)).date()
        groups[session].append(float(row['net_r']))
    start=datetime(2026,7,31).date()
    blocks=[groups[start+timedelta(days=i)] for i in range(62)]
    rng=random.Random(0); values=[]
    for _ in range(5000):
        sample=[blocks[rng.randrange(len(blocks))] for _ in blocks]
        n=sum(len(b) for b in sample)
        if n: values.append(sum(sum(b) for b in sample)/n)
    values.sort()
    return {'scope':'DEVELOPMENT diagnostic; entry-session clusters, including zero-trade sessions, not production verifier evidence',
        'blocks':len(blocks),'samples':len(values),'seed':0,'low':_quantile(values,.025),'high':_quantile(values,.975),
        'session_assignment':'Broker entry time minus 7 hours, calendar date; boundary session July 31 included.'}


def coverage(log, baseline_bars, later):
    lookup={datetime.fromtimestamp(b['time'],timezone.utc).replace(tzinfo=None):b for b in baseline_bars}
    sessions=[]
    for date in ('2026.08.15','2026.08.29'):
        start=datetime.strptime(date+' 07:00','%Y.%m.%d %H:%M')
        expected=[start+timedelta(minutes=5*i) for i in range(48)]
        missing=[t.strftime('%Y.%m.%d %H:%M') for t in expected if t not in lookup]
        lines=[line for line in log.splitlines() if 'OR4H_RANGE_REJECT session='+date+' 07:00' in line]
        reasons=Counter(re.findall(r'reason=(\w+) observed=(-?\d+)', '\n'.join(lines)))
        day=later.get('days',{}).get(date.replace('.','-'),{})
        m1rows=day.get('m1',{}).get('rows',[])
        rawday=int(start.replace(hour=0,tzinfo=timezone.utc).timestamp())
        m1valid=bool(m1rows) and all(rawday<=r['time']<rawday+86400 for r in m1rows)
        m1={r['time'] for r in m1rows} if m1valid else set()
        m5={r['time'] for r in day.get('m5',{}).get('rows',[])}
        rawstart=int(start.replace(tzinfo=timezone.utc).timestamp())
        tickbins=day.get('ticks',{}).get('five_minute_counts',{})
        sessions.append({'broker_date':date,'weekday':start.strftime('%A'),'skip_messages':len(lines),
            'exact_recorded_reasons':[{'reason':k[0],'observed':int(k[1]),'messages':v} for k,v in reasons.items()],
            'CopyRates_note':'observed=-1 is an API failure/unavailable-series result, not a measured count of zero bars.',
            'baseline_later_M5_count':48-len(missing),'first_missing_M5':missing[0] if missing else None,
            'missing_M5_timestamps':missing,'new_read_M5_count':sum(rawstart+i*300 in m5 for i in range(48)),
            'new_read_M1_count':sum(rawstart+i*60 in m1 for i in range(240)) if m1valid else None,
            'native_M1_status':'VALID_REQUEST_RANGE' if m1valid else 'UNUSABLE_OUT_OF_REQUEST_RANGE_OR_UNAVAILABLE',
            'new_read_ticks_in_raw_label_window':sum(tickbins.get(str(rawstart+i*300),0) for i in range(48)) if day.get('ticks',{}).get('status')=='READ' else None,
            'native_tick_read_status':day.get('ticks',{}).get('status','NOT_CAPTURED'),
            'raw_epoch_note':'Counts match original exported bar numeric labels; they do not independently certify a timezone convention.',
            'cause':'NOT_DETERMINED; maintenance notices are corroborating context, not account/server-specific proof.'})
    return {'scope':'Known DEVELOPMENT window only; later cache observations cannot recreate tester-time API availability',
        'sessions':sessions,'no_history_patched':True,'no_days_removed':True}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    source=ROOT/'OR4H_Fakeout_Research_v100.mq5'
    binary=Path.home()/'AppData/Local/EdgeLab/MT5Research/MQL5/Experts/EdgeLab_Parallel/or4h/OR4H_Fakeout_Research_v100.ex5'
    if sha(source)!='c5cf9f5424cb6208816295d7053295162fe3f98c45e28d702590de3e062b7549':
        raise ValueError('Pinned strategy source changed')
    if sha(binary)!='5b393b60e176ef3a421e25502179f8d1acd2854609f932228e6589661f1d3141':
        raise ValueError('Pinned tested binary changed')
    manifest=load(BASE/'FINAL_MANIFEST.json')
    for item in manifest['files']:
        path=BASE/item['path']
        if path.stat().st_size!=item['bytes'] or sha(path)!=item['sha256']: raise ValueError('Sealed evidence changed: '+item['path'])
    run=BASE/'or4h_native_background'
    spec=importlib.util.spec_from_file_location('or4h_audit',ROOT/'audit_log.py')
    audit=importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)
    log=audit.decode((run/'agent_bounded.utf8.log').read_bytes())
    write(OUT/'strict_log_audit.json',audit.audit(log))
    binding={'status':'PUBLISHED_SUMMER_OFFSET_BOUND_FOR_DEVELOPMENT_ONLY','offset_hours':3,
        'broker_interval':'[2026.07.31, 2026.10.01)',
        'sources':['https://www.vtmarkets.com/en-asia/notification/v2026030601/',
                   'https://www.vtmarkets.com/en-eu/faq/vt-markets-server-time-gmt-offset-all-you-need-to-know/',
                   'https://www.vtmarkets.com/kr-asia/notification/v2026102903/'],
        'limitation':'Published venue schedule, not server-specific attestation. Do not extend this constant offset across DST or elevate to production authority.',
        'source_capture_manifest':str(OUT/'sources/source_manifest.json')}
    write(OUT/'timestamp_binding.json',binding)
    rows=adapt(load(run/'deals.json')['records'],parse_records(log),offset_hours=3,source_sha=sha(run/'deals.json'))
    assert len(rows)==92
    metrics=economics(rows)
    assert D(metrics['net_usd'])==D('319.66') and D(metrics['price_pnl_usd'])==D('362.61')
    assert D(metrics['swap_usd'])==D('-42.95') and D(metrics['commission_usd'])==0
    # Price PnL already embeds spread: do not label it frictionless gross_r.
    canonical=TradeListRecord(dataset_sha256=sha(BASE/'FINAL_MANIFEST.json'),
        strategy_sha256=sha(ROOT/'OR4H_Fakeout_Research_v100.mq5'),engine_id='MT5_NATIVE_OR4H_DEVELOPMENT',
        engine_code_sha256=sha(Path.home()/'AppData/Local/EdgeLab/MT5Research/terminal64.exe'),
        trades=tuple(TradeOutcome(trade_id=r['trade_id'],executed_at=r['exit_time_utc'],r=float(r['net_r']),
            regime='UNCLASSIFIED_DEVELOPMENT') for r in rows))
    write(OUT/'canonical_trade_list.development.json',canonical.model_dump(mode='json'))
    (OUT/'canonical_trades.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8',newline='\n')
    metrics['canonical_trade_list_sha256']=canonical.sha256
    metrics['session_block_bootstrap_95']=block_bootstrap(rows)
    metrics['status']='OBSERVED_DEVELOPMENT_RECONCILED_NOT_COST_QUALIFIED'
    metrics['edge_status']='UNVERIFIED'
    write(OUT/'baseline_economics.json',metrics)
    later=load(OUT/'coverage/native_coverage.json') if (OUT/'coverage/native_coverage.json').exists() else {}
    write(OUT/'coverage_audit.json',coverage(log,load(run/'native_m5_crosscheck.json')['bars'],later))
    write(OUT/'friction_binding.json',{'status':'INSUFFICIENT_EVIDENCE_FOR_ACCOUNT_COST_GATE',
        'intended_account':'VT Markets Standard STP live (owner selected)',
        'observed_commission':0,'observed_swap':-42.95,'historical_spread':'Embedded in native fills; not charged again',
        'published_fee_context':'Official fee table names several Standard STP classes but does not explicitly identify BTCUSD/crypto; no zero-fee BTCUSD assumption follows.',
        'published_fee_url':'https://get.vtmarkets.help/hc/en-us/articles/37317570987545-How-are-trading-commissions-charged-on-VT-Markets',
        'missing':['Account-specific Standard STP live BTCUSD commission authority',
            'Historical spread decomposition and intended-account spread comparison',
            'Measured or justified conservative slippage/latency bound'],
        'full_1_1p25_1p5_friction_stress':'NOT_ESTIMABLE; unknown components are not zero',
        'deviation_note':'InpDeviation tolerance is not a measured slippage cost or bound on all stop/market execution.'})
    write(OUT/'dataset_roles.json',{'status':'KNOWN_DEVELOPMENT_ONLY','known_window_broker':'[2026.08.01,2026.10.01)',
        'warmup_opening_range_start_broker':'2026.07.31 07:00','evidence_manifest_sha256':sha(BASE/'FINAL_MANIFEST.json'),
        'dataset_identity_note':'Composite native run/evidence identity; not an approved authoritative raw-tick dataset registry identity.',
        'oos_windows':[],'walk_forward_windows':[],'sealed_holdout_accessed':False,
        'unassigned_window_policy':'No other interval assigned or accessed by this work.'})
    governance=['candidate_ledger.json','oos_access_log.json','candidate_contamination_registry.json','canonical_subsystems.json']
    write(OUT/'exposure_review.json',{'status':'PRELIMINARY_EXPOSURE_REVIEW_NOT_OOS_CLEARANCE',
        'known_or4h_baseline':'DEVELOPMENT_KNOWN','selection_history':'Selected following four-arm Pivot/OR4H comparison; all four disclosed.',
        'related_research':'Previous BTCUSD two-year Pivot-family and other MT5 results are known; overlapping future partitions require conservative exposure review.',
        'future_unseen_windows':'UNASSIGNED; absence from ledger is not proof of unseen evidence',
        'governance_hashes':{name:sha(REPO/'config/governance'/name) for name in governance},'oos_opened':False})
    contract={'strategy':STRATEGY,'scope':'Sprint 1 known-evidence economics and read-only coverage only',
        'rules_changed':False,'new_backtests':0,'oos_opened':False,'production_verification_called':False,
        'baseline_manifest_verified_files':len(manifest['files']),'source_sha256':canonical.strategy_sha256,
        'tested_binary_sha256':sha(binary),
        'adapter_sha256':sha(Path(__file__)),'canonical_schema':'TradeListRecord / TradeOutcome; DEVELOPMENT only',
        'intended_account':'VT Markets Standard STP live (owner selected)',
        'published_source_capture_manifest_sha256':sha(OUT/'sources/source_manifest.json') if (OUT/'sources/source_manifest.json').exists() else None,
        'limitations':['Native position ID absent; explicit entry-order surrogate used',
            'Cost authority incomplete; no full-friction PASS', 'Published UTC offset binding has disclosed server-attestation limitation',
            'Regime and independent-engine evidence not established'],
        'decision':'HOLD_BROADER_BATCH_PENDING_COST_AUTHORITY_AND_QUALIFICATION',
        'edge_status':'UNVERIFIED'}
    write(OUT/'campaign_contract.json',contract)
    result={'status':'SPRINT1_ANALYSIS_COMPLETE_WITH_AUTHORITY_GAPS','decision':contract['decision'],
        'evidence':str(OUT),'economics':metrics,'coverage':load(OUT/'coverage_audit.json'),
        'intended_account':contract['intended_account'],
        'canonical_production_eligible':False,'new_backtests':0,'oos_opened':False,'edge_status':'UNVERIFIED'}
    write(ROOT/'sprint1_result.json',result)
    write(OUT/'sprint1_result.json',result)
    files=[{'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
        for p in sorted(OUT.rglob('*')) if p.is_file() and p.name not in ('MANIFEST.json','ARTIFACTS.sha256')]
    write(OUT/'MANIFEST.json',{'files':files})
    (OUT/'ARTIFACTS.sha256').write_text(''.join(f"{r['sha256']}  {r['path']}\n" for r in files),encoding='utf-8',newline='\n')
    for item in files:
        path=OUT/item['path']; assert sha(path)==item['sha256'] and path.stat().st_size==item['bytes']
    print(json.dumps({'metrics':metrics,'artifacts_verified':len(files),'decision':contract['decision']},indent=2))


if __name__=='__main__': main()
