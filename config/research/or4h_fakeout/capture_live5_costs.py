"""Read-only capture from the owner's already-open Live 5 terminal. No credentials."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys


def write(path, data):
    path.write_text(json.dumps(data,indent=2,default=str,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


def main(out):
    import MetaTrader5 as mt5
    import numpy as np
    terminal=Path('C:/Program Files/VT Markets MT5 Live/terminal64.exe')
    # Do not launch a saved live profile if the owner has closed the terminal.
    check=subprocess.run(['powershell','-NoProfile','-Command',
        "[bool](Get-CimInstance Win32_Process -Filter \"name='terminal64.exe'\" | Where-Object { $_.ExecutablePath -eq 'C:\\Program Files\\VT Markets MT5 Live\\terminal64.exe' })"],
        capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW,check=True)
    if check.stdout.strip()!='True':raise RuntimeError('Owner live terminal not already running')
    if out.exists():raise RuntimeError('Refuse to overwrite capture')
    out.mkdir(parents=True)
    now=datetime.now(timezone.utc)
    if not mt5.initialize(str(terminal),timeout=10000):raise RuntimeError(('Connection failed',mt5.last_error()))
    try:
        info=mt5.terminal_info();account=mt5.account_info()
        if Path(info.path).resolve()!=terminal.parent.resolve():raise RuntimeError('Wrong installation')
        if account.server!='VTMarkets-Live 5' or account.trade_mode!=mt5.ACCOUNT_TRADE_MODE_REAL:
            raise RuntimeError('Not the intended real Live 5 connection')
        result={'captured_utc':now.isoformat(),'scope':'Current live venue costs, not strategy outcome evaluation',
            'broker_order_calls':0,'settings_changed':False,'account_switched':False,
            'account':{k:getattr(account,k,None) for k in ('server','company','currency','trade_mode')},
            'product_tier':'Standard STP owner-declared; not independently exposed by account_info',
            'terminal':{k:getattr(info,k,None) for k in ('build','connected','trade_allowed','tradeapi_disabled','dlls_allowed')}}
        symbol=mt5.symbol_info('BTCUSD')
        if symbol is None:raise RuntimeError('Exact BTCUSD unavailable; no guessed suffix/selection')
        keys=('name','path','description','digits','point','trade_contract_size','trade_tick_size',
            'trade_tick_value','trade_tick_value_profit','trade_tick_value_loss','currency_profit','currency_margin',
            'volume_min','volume_step','volume_max','trade_stops_level','trade_freeze_level','spread','spread_float',
            'trade_calc_mode','swap_mode','swap_long','swap_short','swap_rollover3days')
        result['symbol']={k:getattr(symbol,k,None) for k in keys}
        tick=mt5.symbol_info_tick('BTCUSD')
        if tick is None:raise RuntimeError('No current quote')
        result['quote']={k:getattr(tick,k,None) for k in ('time','time_msc','bid','ask')}
        result['sdk_epoch_note']='Raw SDK numeric timestamps preserved; no broker-to-UTC offset inferred from them.'
        write(out/'live5_snapshot.json',result)
        start,end=int(tick.time)-1800,int(tick.time)
        ticks=mt5.copy_ticks_range('BTCUSD',start,end,mt5.COPY_TICKS_ALL)
        result['tick_error']=mt5.last_error()
        if ticks is None:
            result['spread_sample']={'status':'UNAVAILABLE','error':result['tick_error']}
        elif len(ticks) and any(not start<=int(t['time'])<=end for t in ticks):
            result['spread_sample']={'status':'OUT_OF_REQUEST_RANGE','count':len(ticks)}
        else:
            raw=out/'live5_recent_ticks.npz';np.savez_compressed(raw,ticks=ticks)
            values=[float(t['ask']-t['bid']) for t in ticks if math.isfinite(float(t['bid']))
                and math.isfinite(float(t['ask'])) and t['bid']>0 and t['ask']>=t['bid']]
            result['spread_sample']={'status':'VALID_RANGE_RESPONSE' if len(ticks) else 'EMPTY_RESPONSE',
                'request_raw_epoch':[start,end],'count':len(ticks),'valid_quotes':len(values),
                'price_units':dict(zip(['median','p75','p95','max'],map(float,np.quantile(values,[.5,.75,.95,1])))) if values else None,
                'weighting':'Quote-update weighted; one 30-minute window only, not full session/rollover/weekend coverage',
                'raw_file':raw.name,'raw_sha256':hashlib.sha256(raw.read_bytes()).hexdigest()}
        write(out/'live5_snapshot.json',result)
        # Cost-only evidence: no PnL, balance, account number/name or raw tickets.
        # Preserve query bounds; UTC request semantics remain explicitly stated.
        history_start=datetime(2026,8,1,tzinfo=timezone.utc)
        deals=mt5.history_deals_get(history_start,now)
        history={'request_utc':[history_start.isoformat(),now.isoformat()], 'last_error':mt5.last_error(),
            'status':'API_ERROR' if deals is None else 'READ','scope':'BTCUSD execution-cost fields only; no strategy performance evaluation',
            'rows':[]}
        if deals is not None:
            for deal in deals:
                if deal.symbol!='BTCUSD' or deal.type not in (mt5.DEAL_TYPE_BUY,mt5.DEAL_TYPE_SELL):continue
                row={k:getattr(deal,k,None) for k in ('time','time_msc','type','entry','volume','price','commission','swap','fee')}
                row['deal_ref']=hashlib.sha256(('live5-cost:'+str(deal.ticket)).encode()).hexdigest()
                row['position_ref']=hashlib.sha256(('live5-position:'+str(deal.position_id)).encode()).hexdigest()
                history['rows'].append(row)
        write(out/'live5_cost_history.json',history)
        write(out/'live5_snapshot.json',result)
        print(json.dumps({'status':'LIVE5_READ_ONLY_CAPTURE_COMPLETE','server':account.server,
            'symbol':symbol.name,'spread_sample':result['spread_sample'],'BTCUSD_cost_deals':len(history['rows'])},indent=2))
    finally:
        mt5.shutdown()


if __name__=='__main__':main(Path(sys.argv[1]))
