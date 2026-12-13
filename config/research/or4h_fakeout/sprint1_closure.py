"""Offline Sprint 1 readiness assessment, not production verification authority."""
from datetime import datetime,timedelta,timezone
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[2]
sys.path.insert(0,str(REPO/'src'))
from ag_edgelab.statistics.performance import compute_performance
from ag_edgelab.statistics.bootstrap import _quantile
from dataclasses import asdict

COMMON=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files'
SPRINT1=COMMON/'EdgeLab_OR4H_Sprint1/R_20261211_COST_DATA_V1'
QUOTES=COMMON/'EdgeLab_OR4H_BaselineQuoteAudit/R_20261211_V1'
BASELINE=COMMON/'EdgeLab_OR4H_Isolated_Execution/R_20261211T054051Z'
GUARD=COMMON/'EdgeLab_OR4H_GapClosure/R_20261211_GUARDS_COST_V1'
STRATEGY='OR4H_M5_FIXED0700_FAKEOUT_R1'
PIN_CANONICAL_TRADES='892bed028e7bda3713dca37e9a7def8083319421afca811725b887f8147688a5'
MANIFESTS=(
    (QUOTES/'MANIFEST.json','8d5c23e02a471b39955eea7d8fb4d1d617d681b5e6b7aea79f6cfac459093788',95),
    (COMMON/'EdgeLab_OR4H_Live5_SpreadWeek/R_20261211_V1/MANIFEST.json','6d1201ede7c29041bcb3ec87829684f948bfaa442a3ab95c10da2c9cee4f8806',60),
    (COMMON/'EdgeLab_OR4H_Live5_ExecutionReference/R_20261211_V1/MANIFEST.json','8ccfe1c80ed62a5b4ef9bf9ead5d9bb28a8c305659aafa43956b4c508793517f',3),
    (COMMON/'EdgeLab_OR4H_Live5_Costs/R_20261211_READONLY_V1/MANIFEST.json','ea98a01d1df818eea29d2393b928fdfb140ea14891239d94e8fed63212310085',4),
    (BASELINE/'FINAL_MANIFEST.json','efaf4bc56856c68186c7de3b3b16d35bfd38cb5b0b22e23f3445a58104fe2dd6',52),
    (SPRINT1/'MANIFEST.json','557d62d1456a47db546c96036d09b97e180431e0029d374bc633bfee4443f323',18),
    (GUARD/'MANIFEST.json','28c76ce9bee7476d0b300db3bcc158445c5230248be1e21dc58eeebc9da0bb38',6),
)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,v):p.write_text(json.dumps(v,indent=2,default=str,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


def verify_manifest(path,expected_hash,expected_count):
    if sha(path)!=expected_hash:raise ValueError('Manifest root hash changed: '+str(path))
    entries=load(path)['files'];seen=set();base=path.parent.resolve()
    if len(entries)!=expected_count:raise ValueError('Manifest population changed')
    for item in entries:
        p=(base/item['path']).resolve()
        if p in seen or not p.is_relative_to(base):raise ValueError('Duplicate/escaping manifest path')
        seen.add(p)
        if p.stat().st_size!=item['bytes'] or sha(p)!=item['sha256']:raise ValueError('Evidence bytes changed: '+str(p))
    return {'root_sha256':expected_hash,'verified_files':len(entries)}


def verify_pins():
    artifacts={
      'source':(ROOT/'OR4H_Fakeout_Research_v100.mq5','c5cf9f5424cb6208816295d7053295162fe3f98c45e28d702590de3e062b7549'),
      'binary':(ROOT/'OR4H_Fakeout_Research_v100.ex5','5b393b60e176ef3a421e25502179f8d1acd2854609f932228e6589661f1d3141'),
      'installed_research_binary':(Path.home()/'AppData/Local/EdgeLab/MT5Research/MQL5/Experts/EdgeLab_Parallel/or4h/OR4H_Fakeout_Research_v100.ex5','5b393b60e176ef3a421e25502179f8d1acd2854609f932228e6589661f1d3141'),
      'preset':(ROOT/'or4h_FIXED0700_COMPARISON_R1.set','ab166e72f84509f52b7ad83ce11e80a1507555b67299ce4c3911351bf1824d5d'),
      'canonical_trades':(SPRINT1/'canonical_trades.jsonl',PIN_CANONICAL_TRADES)}
    for label,(path,digest) in artifacts.items():
        if sha(path)!=digest:raise ValueError('Artifact pin changed: '+label)
    return {'artifacts':{k:digest for k,(_,digest) in artifacts.items()},
      'manifests':{str(p):verify_manifest(p,h,n) for p,h,n in MANIFESTS}}


def reference_dispersion(trades):
    sl=[];tp=[];other=[]
    for r in trades:
        kind=r['exit_comment'].split(' ',1)[0]
        if kind not in ('sl','tp'):other.append(r['trade_id']);continue
        level=D(r['planned_sl_price'] if kind=='sl' else r['planned_tp_price'])
        difference=(level-D(r['exit_price']))*(1 if r['side']=='LONG' else -1)
        (sl if kind=='sl' else tp).append(difference)
    positive=sorted(float(x) for x in sl if x>0)
    return {'sl_exits':len(sl),'tp_exits':len(tp),'non_level_exits':other,
      'sl_positive_p95_price_per_btc':str(_quantile(positive,.95)) if positive else None,
      'sl_max_price_per_btc':str(max(sl)) if sl else None,
      'scope':'Already-embedded tester fill/level differences; an additional equal surcharge is a hypothetical stress, not a new observed cost.'}


def calendar_midnights(entry,exit_):
    """Calendar exposure diagnostic only, never a broker financing counter."""
    a=datetime.strptime(entry,'%Y.%m.%d %H:%M:%S');b=datetime.strptime(exit_,'%Y.%m.%d %H:%M:%S')
    if b<a:raise ValueError('Reversed trade time')
    boundary=a.replace(hour=0,minute=0,second=0,microsecond=0)+timedelta(days=1)
    return max(0,(b-boundary).days+1) if b>=boundary else 0


def swap_reconciliation(trades):
    return {'status':'NOT_ESTIMABLE_HISTORICAL_MODEL','recorded_swap_usd':str(sum(D(r['swap_usd']) for r in trades)),
      'expected_swap_usd':None,'extra_financing_cost_usd':None,
      'calendar_midnight_exposures':{r['trade_id']:calendar_midnights(r['entry_time_broker'],r['exit_time_broker']) for r in trades},
      'missing':['Dated historical financing terms','Actual rollover boundaries and event prices','Applicable daily/weekend multipliers'],
      'policy':'Retain recorded swap once. Entry price/day-number subtraction/current terms cannot establish a historical financing adjustment or lower bound.'}


def partial_stress(trades,quotes,*,sl_buffer,uniform_buffer,multiplier):
    """Explicit additional adverse price buffers; partial-cost, conditional results."""
    sl_buffer,uniform_buffer,multiplier=map(D,map(str,(sl_buffer,uniform_buffer,multiplier)))
    if any(not x.is_finite() for x in (sl_buffer,uniform_buffer,multiplier)) or min(sl_buffer,uniform_buffer)<0 or multiplier<1:raise ValueError('Invalid stress input')
    ids=[r['trade_id'] for r in trades]
    if not ids or len(ids)!=len(set(ids)) or set(ids)!=set(quotes):raise ValueError('Population mismatch')
    results=[];nets=[];extra_total=D(0)
    for r in trades:
        interval=quotes[r['trade_id']]['conditional_roundtrip_spread_usd_interval']
        if D(interval[0])!=D(interval[1]):raise ValueError('Ambiguous spread reference')
        volume=D(r['volume']);risk=D(r['planned_risk_usd']);old=D(interval[0])
        if volume<=0 or risk<=0 or old<0:raise ValueError('Invalid volume/risk/spread')
        spread_delta=max(D(0),D('17.11')*volume-old)
        # A uniform round-trip buffer replaces, rather than stacks with, a
        # stop-only buffer. Both are price units per BTC, converted by volume.
        buffer=uniform_buffer if uniform_buffer else (sl_buffer if r['exit_comment'].startswith('sl ') else D(0))
        execution=buffer*volume # pinned contract = 1 BTC/lot
        known_cost=old+spread_delta+max(D(0),-D(r['commission_usd']))+max(D(0),-D(r['swap_usd']))+execution
        extra=spread_delta+execution+(multiplier-1)*known_cost
        net=D(r['net_pnl_usd'])-extra;extra_total+=extra;nets.append(net);results.append(net/risk)
    return {'multiplier':str(multiplier),'adjusted_net_usd':str(sum(nets)),
      'extra_cost_usd':str(extra_total),'metrics_R':asdict(compute_performance(results)),
      'positive_cash':sum(nets)>0,'scope':'PARTIAL_COMPONENT_SENSITIVITY_NOT_FULL_FRICTION_PASS',
      'unmodeled_baseline_slippage_usd':None,'unjustified_live_execution_bound':None,'historical_financing_delta_usd':None}


def main():
    pins=verify_pins() # All validation precedes output writes.
    trades=[json.loads(l) for l in (SPRINT1/'canonical_trades.jsonl').read_text().splitlines() if l.strip()]
    quotes={r['trade_id']:r for r in load(QUOTES/'quote_decomposition.json')['rows']}
    if len(trades)!=92:raise ValueError('Expected all 92 positions')
    dispersion=reference_dispersion(trades)
    definitions=[('spread_only_reference',D(0),D(0)),
      ('additional_baseline_SL_p95_buffer',D(dispersion['sl_positive_p95_price_per_btc']),D(0)),
      ('additional_live_SL_reference_buffer',D('21.85'),D(0)),
      ('uniform_roundtrip_reference_buffer',D(0),D('21.85'))]
    tiers=[{'tier':name,'authority':'HYPOTHETICAL_NOT_ACCOUNT_EXECUTION_AUTHORITY',
      'extra_SL_price_per_btc':str(stop),'extra_uniform_roundtrip_price_per_btc':str(uniform),
      'grid':[partial_stress(trades,quotes,sl_buffer=stop,uniform_buffer=uniform,multiplier=k) for k in ('1','1.25','1.5')]}
      for name,stop,uniform in definitions]
    model={'record_version':'OR4H_SPRINT1_COST_MODEL_V2','candidate':STRATEGY,'edge_status':'UNVERIFIED',
      'full_friction_qualification':'NOT_ESTIMABLE','baseline_recorded_net_usd':'319.66',
      'financing':swap_reconciliation(trades),'baseline_reference_dispersion':dispersion,'tiers':tiers,
      'break_even':load(QUOTES/'summary.json')['scenarios'][1],
      'known_cost_multiplier_scope':'At 1x retain embedded spread/recorded financing once and charge only the extra scenario. Higher multipliers add (k-1) of the explicit effective known debit components; missing components remain unknown, not zero.',
      'no_new_backtest':True,'OOS_opened':False}
    recorded_guard=load(GUARD/'snapshot.json')['terminal']
    safe=(recorded_guard.get('trade_allowed') is False and recorded_guard.get('tradeapi_disabled') is True and recorded_guard.get('dlls_allowed') is False)
    if not safe:raise ValueError('Pinned post-correction guard evidence not safe')
    dq={'record_version':'OR4H_DATA_QUALIFICATION_V2','candidate':STRATEGY,'edge_status':'UNVERIFIED',
      'gates':[
        {'id':'DQ-1','outcome':'BLOCKED','basis':'Original hashes stable and known gaps retained; full minute/tick authority and broader coverage not established.'},
        {'id':'DQ-2','outcome':'PARTIAL','basis':'60 native 48-bar ranges agree with later M5 crosscheck; two fail-closed incomplete sessions remain; broader dates unassigned.'},
        {'id':'DQ-3','outcome':'BLOCKED','basis':'Published scoped clock schedule only; full-span independent binding remains incomplete.'},
        {'id':'DQ-4','outcome':'BLOCKED','basis':'Known DEVELOPMENT only; broader dates not registered, OOS/WF unassigned and unopened.'},
        {'id':'DQ-5','outcome':'PARTIAL','recorded_log_and_guard_checks':'PASS','basis':'Use pinned post-correction safe controls and decoded closure logs. Fresh controls must be checked before any future launch; the superseded unsafe snapshot is not the latest evidence.'}],
      'known_sessions_including_warmup':62,'full_ranges':60,'disclosed_incomplete_sessions':2,
      'history_patched':False,'new_dates_assigned':False,'OOS_opened':False}
    gate={'record_version':'OR4H_SPRINT1_GATE_V2','candidate':STRATEGY,'readiness':'INSUFFICIENT_EVIDENCE',
      'recorded_at_utc':datetime.now(timezone.utc).isoformat(),'generator_sha256':sha(Path(__file__)),
      'verdict':'INSUFFICIENT_EVIDENCE','verdict_is_not_a_production_verdict':True,'edge_status':'UNVERIFIED',
      'decision':'HOLD_SPRINT2_AND_SPRINT3','assessment_complete':True,'all_evidence_gaps_closed':False,
      'closed_recorded_checks':['Spread arithmetic and sampled live coverage','Recorded post-correction research controls','Cost-transfer policy documented'],
      'blocked':['Justified account execution-cost authority','Historical financing/transfer evidence','Full data qualification and broader partition lock'],
      'statistics':'Known-sample 95% interval crosses zero; not a production NO_EDGE finding.',
      'new_backtests':0,'oos_opened':False,'broker_order_calls':0,'strategy_mutations':0,'pins':pins,
      'correction':'V1 outputs preserved in external pre_rework backup. No financing proxy or uniform-tail unit error is carried into V2.',
      'artifact_hashes':{}}
    write(ROOT/'execution_cost_model.json',model);write(ROOT/'data_qualification_audit.json',dq)
    gate['artifact_hashes']={n:sha(ROOT/n) for n in ('execution_cost_model.json','data_qualification_audit.json','historical_cost_transfer_policy.md')}
    write(ROOT/'sprint1_gate_record.json',gate)
    lines=['# Sprint 1 corrected readiness assessment (V2)','',
      '**INSUFFICIENT_EVIDENCE — HOLD Sprint 2/3; edge_status UNVERIFIED.** Assessment complete; evidence gaps remain open. No native replay, OOS evaluation or strategy change.','',
      'V1 artifacts are preserved externally under EdgeLab_OR4H_ClosureRework/R_20261211_V2/pre_rework. V1 financing and uniform-tail figures are withdrawn.','',
      '| Additional hypothetical buffer | 1x net USD | 1.25x net USD | 1.5x net USD |','| --- | ---: | ---: | ---: |']
    lines += ['| '+t['tier']+' | '+' | '.join(str(D(g['adjusted_net_usd']).quantize(D('.01'))) for g in t['grid'])+' |' for t in tiers]
    lines += ['', 'These are partial-cost counterfactuals, not full friction passes. Baseline slippage and live financing differences are unavailable, not zero. Uniform price buffers are multiplied by lots once; stop and uniform scenarios do not stack.', '',
      'Recorded swap -42.95 USD is preserved. Historical rollover prices, effective terms and daily multipliers are missing, so predicted financing and extra financing remain null. Calendar-midnight diagnostics are not fee counts.', '',
      'DQ-1/3/4 remain blocked; DQ-2 is partial. DQ-5 recorded log/control evidence passes after correction, with fresh launch checks still required. No older unsafe snapshot is presented as the latest state.', '',
      'All seven independently pinned manifest roots and their 238 files are verified, together with source, binary, preset and canonical-trade hashes. See [machine gate](sprint1_gate_record.json), [cost model](execution_cost_model.json), [data audit](data_qualification_audit.json) and [transfer policy](historical_cost_transfer_policy.md).']
    (ROOT/'SPRINT1_GATE_RECORD.md').write_text('\n'.join(lines)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'verdict':gate['verdict'],'files_verified':sum(x['verified_files'] for x in pins['manifests'].values()),
      'net_grid':{t['tier']:[r['adjusted_net_usd'] for r in t['grid']] for t in tiers}},indent=2))


if __name__=='__main__':main()
