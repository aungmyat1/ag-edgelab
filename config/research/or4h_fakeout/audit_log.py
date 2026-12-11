"""Validate bounded OR4H native agent records; native fills are a separate audit."""
import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import re


def decode(raw):
    if raw[:2] in (b'\xff\xfe',b'\xfe\xff'): return raw.decode('utf-16')
    if b'\0' in raw[:256]: raise ValueError('Unidentified NUL-containing log encoding')
    return raw.decode('utf-8-sig')


def audit(text):
    signals=[]; ends=[]; plans=[]; summaries=[]; ranges=0; selftest=False
    for line in text.splitlines():
        if 'OR4H_SELFTEST PASS cases=9' in line: selftest=True
        if 'OR4H_RANGE session=' in line: ranges+=1
        for tag,rows in [('OR4H_SIGNAL ',signals),('OR4H_END ',ends),('OR4H_PLAN ',plans),('OR4H_SUMMARY ',summaries)]:
            if tag in line:
                rows.append(dict(re.findall(r'(\w+)=([^\s]+)',line.split(tag,1)[1])))
    if not selftest or len(summaries)!=1: raise ValueError('Missing native self-test or unique summary')
    ids=[int(r['id']) for r in signals]
    if ids!=list(range(1,len(signals)+1)): raise ValueError('Signal sequence mismatch')
    if [int(r['id']) for r in ends]!=ids: raise ValueError('Candidate terminal closure mismatch')
    plan_ids=[int(r['id']) for r in plans]
    if len(set(plan_ids))!=len(plan_ids) or not set(plan_ids)<=set(ids): raise ValueError('Duplicate/orphan plan')
    called=[int(e['id']) for e in ends if e['request_called']=='1']
    if called!=plan_ids: raise ValueError('Plan/request closure mismatch')
    accepted=[e for e in ends if e['reason']=='REQUEST_ACCEPTED']
    for e in ends:
        if e['request_called'] not in ('0','1') or e['api_bool'] not in ('0','1'): raise ValueError('Bad Boolean')
        if e['reason']=='REQUEST_ACCEPTED' and (e['request_called']!='1' or e['api_bool']!='1' or int(e['retcode']) not in (10008,10009,10010)):
            raise ValueError('Accepted method/result contradiction')
        if e['request_called']=='0' and any(int(e[k]) for k in ('retcode','order','deal','api_bool')):
            raise ValueError('Broker result assigned to uncalled request')
    for r in plans:
        nums={k:Decimal(r[k]) for k in ('entry','sl','tp','lots','planned_risk','budget','spread_pct')}
        if not all(n.is_finite() for n in nums.values()): raise ValueError('Nonfinite plan')
        if nums['planned_risk']>nums['budget']+Decimal('0.00000002') or nums['spread_pct']>12 or nums['lots']<=0:
            raise ValueError('Risk/spread/volume violation')
        side=signals[int(r['id'])-1]['side']
        if not (nums['sl']<nums['entry']<nums['tp'] if side=='BUY' else nums['tp']<nums['entry']<nums['sl']):
            raise ValueError('Invalid protective geometry')
    expected={'candidates':len(signals),'terminals':len(ends),'requests':len(called),'accepted':len(accepted),'ranges':ranges}
    if {k:int(summaries[0][k]) for k in expected}!=expected: raise ValueError('Summary mismatch')
    disclosures=[line for line in text.splitlines() if re.search(r'real ticks absent|every tick generation used|ticks? (?:were )?discarded|generating (?:ticks )?based on minute',line,re.I)]
    return {'status':'PASS_RECORDED_CLOSURE','counts':expected,'first_failure_counts':dict(Counter(e['reason'] for e in ends)),
            'data_disclosures':disclosures,'data_quality':'REQUIRES_NATIVE_REPORT_AND_FULL_LOG_REVIEW','native_fills_reconciled':False,'edge_status':'UNVERIFIED'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('journal'); args=parser.parse_args()
    print(json.dumps(audit(decode(Path(args.journal).read_bytes())),indent=2))
