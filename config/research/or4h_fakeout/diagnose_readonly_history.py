"""Bounded read-only SDK probes. No trading, symbol selection or terminal settings."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import math


def write(path, value):
    path.write_text(json.dumps(value,indent=2,default=str)+'\n',encoding='utf-8',newline='\n')


def research_guards_confirmed(record):
    """Require explicit native booleans; a missing field is not a safe default."""
    terminal=record.get('terminal',{})
    return (terminal.get('trade_allowed') is False
            and terminal.get('tradeapi_disabled') is True
            and terminal.get('dlls_allowed') is False)


def summarize_ticks(rows, start, end):
    if rows is None:
        return {'status':'API_ERROR','count':None}
    if len(rows)==0:
        return {'status':'EMPTY_RESPONSE_NOT_RETENTION_PROOF','count':0}
    if any(not start<=int(t['time'])<=end for t in rows):
        return {'status':'OUT_OF_REQUEST_RANGE','count':len(rows)}
    if any(int(rows[i]['time'])<int(rows[i-1]['time']) for i in range(1,len(rows))):
        return {'status':'NONCHRONOLOGICAL_RESPONSE','count':len(rows)}
    quotes=[(float(t['ask'])-float(t['bid'])) for t in rows
        if math.isfinite(float(t['bid'])) and math.isfinite(float(t['ask'])) and t['bid']>0 and t['ask']>=t['bid']]
    quotes.sort()
    def quantile(q):
        if not quotes:return None
        pos=(len(quotes)-1)*q; lo=int(pos); hi=min(lo+1,len(quotes)-1)
        return quotes[lo]+(quotes[hi]-quotes[lo])*(pos-lo)
    return {'status':'VALID_RANGE_RESPONSE','count':len(rows),'first':int(rows[0]['time']),
        'last':int(rows[-1]['time']),'valid_bid_ask_quotes':len(quotes),
        'spread_price_units':{'median':quantile(.5),'p75':quantile(.75),'p95':quantile(.95),'max':max(quotes) if quotes else None},
        'scope':'Quote-update-weighted distribution for this exact short probe, not time-weighted or live-account cost authority.'}


def main(output, probe):
    import MetaTrader5 as mt5
    import numpy as np
    runtime=Path.home()/'AppData/Local/EdgeLab/MT5Research'
    output.mkdir(parents=True,exist_ok=True)
    record={'probe':probe,'captured_at_utc':datetime.now(timezone.utc).isoformat(),
            'sdk_version':mt5.__version__,'sdk_module':mt5.__file__,'broker_order_calls':0}
    target=output/(probe+'.json')
    write(target,dict(record,status='INITIALIZING'))
    if not mt5.initialize(str(runtime/'terminal64.exe'),timeout=10000,portable=True):
        write(target,dict(record,status='INITIALIZATION_FAILED',error=mt5.last_error()));return
    try:
        terminal=mt5.terminal_info()
        if Path(terminal.data_path).resolve()!=runtime.resolve():raise RuntimeError('Wrong terminal')
        account=mt5.account_info()
        record['terminal']={k:getattr(terminal,k,None) for k in ('build','connected','maxbars','trade_allowed','tradeapi_disabled','dlls_allowed','ping_last')}
        record['account']={k:getattr(account,k,None) for k in ('server','company','currency','trade_mode')}
        record['account_type_authority']='Trade mode identifies demo/live; Standard STP product tier is not proved by this API.'
        symbol=mt5.symbol_info('BTCUSD')
        if symbol is None:raise RuntimeError('BTCUSD not found; no symbol selection mutation performed')
        names=('name','path','visible','select','digits','point','spread','spread_float','trade_contract_size',
               'trade_tick_size','trade_tick_value','trade_tick_value_profit','trade_tick_value_loss',
               'volume_min','volume_step','volume_max','trade_stops_level','trade_freeze_level','trade_calc_mode',
               'swap_mode','swap_long','swap_short','swap_rollover3days','swap_sunday','swap_monday','swap_tuesday',
               'swap_wednesday','swap_thursday','swap_friday','swap_saturday','currency_profit','currency_margin')
        record['symbol']={k:getattr(symbol,k,None) for k in names}
        record['symbol_snapshot_scope']='Current research account specification; not historical or Standard STP live attestation.'
        tick=mt5.symbol_info_tick('BTCUSD')
        record['latest_quote']=dict(time=tick.time,time_msc=tick.time_msc,bid=tick.bid,ask=tick.ask) if tick else None
        if probe=='snapshot':
            write(target,dict(record,status='READ_ONLY_SNAPSHOT_COMPLETE'));return
        if probe=='recent':
            if tick is None:raise RuntimeError('No latest quote')
            start,end=int(tick.time)-60,int(tick.time)
        else:
            windows={'known_aug02':('2026-08-02T04:15:00','2026-08-02T04:16:00'),
                     'known_aug02_datetime':('2026-08-02T04:15:00','2026-08-02T04:16:00'),
                     'm1_integer':('2026-08-02T04:15:00','2026-08-02T04:16:00'),
                     'm1_datetime':('2026-08-02T04:15:00','2026-08-02T04:16:00'),
                     'aug15_gap':('2026-08-15T07:00:00','2026-08-15T07:01:00'),
                     'aug29_present':('2026-08-29T07:00:00','2026-08-29T07:01:00'),
                     'aug29_gap':('2026-08-29T08:00:00','2026-08-29T08:01:00'),
                     'aug15_full':('2026-08-15T07:00:00','2026-08-15T10:59:59'),
                     'aug29_full':('2026-08-29T07:00:00','2026-08-29T10:59:59')}
            start,end=[int(datetime.fromisoformat(s).replace(tzinfo=timezone.utc).timestamp()) for s in windows[probe]]
        record['raw_epoch_request']={'from':start,'to':end,'note':'Explicit numeric SDK labels; not independently certified as broker-time or UTC labels.'}
        write(target,dict(record,status='QUERY_IN_PROGRESS'))
        before=time.monotonic()
        bounds=[datetime.fromtimestamp(t,timezone.utc) for t in (start,end)] if probe.endswith('_datetime') else (start,end)
        if probe.startswith('m1_'):
            rows=mt5.copy_rates_range('BTCUSD',mt5.TIMEFRAME_M1,*bounds)
        else:
            rows=mt5.copy_ticks_range('BTCUSD',*bounds,mt5.COPY_TICKS_ALL)
        record['elapsed_seconds']=time.monotonic()-before
        record['last_error']=mt5.last_error()
        if probe.startswith('m1_'):
            record['result']={'status':'API_ERROR' if rows is None else
                ('VALID_RANGE_RESPONSE' if all(start<=int(r['time'])<=end for r in rows) else 'OUT_OF_REQUEST_RANGE'),
                'count':len(rows) if rows is not None else None,
                'times':[int(r['time']) for r in rows] if rows is not None else None}
        else:
            record['result']=summarize_ticks(rows,start,end)
            if rows is not None:
                bins,counts=np.unique(rows['time']//300*300,return_counts=True)
                record['five_minute_counts']=dict(zip(map(str,bins),map(int,counts)))
        if rows is not None:
            raw=output/(probe+'_ticks.npz');assert not raw.exists()
            np.savez_compressed(raw,ticks=rows)
            record['raw_capture']={'path':raw.name,'sha256':hashlib.sha256(raw.read_bytes()).hexdigest()}
        write(target,dict(record,status='READ_ONLY_PROBE_COMPLETE'))
    finally:
        mt5.shutdown()


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output',type=Path)
    p.add_argument('probe',choices=['snapshot','recent','known_aug02','aug15_gap','aug29_present','aug29_gap',
        'known_aug02_datetime','m1_integer','m1_datetime','aug15_full','aug29_full'])
    args=p.parse_args();main(args.output,args.probe)
