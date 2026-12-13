"""Audit complete trace closure and compare native rows; never infer unobserved outcomes."""
import argparse
from collections import Counter
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import hashlib
import json
from pathlib import Path

PREFIX='P1489_OBS '
BASELINE=Path(r'C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\EdgeLab_P1488_PivotOnly_20261211\evidence\R_P1488_FIRST_20261211T0137')
BASELINE_MANIFEST_SHA='04ea9ff0d8f9d25bad87c152af1e39fe9802f4b418911feac37ef6ff1d57db3a'
REASONS={'RETURN_TRUE','RESEARCH_CONTEXT_OR_MAGIC','QUOTE_READ_FAILED','INVALID_QUOTE',
         'INVALID_PIVOT_LEVEL','PIVOT_WRONG_SIDE_OF_MARKET','EXISTING_POSITION_OR_ORDER',
         'MARKET_REQUEST_NOT_DONE_OR_PLACED','BUY_STOP_NOT_BELOW_ENTRY','BUY_LIMIT_REQUEST_FALSE',
         'SELL_STOP_NOT_ABOVE_ENTRY','SELL_LIMIT_REQUEST_FALSE','UNSUPPORTED_EXECUTION_MODE',
         'INVALID_STOP_DISTANCE','BROKER_MIN_STOP_DISTANCE','SPREAD_TO_STOP',
         'RISK_METRICS_UNAVAILABLE','VOLUME_ZERO_AFTER_SPLIT','INSUFFICIENT_MARGIN'}


def decimal(value):
    number=Decimal(str(value))
    if not number.is_finite():
        raise ValueError('Nonfinite number')
    return number


def decode(raw):
    if raw[:2] in (b'\xff\xfe',b'\xfe\xff'):
        return raw.decode('utf-16'),'utf-16-bom'
    if b'\x00' in raw[:256]:
        raise ValueError('BOM-less NUL-containing log: specify/verify source encoding, do not silently guess')
    return raw.decode('utf-8-sig'),'utf-8-sig'


def audit_text(text):
    signals={}; metadata={}; active=None; attempts=[]; ends={}; summaries=[]
    for line in text.splitlines():
        if PREFIX not in line:
            continue
        event=json.loads(line.split(PREFIX,1)[1])
        kind=event.get('type')
        if summaries:
            raise ValueError('Trace records after summary')
        if kind=='signal':
            sid=event['signal']
            if type(sid) is not int or sid!=len(signals)+1 or active is not None:
                raise ValueError('Duplicate/nonsequential/overlapping signal')
            signals[sid]=[];metadata[sid]=event;active=sid
        elif kind=='attempt':
            if active is None or type(event['signal']) is not int or event['signal']!=active:
                raise ValueError('Attempt without its active signal')
            if any(x['returned'] for x in signals[active]):
                raise ValueError('Further retry after return true')
            if type(event['attempt']) is not int or event['attempt']!=len(attempts)+1:
                raise ValueError('Missing/duplicate/nonsequential attempt')
            if event['retry']!=len(signals[active])+1 or type(event['retry']) is not int:
                raise ValueError('Retry population mismatch')
            if type(event['returned']) is not bool or type(event['request_called']) is not bool:
                raise ValueError('Invalid Boolean field')
            for key in ['request_bool','quote_read','risk_entered','risk_quote_read','risk_passed',
                        'broker_min_read','margin_called','margin_ok']:
                if type(event[key]) is not bool:
                    raise ValueError('Invalid observation Boolean')
            if event['reason'] not in REASONS:
                raise ValueError('Unclassified/unknown first failure')
            if event['returned'] != (event['reason']=='RETURN_TRUE'):
                raise ValueError('Return/reason contradiction')
            if not event['request_called'] and any(event.get(k,0) for k in ['retcode','order','deal']):
                raise ValueError('Stale broker result attached to an uncalled request')
            if event['returned'] and not event['request_called']:
                raise ValueError('Return true without observed request')
            risk_reasons={'INVALID_STOP_DISTANCE','BROKER_MIN_STOP_DISTANCE','SPREAD_TO_STOP',
                          'RISK_METRICS_UNAVAILABLE','VOLUME_ZERO_AFTER_SPLIT','INSUFFICIENT_MARGIN'}
            if event['reason'] in risk_reasons and (not event['risk_entered'] or event['request_called']):
                raise ValueError('Risk rejection attached to wrong stage')
            if event['reason']=='SPREAD_TO_STOP' and not event['risk_quote_read']:
                raise ValueError('Spread rejection without its observed risk quote')
            if event['returned'] and (not event['request_bool'] or not event['risk_passed']):
                raise ValueError('Returned true contradicts recorded call/risk result')
            for key in ['entry','stop','tp','ask','bid','risk_ask','risk_bid','spread_to_stop_pct','raw_lots','lots']:
                decimal(event[key])
            attempts.append(event);signals[active].append(event)
        elif kind=='signal_end':
            if active is None or event['signal']!=active or active in ends:
                raise ValueError('Duplicate or orphan signal end')
            if event['disposition'] not in {'EXISTING_POSITION_OR_ORDER','SIGNAL_BAR_EXPIRED',
                                           'RETURN_TRUE','EXISTING_ORDER_OR_POSITION',
                                           'RETRIES_CONSUMED','ALGORITHM_END_ACTIVE'}:
                raise ValueError('Unknown/lost signal disposition')
            ends[active]=event['disposition'];active=None
        elif kind=='summary':
            summaries.append(event)
        else:
            raise ValueError('Unknown trace event')
    if active is not None or set(signals)!=set(ends) or len(summaries)!=1 or not attempts:
        raise ValueError('Incomplete or empty trace: missing summary/end/outcomes')
    summary=summaries[0]
    actual={'signals':len(signals),'signal_ends':len(ends),'attempts':len(attempts),
            'results':len(attempts),'returned_true':sum(x['returned'] for x in attempts),
            'parent_signals':len(signals),'parent_attempts':len(attempts)}
    if any(type(summary.get(k)) is not int or summary[k]!=v for k,v in actual.items()):
        raise ValueError('Summary/parent/derived closure mismatch')
    fallback=[line for line in text.splitlines() if any(t in line.lower() for t in
              ['real ticks absent','real ticks discarded','every tick generation used','no real ticks'])]
    return {'status':'PASS_TRACE_CLOSURE' if not fallback else 'TRACE_CLOSED_MIXED_TICK_DISCLOSURES',
            'counts':actual,'first_failure_counts':dict(Counter(x['reason'] for x in attempts)),
            'signal_reason_sets':{str(k):sorted(set(x['reason'] for x in v)) for k,v in signals.items()},
            'signal_metadata':{str(k):v for k,v in metadata.items()},
            'attempt_first_failures':[{k:x.get(k) for k in ['attempt','signal','retry','server','reason',
                                      'returned','request_called','request_bool','retcode','entry','stop','ask','bid',
                                      'quote_read','quote_time','risk_entered','risk_quote_read',
                                      'risk_ask','risk_bid','spread_to_stop_pct','broker_min_read',
                                      'broker_min_stop','raw_lots','lots','margin_called','margin_ok']} for x in attempts],
            'signal_dispositions':dict(Counter(ends.values())),
            'fallback_lines':fallback,'parity':'NOT_CHECKED','edge_status':'UNVERIFIED'}


def records(data):
    if not isinstance(data,dict) or not isinstance(data.get('records'),list):
        raise ValueError('Expected native table JSON with records array')
    return data['records']


def deal_rows(data):
    rows=[];remaining=Decimal(0);positions=0;net=Decimal(0)
    for row in records(data):
        direction=str(row.get('Direction','')).lower()
        if direction not in ('in','out'):
            if row.get('Symbol')=='BTCUSD':
                raise ValueError('Unrecognized BTCUSD deal direction')
            continue  # Native balance/summary rows are not trades.
        if row['Symbol']!='BTCUSD' or row['Type'] not in ('buy','sell'):
            raise ValueError('Unexpected traded symbol/type')
        volume=decimal(row['Volume'])
        if volume<=0:
            raise ValueError('Invalid deal volume')
        if direction=='in':
            if remaining:
                raise ValueError('Unexpected overlapping positions')
            remaining=volume;positions+=1
        else:
            remaining-=volume
            if remaining<0:
                raise ValueError('Exit volume exceeds entry')
        money=tuple(decimal(row[k]) for k in ('Commission','Swap','Profit'))
        net+=sum(money)
        rows.append((datetime.strptime(row['Time'],'%Y.%m.%d %H:%M:%S').isoformat(),
                     row['Symbol'],row['Type'],direction,str(volume.normalize()),
                     str(decimal(row['Price']).normalize()),
                     *(str(x.normalize()) for x in money),row.get('Comment','')))
    if remaining or not rows:
        raise ValueError('Incomplete/empty closed-position population')
    return rows,positions,net


def entry_order_rows(data):
    rows=[]
    for row in records(data):
        if row.get('Symbol')!='BTCUSD' or row.get('Type') not in ('buy limit','sell limit'):
            continue
        # Only the legacy sealed export's price header is an unresolved index;
        # its entry-price values themselves are numeric. Corrected exports use Price.
        price=row.get('Price',row.get('163'))
        volume=tuple(str(decimal(x.strip()).normalize()) for x in str(row['Volume']).split('/'))
        rows.append((row['Open Time'],row['Type'],volume,str(decimal(price).normalize()),
                     str(decimal(row['S / L']).normalize()),str(decimal(row['T / P']).normalize()),
                     row.get('Comment','')))
    if not rows:
        raise ValueError('No entry-order plans exported')
    return rows


def compare_native(base_deals,new_deals,base_orders,new_orders,base_report,new_report):
    old,old_positions,old_net=deal_rows(base_deals)
    new,new_positions,new_net=deal_rows(new_deals)
    if len(old)!=12 or old_positions!=5 or old_net!=Decimal('-41.22'):
        raise ValueError('Wrong reference baseline population')
    mismatches=[]
    if old!=new:mismatches.append('native_deal_rows')
    if entry_order_rows(base_orders)!=entry_order_rows(new_orders):mismatches.append('entry_order_plans')
    places={'profit':2,'gross_profit':2,'gross_loss':2,'profit_factor':4,
            'generated_ticks':0,'generated_bars':0,'deals':0,'trades':0,
            'max_drawdown_equity':2,'drawdown_percent_equity':2,
            'max_drawdown_balance':2,'drawdown_percent_balance':2}
    for key,precision in places.items():
        quantum=Decimal(1).scaleb(-precision)
        if decimal(base_report[key]).quantize(quantum,rounding=ROUND_HALF_UP)!=decimal(new_report[key]).quantize(quantum,rounding=ROUND_HALF_UP):
            mismatches.append('report.'+key)
    return {'status':'PASS_OBSERVED_NATIVE_PARITY' if not mismatches else 'FAIL_PARITY',
            'mismatches':mismatches,'reference_positions':old_positions,'candidate_positions':new_positions,
            'reference_deals':len(old),'candidate_deals':len(new),'reference_net':str(old_net),
            'candidate_net':str(new_net),'ticket_ids_compared':False,
            'scope':'Entry plans, full trading-deal sequence and named displayed report metrics only; not universal behavior or independent tick certification'}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('journal',type=Path)
    parser.add_argument('--candidate-deals',type=Path)
    parser.add_argument('--candidate-orders',type=Path)
    parser.add_argument('--candidate-report',type=Path)
    parser.add_argument('--baseline',type=Path,default=BASELINE)
    args=parser.parse_args()
    raw=args.journal.read_bytes();text,encoding=decode(raw);out=audit_text(text)
    out.update(journal_sha256=hashlib.sha256(raw).hexdigest(),encoding=encoding)
    supplied=[args.candidate_deals,args.candidate_orders,args.candidate_report]
    if any(supplied) and not all(supplied):
        raise ValueError('Supply all three native candidate exports for parity')
    if all(supplied):
        load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
        if hashlib.sha256((args.baseline/'artifact_manifest.json').read_bytes()).hexdigest()!=BASELINE_MANIFEST_SHA:
            raise ValueError('Wrong reference manifest identity')
        baseline_manifest=load(args.baseline/'artifact_manifest.json')
        for entry in baseline_manifest['files']:
            item=args.baseline/entry['name']
            if hashlib.sha256(item.read_bytes()).hexdigest()!=entry['sha256']:
                raise ValueError('Reference sealed artifact hash mismatch')
        out['parity']=compare_native(load(args.baseline/'deals.json'),load(args.candidate_deals),
                                    load(args.baseline/'orders.json'),load(args.candidate_orders),
                                    load(args.baseline/'native_report.json'),load(args.candidate_report))
    print(json.dumps(out,indent=2))
    raise SystemExit(0 if out['status']=='PASS_TRACE_CLOSURE' and
                     (out['parity']=='NOT_CHECKED' or out['parity']['status']=='PASS_OBSERVED_NATIVE_PARITY') else 1)
