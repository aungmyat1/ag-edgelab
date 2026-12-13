"""Known-baseline quote decomposition; no strategy replay or broker order API."""
from datetime import datetime, timezone
from decimal import Decimal as D, ROUND_CEILING, ROUND_FLOOR
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT=Path(__file__).resolve().parent
COMMON=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files'
BASE=COMMON/'EdgeLab_OR4H_Isolated_Execution/R_20261211T054051Z'
CANON=COMMON/'EdgeLab_OR4H_Sprint1/R_20261211_COST_DATA_V1/canonical_trades.jsonl'
OUT=COMMON/'EdgeLab_OR4H_BaselineQuoteAudit/R_20261211_V1'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2,default=str)+'\n',encoding='utf-8',newline='\n')


def recover_entry_spread(entry,stop,pct,grid=D('.01')):
    entry,stop,pct=map(D,(entry,stop,pct))
    distance=abs(entry-stop)
    if distance<=0 or pct<0 or grid<=0:raise ValueError('Invalid entry geometry')
    # PrintFormat %.8f rounding interval; logged executable/stop prices are on
    # the verified 0.01 grid. Require a unique grid point rather than guessing.
    error=D('.000000005')
    low=max(D(0),(pct-error)*distance/100)
    high=(pct+error)*distance/100
    first=(low/grid).to_integral_value(rounding=ROUND_CEILING)*grid
    last=(high/grid).to_integral_value(rounding=ROUND_FLOOR)*grid
    return {'rounding_interval':[str(low),str(high)],
            'spread_price':str(first) if first==last and first<=high else None}


def exit_candidates(rows,side,exit_price,second):
    price=D(exit_price);spreads=[];all_spreads=[]
    for row in rows:
        if int(row['time'])!=second:continue
        bid=D(str(float(row['bid'])));ask=D(str(float(row['ask'])))
        if not bid.is_finite() or not ask.is_finite() or bid<=0 or ask<bid:continue
        # Native BTCUSD price fields have two decimals. Reject unexpected
        # off-grid prices rather than rounding an unrelated quote into a match.
        rb=bid.quantize(D('.01'));ra=ask.quantize(D('.01'))
        if abs(rb-bid)>D('.0000001') or abs(ra-ask)>D('.0000001'):continue
        spread=ra-rb;all_spreads.append(spread)
        if (rb if side=='LONG' else ra)==price:spreads.append(spread)
    return {'valid_same_second_quotes':len(all_spreads),'fill_price_matches':len(spreads),
        'matching_spread_min':str(min(spreads)) if spreads else None,
        'matching_spread_max':str(max(spreads)) if spreads else None,
        'same_second_spread_min':str(min(all_spreads)) if all_spreads else None,
        'same_second_spread_max':str(max(all_spreads)) if all_spreads else None,
        'scope':'Matching candidates, not an identified tester fill tick; native exit lacks milliseconds.'}


def main():
    import MetaTrader5 as mt5
    import numpy as np
    if OUT.exists():raise RuntimeError('Refuse overwrite')
    OUT.mkdir(parents=True)
    for item in json.loads((BASE/'FINAL_MANIFEST.json').read_text())['files']:
        if sha(BASE/item['path'])!=item['sha256']:raise ValueError('Baseline evidence changed')
    trades=[json.loads(line) for line in CANON.read_text().splitlines() if line.strip()]
    if len(trades)!=92 or len({r['trade_id'] for r in trades})!=92:raise ValueError('Population mismatch')
    plans={}
    log=(BASE/'or4h_native_background/agent_bounded.utf8.log').read_text(encoding='utf-8-sig')
    for line in log.splitlines():
        if 'OR4H_PLAN ' in line:
            p=dict(re.findall(r'(\w+)=([^\s]+)',line.split('OR4H_PLAN ',1)[1]));plans[p['id']]=p
    runtime=Path.home()/'AppData/Local/EdgeLab/MT5Research'
    cache=runtime/'bases/VTMarkets-Demo/ticks/BTCUSD'
    original=json.loads((ROOT/'isolated_execution_preparation.json').read_text())['copied_files'][:3]
    hashes={Path(item['source']).name:sha(cache/Path(item['source']).name) for item in original}
    if any(hashes[Path(item['source']).name]!=item['sha256'] for item in original):raise ValueError('Original tick cache mismatch')
    output={'contract_sha256':sha(ROOT/'BASELINE_QUOTE_AUDIT_CONTRACT.json'),'canonical_trades_sha256':sha(CANON),
        'cache_before':hashes,'broker_order_calls':0,'new_backtests':0,'OOS_opened':False,'rows':[]}
    write(OUT/'progress.json',output)
    if not mt5.initialize(str(runtime/'terminal64.exe'),timeout=10000,portable=True):raise RuntimeError(mt5.last_error())
    try:
        ti=mt5.terminal_info();ai=mt5.account_info();si=mt5.symbol_info('BTCUSD')
        if Path(ti.data_path).resolve()!=runtime.resolve() or ai.server!='VTMarkets-Demo' or ai.currency!='USD':raise ValueError('Wrong research connection')
        if ti.trade_allowed or not ti.tradeapi_disabled or ti.dlls_allowed:raise ValueError('Research guards not confirmed')
        if si.trade_contract_size!=1 or si.point!=.01 or si.trade_tick_size!=.01:raise ValueError('Contract changed')
        for i,t in enumerate(trades):
            p=plans[t['candidate_id']]
            entry=recover_entry_spread(p['entry'],p['sl'],p['spread_pct'])
            if entry['spread_price'] is None:raise ValueError('No unique entry spread grid point')
            sec=int(datetime.strptime(t['exit_time_broker'],'%Y.%m.%d %H:%M:%S').replace(tzinfo=timezone.utc).timestamp())
            ticks=mt5.copy_ticks_range('BTCUSD',sec,sec+1,mt5.COPY_TICKS_ALL)
            row={'trade_id':t['trade_id'],'side':t['side'],'volume':t['volume'],'entry_spread':entry,
                'entry_requested_price':t['planned_entry_price'],'entry_fill_price':t['entry_price'],
                'signed_entry_slippage_price':str((D(t['entry_price'])-D(t['planned_entry_price']))*(1 if t['side']=='LONG' else -1)),
                'exit_second_broker':t['exit_time_broker'],'request_raw_epochs':[sec,sec+1],'last_error':mt5.last_error()}
            if ticks is None:row['exit_status']='API_ERROR'
            elif any(not sec<=int(r['time'])<=sec+1 for r in ticks):row['exit_status']='OUT_OF_REQUEST_RANGE'
            else:
                filename=f'exit_{i:03d}.npz';np.savez_compressed(OUT/filename,ticks=ticks)
                row['raw_capture']={'file':filename,'sha256':sha(OUT/filename)}
                row['exit_status']='READ' if len(ticks) else 'EMPTY_RESPONSE'
                row['exit_candidates']=exit_candidates(ticks,t['side'],t['exit_price'],sec)
                c=row['exit_candidates']
                if c['fill_price_matches']:
                    row['conditional_roundtrip_spread_usd_interval']=[str((D(entry['spread_price'])+D(c[k]))/2*D(t['volume']))
                        for k in ('matching_spread_min','matching_spread_max')]
            output['rows'].append(row);write(OUT/'progress.json',output)
            if (i+1)%10==0:print(f'Captured {i+1}/92 exit windows',flush=True)
        output['cache_after']={name:sha(cache/name) for name in hashes}
        output['cache_hashes_unchanged']=output['cache_after']==hashes
        write(OUT/'quote_decomposition.json',output)
        print('Completed 92 known-baseline quote queries',flush=True)
    finally:mt5.shutdown()


if __name__=='__main__':main()
