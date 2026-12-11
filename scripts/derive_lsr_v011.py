"""Create the execution-checked child once; never overwrite the v010 package."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'config/research/liquidity_sweep_reclaim_v010'
CHILD = ROOT / 'config/research/liquidity_sweep_reclaim_v011'


def derive():
    if CHILD.exists():
        raise FileExistsError('Child already exists; overwrite refused')
    manifest = PARENT / 'manifest.json'
    expected = (PARENT / 'manifest.sha256').read_text().split()[0]
    if hashlib.sha256(manifest.read_bytes()).hexdigest() != expected:
        raise ValueError('Parent manifest checksum mismatch')
    pins = json.loads(manifest.read_text())
    # Verify every declared parent artifact before deriving from it.
    for item in pins['artifacts'].values():
        if isinstance(item, dict) and item.get('path') and item.get('sha256'):
            path = Path(item['path'])
            if not path.is_absolute():
                path = ROOT / path
            if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
                raise ValueError(f'Parent artifact mismatch: {path}')
    source = (PARENT / 'LiquiditySweepReclaim_v010_RegimeON.mq5').read_text()
    source = source.replace('LiquiditySweepReclaim_v010_RegimeON -- TESTER-ONLY UNCOMPILED RESEARCH DRAFT',
                            'LiquiditySweepReclaim_v011_ExecutionChecked -- TESTER-ONLY UNVERIFIED CHILD')
    source = source.replace('#property version   "1.010"', '#property version   "1.011"')
    source = source.replace('#include "LSR_V010_Guards.mqh"', '#include "LSR_V011_Guards.mqh"\n#include "LSR_V011_Execution.mqh"')
    source = source.replace('if(!LSR_CanOpenNewTrade()) return false;',
                            'if(!LSR_CanOpenNewTrade() || !LSR11_ExecutionUnlocked()) return false;')
    for side in ('Buy', 'Sell'):
        old = f'if(trade.{side}Limit(lots, limitPrice, _Symbol, slPrice, calcTP, ORDER_TIME_GTC, 0, commentTag))'
        new = f'if(LSR11_SendLimit({str(side == "Buy").lower()}, lots, limitPrice, slPrice, calcTP, commentTag, magicNumber, g_pendBarTime))'
        if source.count(old) != 1:
            raise ValueError('Expected exactly one pending submission per direction')
        source = source.replace(old, new)
    # Market mode is rejected by inherited exact-input guards; deny defensively.
    source = source.replace('if(InpExecutionMode == EXEC_MARKET_ORDERS)\n   {',
                            'if(InpExecutionMode == EXEC_MARKET_ORDERS)\n   {\n      Print("LSR11|BLOCKED|MARKET_MODE_UNREGISTERED"); return false;')
    source = source.replace('trade.ResultRetcode());', 'LSR11_LastRetcode());')
    CHILD.mkdir()
    (CHILD / 'LiquiditySweepReclaim_v011_ExecutionChecked.mq5').write_text(source, encoding='utf-8')
    for old, new in [('LSR_V010_Guards.mqh', 'LSR_V011_Guards.mqh'), ('LSR_V010_Pins.mqh', 'LSR_V011_Pins.mqh'),
                     ('D1PivotGuard.mqh', 'D1PivotGuard.mqh')]:
        text = (PARENT / old).read_text().replace('LSR_V010', 'LSR_V011')
        (CHILD / new).write_text(text, encoding='utf-8')
    (CHILD / 'LiquiditySweepReclaim_v011_ExecutionChecked.set').write_bytes(
        (PARENT / 'LiquiditySweepReclaim_v010_RegimeON.set').read_bytes())
    print(CHILD)


if __name__ == '__main__':
    derive()
