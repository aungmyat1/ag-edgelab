"""Read-only broker order/fill reference; does not invent client latency evidence."""
from datetime import datetime,timezone
from pathlib import Path
import hashlib
import json
import subprocess

OUT=Path.home()/'AppData/Roaming/MetaQuotes/Terminal/Common/Files/EdgeLab_OR4H_Live5_ExecutionReference/R_20261211_V1'


def main():
    import MetaTrader5 as mt5
    terminal=Path('C:/Program Files/VT Markets MT5 Live/terminal64.exe')
    check=subprocess.run(['powershell','-NoProfile','-Command',
        "[bool](Get-CimInstance Win32_Process -Filter \"name='terminal64.exe'\" | Where-Object { $_.ExecutablePath -eq 'C:\\Program Files\\VT Markets MT5 Live\\terminal64.exe' })"],capture_output=True,text=True,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
    if check.stdout.strip()!='True':raise RuntimeError('Live terminal not already running')
    if OUT.exists():raise RuntimeError('Refuse overwrite')
    OUT.mkdir(parents=True)
    start=datetime(2026,10,23,tzinfo=timezone.utc);end=datetime(2026,12,8,tzinfo=timezone.utc)
    plan={'scope':'Venue execution-cost records only, no strategy signals or profit analysis',
        'request_UTC':[start.isoformat(),end.isoformat()],'server':'VTMarkets-Live 5','symbol':'BTCUSD',
        'benchmark':'Server-stored order price_open, not independently captured client request quote',
        'client_latency_proven':False,'broker_order_calls':0,'new_backtests':0,'OOS_evaluation':False}
    (OUT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n',encoding='utf-8',newline='\n')
    if not mt5.initialize(str(terminal),timeout=10000):raise RuntimeError(mt5.last_error())
    try:
        account=mt5.account_info();ti=mt5.terminal_info();si=mt5.symbol_info('BTCUSD')
        if account.server!='VTMarkets-Live 5' or account.trade_mode!=2 or account.currency!='USD' or Path(ti.path).resolve()!=terminal.parent.resolve():raise ValueError('Venue mismatch')
        deals=mt5.history_deals_get(start,end);deals_error=mt5.last_error()
        orders=mt5.history_orders_get(start,end);orders_error=mt5.last_error()
        if deals is None or orders is None:raise RuntimeError(('Cost history unavailable',deals_error,orders_error))
        by_id={o.ticket:o for o in orders if o.symbol=='BTCUSD'}
        rows=[]
        for d in deals:
            if d.symbol!='BTCUSD' or d.type not in (mt5.DEAL_TYPE_BUY,mt5.DEAL_TYPE_SELL):continue
            row={'deal_ref':hashlib.sha256(('live5-cost:'+str(d.ticket)).encode()).hexdigest(),
                'entry':d.entry,'deal_type':d.type,'volume':d.volume,'filled_price':d.price,
                'deal_time_msc':d.time_msc,'deal_reason':d.reason}
            order=by_id.get(d.order)
            if order is None:row['status']='MISSING_ORDER'
            else:
                row.update(status='BROKER_REFERENCE_ONLY',order_type=order.type,order_reason=order.reason,
                    broker_order_price_open=order.price_open,order_setup_msc=order.time_setup_msc,order_done_msc=order.time_done_msc)
                if order.price_open>0 and si.point>0:
                    diff=(d.price-order.price_open)*(1 if d.type==mt5.DEAL_TYPE_BUY else -1)
                    row['signed_adverse_price_difference']=diff
                    row['signed_adverse_points']=diff/si.point
            rows.append(row)
        data=dict(plan,captured_utc=datetime.now(timezone.utc).isoformat(),point=si.point,contract_size=si.trade_contract_size,
            account_currency=account.currency,deals_error=deals_error,orders_error=orders_error,rows=rows,
            limitation='Do not call server order-price drift a measured client-request slippage/latency bound. Market/stop/limit reasons remain separate.')
        (OUT/'broker_reference.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(json.dumps({'BTCUSD_deals':len(rows),'matched_orders':sum(r['status']=='BROKER_REFERENCE_ONLY' for r in rows),
            'nonzero_reference_differences':sum(abs(r.get('signed_adverse_price_difference',0))>1e-8 for r in rows)}),flush=True)
    finally:mt5.shutdown()


if __name__=='__main__':main()
