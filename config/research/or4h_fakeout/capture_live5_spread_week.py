"""Fixed-budget Live 5 quote history only; no orders, chart or settings changes."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import hashlib
import json
import subprocess
import sys

ROOT=Path(__file__).resolve().parent
OUT=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Live5_SpreadWeek/R_20261211_V1'


def write(p,d):p.write_text(json.dumps(d,indent=2,default=str)+'\n',encoding='utf-8',newline='\n')


def main():
    import MetaTrader5 as mt5
    import numpy as np
    terminal=Path('C:/Program Files/VT Markets MT5 Live/terminal64.exe')
    check=subprocess.run(['powershell','-NoProfile','-Command',
        "[bool](Get-CimInstance Win32_Process -Filter \"name='terminal64.exe'\" | Where-Object { $_.ExecutablePath -eq 'C:\\Program Files\\VT Markets MT5 Live\\terminal64.exe' })"],capture_output=True,text=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    if check.stdout.strip()!='True':raise RuntimeError('Owner live terminal not running')
    if OUT.exists():raise RuntimeError('Refuse overwrite')
    OUT.mkdir(parents=True)
    if not mt5.initialize(str(terminal),timeout=10000):raise RuntimeError(mt5.last_error())
    try:
        ti=mt5.terminal_info();ai=mt5.account_info();si=mt5.symbol_info('BTCUSD');q=mt5.symbol_info_tick('BTCUSD')
        if Path(ti.path).resolve()!=terminal.parent.resolve() or ai.server!='VTMarkets-Live 5' or ai.trade_mode!=2 or ai.currency!='USD':raise ValueError('Venue mismatch')
        if si is None or q is None:raise ValueError('Exact BTCUSD unavailable')
        day=datetime.fromtimestamp(q.time,timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)
        offsets=[0,240,420,640,660,840,1080,1420]
        requests=[]
        for back in range(7,0,-1):
            base=day-timedelta(days=back)
            for minute in offsets:
                start=base+timedelta(minutes=minute)
                requests.append({'from':int(start.timestamp()),'to_exclusive':int(start.timestamp())+1200,
                    'raw_date':start.strftime('%Y.%m.%d'),'slot':start.strftime('%H:%M'),
                    'weekday_raw_label':start.strftime('%A'),'weekend_raw_label':start.weekday()>=5})
        contract=ROOT/'LIVE5_SPREAD_COVERAGE_CONTRACT.json'
        plan={'captured_utc':datetime.now(timezone.utc).isoformat(),'contract_sha256':hashlib.sha256(contract.read_bytes()).hexdigest(),
            'server':ai.server,'company':ai.company,'currency':ai.currency,'trade_mode':ai.trade_mode,
            'latest_quote_raw_epoch':q.time,'point':si.point,'contract_size':si.trade_contract_size,
            'requests':requests,'broker_order_calls':0,'settings_changed':False,'new_backtests':0,'OOS_evaluation':False,
            'timestamp_note':'Native raw epoch labels; no independently attested UTC conversion inferred.'}
        write(OUT/'capture_plan.json',plan) # pinned before first historical query
        rows=[];pooled=[]
        for i,req in enumerate(requests):
            if mt5.account_info().server!='VTMarkets-Live 5':raise ValueError('Account changed during read')
            ticks=mt5.copy_ticks_range('BTCUSD',req['from'],req['to_exclusive'],mt5.COPY_TICKS_ALL)
            row=dict(req,last_error=mt5.last_error())
            if ticks is None:row.update(status='API_ERROR',count=None)
            elif any(not req['from']<=int(t['time'])<=req['to_exclusive'] for t in ticks):row.update(status='OUT_OF_REQUEST_RANGE',count=len(ticks))
            else:
                file=OUT/f'quotes_{i:02d}.npz';np.savez_compressed(file,ticks=ticks)
                selected=ticks[ticks['time']<req['to_exclusive']]
                valid=selected[(selected['bid']>0)&(selected['ask']>=selected['bid'])&np.isfinite(selected['bid'])&np.isfinite(selected['ask'])]
                spreads=valid['ask']-valid['bid']
                row.update(status='READ' if len(selected) else 'EMPTY_RESPONSE',count=len(selected),valid_quotes=len(valid),
                    raw_file=file.name,raw_sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                    spread_price_quantiles=dict(zip(['p50','p75','p95','p99','max'],map(float,np.quantile(spreads,[.5,.75,.95,.99,1])))) if len(spreads) else None)
                if len(spreads):pooled.append(spreads)
            rows.append(row);write(OUT/'window_results.json',rows)
            if (i+1)%8==0:print(f'Captured {i+1}/56 cost-only windows',flush=True)
        all_spreads=np.concatenate(pooled) if pooled else np.array([])
        summary={'windows':56,'status_counts':{k:sum(r['status']==k for r in rows) for k in sorted({r['status'] for r in rows})},
            'valid_quote_updates':int(len(all_spreads)),
            'pooled_spread_price_quantiles':dict(zip(['p50','p75','p95','p99','max'],map(float,np.quantile(all_spreads,[.5,.75,.95,.99,1])))) if len(all_spreads) else None,
            'first_raw_date':requests[0]['raw_date'],'last_raw_date':requests[-1]['raw_date'],
            'scope':'Fixed sampled windows, quote-update weighted; incomplete-week archive and current-venue evidence, not historical August/September cost authority.',
            'execution_cost_bound':None,'edge_status':'UNVERIFIED','new_backtests':0,'OOS_evaluation':False}
        write(OUT/'summary.json',summary);print(json.dumps(summary,indent=2),flush=True)
    finally:mt5.shutdown()


if __name__=='__main__':main()
