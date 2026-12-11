"""Pin the saved P148 inputs and reconcile historical reports; no terminal control."""
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    mql = Path(r"C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF\MQL5")
    source = mql / "Experts/Research_Releases/H1_RegimeGate/PivotEmaRsiScalper_v148_H1.mq5"
    binary = source.with_suffix('.ex5')
    settings = mql / "Profiles/Tester/P148v3_H1off_P0U.set"
    raw = settings.read_bytes()
    text = raw.decode('utf-16') if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else raw.decode('utf-8-sig')
    params = {}
    for line in text.splitlines():
        if line.startswith('Inp') and '=' in line:
            key, value = line.split('=', 1)
            if key in params:
                raise ValueError(f'Duplicate input: {key}')
            value = value.split('||')[0]
            params[key] = (value == 'true') if value in ('true', 'false') else float(value) if '.' in value else int(value)
    declared = set(re.findall(r'^input\s+\w+\s+(Inp\w+)\s*=', source.read_text(encoding='utf-8-sig'), re.M))
    assert declared == set(params), (declared - set(params), set(params) - declared)
    assert params['InpUsePartial'] is False and params['InpPartialClosePct'] == 0
    assert params['InpRegimeGateMode'] == 0 and params['InpTrendUse3Ema'] is False
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out = root / 'artifacts' / 'p148_revalidation' / stamp
    out.mkdir(parents=True, exist_ok=False)
    def identity(path):
        return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    runs = []
    for year, start, end in [('2025', '2025.01.01', '2025.08.13'), ('2026', '2026.01.01', '2026.12.03')]:
        report = mql / f'Files/Temp/H1offP0U_{year}.json'
        data = json.loads(report.read_text(encoding='utf-8-sig'))
        assert abs(data['gross_profit'] - data['gross_loss'] - data['profit']) < .005
        runs.append({'year': year, 'from_date': start, 'to_date': end, 'report': identity(report), 'saved_result': data})
        ini = '\n'.join(['[Tester]', r'Expert=Research_Releases\H1_RegimeGate\PivotEmaRsiScalper_v148_H1.ex5', 'ExpertParameters=P148_revalidation.set', 'Optimization=0', 'Model=1', 'Symbol=BTCUSD', 'Period=M5', f'FromDate={start}', f'ToDate={end}', 'Deposit=10000', 'Currency=USD', 'Leverage=100', 'ExecutionMode=0', 'Visual=0', 'ForwardMode=0', 'UseLocal=1', 'UseRemote=0', 'UseCloud=0', f'Report=P148_revalidation_{year}', 'ReplaceReport=0', 'ShutdownTerminal=1', ''])
        (out / f'reproduce_{year}.ini').write_text(ini, encoding='utf-8')
    (out / 'P148_revalidation.set').write_bytes(raw)
    manifest = {
        'schema': 'P148_RESEARCH_REPRODUCTION_MANIFEST_V1',
        'strategy_id': 'PivotEmaRsiScalper_v148_H1_ARM_C_H1OFF',
        'campaign_id': f'P148_REPRODUCTION_{stamp}',
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'purpose': 'Historical reproduction of the exact saved configuration; no parameter search or promotion',
        'prior_disposition': 'RETIRED_NOT_PROMOTED',
        'data_role': 'DEVELOPMENT_ALREADY_INSPECTED',
        'source': identity(source), 'binary': identity(binary), 'settings': identity(settings),
        'inputs': params,
        'semantics_authority': 'Pinned MQL5 source plus exact saved inputs; not a portable reimplementation',
        'clarifications': ['Additional H1 regime gate OFF; H1 EMA50 trend requirement remains ON', 'Partial disabled; breakeven and ATR trailing remain enabled', 'No-partial does not mean fixed 1:1 reward/risk', 'BTCUSD broker instrument, not Bybit BTCUSDT'],
        'tester': {'model': 1, 'model_name': 'M1_OHLC', 'symbol': 'BTCUSD', 'period': 'M5', 'deposit_per_run_usd': 10000, 'leverage': 100},
        'historical_runs': runs,
        'historical_net_sum_usd': round(sum(r['saved_result']['profit'] for r in runs), 2),
        'peak_block_reference': {'block': 'B4', 'from_date': '2026.06.18', 'to_date': '2026.08.13', 'profit_factor': 7.5025, 'positions': 12, 'net_usd': 1647.66, 'selection': 'Previously inspected best block, not unseen validation'},
        'preflight': {'status': 'PASS', 'all_source_inputs_present': True, 'input_count': len(params), 'historical_profit_reconciliation': 'PASS'},
        'backtest': {'status': 'NOT_STARTED', 'blocker': 'No connected MT5 tester tool; isolated tester environment has not been established. Existing terminal is running. INIs must only be used in an isolated tester instance with the pinned source/binary/settings and matching broker history/specification.', 'new_results': None},
        'verification': {'official_verdict': None, 'fresh_oos': False, 'friction_authority_verified': False, 'promotion_allowed': False},
        'limitations': ['Saved report aggregates reconciled; individual fills and source/binary build parity not independently verified', 'Historical net sum is not a continuous account equity curve; do not pool drawdowns', 'No broker server timezone, tick-history identity or symbol specification pinned yet']
    }
    (out / 'strategy.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    assert json.loads((out / 'strategy.json').read_text())['historical_net_sum_usd'] == -393.32
    print(json.dumps({'output': str(out), 'preflight': manifest['preflight'], 'backtest': manifest['backtest']}, indent=2))


if __name__ == '__main__':
    main()
