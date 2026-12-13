"""Read historical prices only from the retained research terminal via official SDK."""
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import MetaTrader5 as mt5
import numpy as np


def main(output):
    runtime = Path.home()/'AppData/Local/EdgeLab/MT5Research'
    output.mkdir(parents=True, exist_ok=True)
    if not mt5.initialize(str(runtime/'terminal64.exe'), timeout=30000, portable=True):
        raise RuntimeError(('Research connection failed', mt5.last_error()))
    try:
        assert Path(mt5.terminal_info().data_path).resolve()==runtime.resolve()
        result = {'scope':'Later native cache read, not reconstruction of tester-time availability',
                  'epoch_convention':'Raw returned SDK epochs; UTC-aware request objects prevent local-machine conversion. Compare numeric labels with original M5 export; do not infer broker offset from these epochs.',
                  'broker_order_calls':0, 'days':{}}
        for date in ('2026-08-15','2026-08-29'):
            start=datetime.fromisoformat(date).replace(tzinfo=timezone.utc)
            end=start+timedelta(days=1)-timedelta(milliseconds=1)
            item={}
            for name, period in [('m1',mt5.TIMEFRAME_M1),('m5',mt5.TIMEFRAME_M5)]:
                rates=mt5.copy_rates_range('BTCUSD',period,start,end)
                if rates is None:
                    item[name]={'status':'UNAVAILABLE','error':mt5.last_error()}
                else:
                    valid=all(int(start.timestamp())<=int(r['time'])<=int(end.timestamp()) for r in rates)
                    item[name]={'status':'READ' if valid else 'OUT_OF_REQUEST_RANGE','rows':[{'time':int(r['time']),
                        'open':str(r['open']),'high':str(r['high']),'low':str(r['low']),
                        'close':str(r['close']),'tick_volume':int(r['tick_volume'])} for r in rates]}
            ticks=mt5.copy_ticks_range('BTCUSD',start,end,mt5.COPY_TICKS_ALL)
            if ticks is None:
                item['ticks']={'status':'UNAVAILABLE','error':mt5.last_error()}
            else:
                raw=output/(date+'_ticks.npz')
                assert not raw.exists()
                np.savez_compressed(raw,ticks=ticks)
                times=ticks['time'].astype('int64')
                bins,counts=np.unique(times//300*300,return_counts=True)
                item['ticks']={'status':'READ','count':len(ticks),'first':int(times[0]) if len(times) else None,
                    'last':int(times[-1]) if len(times) else None,'five_minute_counts':dict(zip(map(str,bins),map(int,counts))),
                    'raw_file':raw.name,'raw_sha256':hashlib.sha256(raw.read_bytes()).hexdigest()}
            result['days'][date]=item
        (output/'native_coverage.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
        print(json.dumps({date:{'m1':len(day['m1'].get('rows',[])), 'm5':len(day['m5'].get('rows',[])),
            'ticks':day['ticks'].get('count')} for date,day in result['days'].items()},indent=2))
    finally:
        mt5.shutdown()


if __name__=='__main__':
    main(Path(sys.argv[1]))
