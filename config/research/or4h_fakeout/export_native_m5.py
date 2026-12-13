"""Read-only historical cross-check using the owner's existing MT5 SDK environment."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import MetaTrader5 as mt5

runtime=Path(sys.argv[1]).resolve()
output=Path(sys.argv[2])
assert runtime==Path.home()/'AppData/Local/EdgeLab/MT5Research'
if not mt5.initialize(str(runtime/'terminal64.exe'),timeout=30000,portable=True):
    raise RuntimeError(('Research SDK connection failed',mt5.last_error()))
try:
    info=mt5.terminal_info()
    assert Path(info.data_path).resolve()==runtime,'Wrong terminal data path; stop before reading'
    symbol=mt5.symbol_info('BTCUSD'); assert symbol is not None
    # UTC-aware objects prevent Python local-time conversion. Returned epochs are
    # compared with native model/server-clock records; no NY/UTC clock claim is made.
    bars=mt5.copy_rates_range('BTCUSD',mt5.TIMEFRAME_M5,
        datetime(2026,7,31,7,tzinfo=timezone.utc),datetime(2026,10,1,tzinfo=timezone.utc))
    if bars is None or len(bars)==0: raise RuntimeError(('No research M5 bars',mt5.last_error()))
    result={'source':'Read-only MT5 SDK research cache after run; independent cross-check, not a tester-tick certificate',
        'terminal_data_path':info.data_path,'digits':symbol.digits,'point':symbol.point,
        'tick_size':symbol.trade_tick_size,'contract_size':symbol.trade_contract_size,
        'volume_min':symbol.volume_min,'volume_step':symbol.volume_step,'volume_max':symbol.volume_max,
        'bars':[{'time':int(row['time']),'open':str(row['open']),'high':str(row['high']),
            'low':str(row['low']),'close':str(row['close']),'spread':int(row['spread'])} for row in bars],
        'broker_mutation_calls':0}
    output.write_text(json.dumps(result,separators=(',',':'))+'\n',encoding='utf-8',newline='\n')
    print(json.dumps({'status':'PASS_READ_ONLY_RESEARCH_EXPORT','bars':len(bars),'point':symbol.point,'output':str(output)}))
finally:
    mt5.shutdown()
