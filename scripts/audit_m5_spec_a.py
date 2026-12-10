"""Read-only M5 evidence intake. Never launch MT5, open price data or run OOS."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    return raw.decode('utf-16' if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')


def inputs(path: Path) -> dict[str, str]:
    result = {}
    for line in read_text(path).splitlines():
        if line.startswith('Inp') and '=' in line:
            key, value = line.split('=', 1)
            if key in result:
                raise ValueError(f'Duplicate input: {key}')
            result[key] = value.split('||')[0]
    return result


def gate_counts(messages: list[str]) -> dict:
    values = [int(v) for msg in messages for v in
              re.findall(r'UTC gate summary: blocked_new_entry_bars=(\d+)', msg)]
    return {'summary_lines': len(values), 'blocked_bars': values[0] if len(values) == 1 else None,
            'ambiguous': len(values) > 1}


def m5_log_block(path: Path, start: str) -> list[str]:
    active = False
    messages = []
    for line in read_text(path).splitlines():
        cells = line.split('\t')
        if len(cells) < 5:
            continue
        message = '\t'.join(cells[4:])
        if 'started with input' in message:
            if active:
                break
            active = cells[2] == start
        if active:
            messages.append(message)
    if not messages:
        raise ValueError(f'M5 log block missing: {start}')
    return messages


def audit(mql: Path, out: Path) -> dict:
    if out.exists():
        raise FileExistsError('Refusing to overwrite an evidence package')
    if not out.resolve().is_relative_to((ROOT / 'artifacts').resolve()):
        raise ValueError('Evidence output must be inside repository artifacts')
    tester = mql / 'Profiles/Tester'
    sources = {
        'M5_CTRL': mql / 'Experts/Research_Releases/P143_Recommended1R/v1_431/PivotEmaRsiScalper_v1431_TrailGap5.mq5',
        'M5_CAND': mql / 'Experts/Research_Releases/P148_SpecA/v1_432/PivotEmaRsiScalper_v1432_UtcGateResearch.mq5',
    }
    presets = {'M5_CTRL': tester / 'SpecA_M5_CTRL_v1431.set',
               'M5_CAND': tester / 'SpecA_M5_CAND_v1432_UtcGate.set'}
    protected = [tester / 'P148v4_v1431_live.set',
                 ROOT / 'artifacts/mt5_setup_names_1144985/P1144985_BTCUSD_M5_SweepConfluence_CashTrail_v1431.set',
                 mql / 'Profiles/Charts/P1144985_live/chart06.chr']
    protected_before = {str(p): sha(p) for p in protected}
    csv_path = mql / 'Files/Temp/SpecA_results.csv'
    log_path = mql.parent / 'Tester/logs/20261210.log'
    old_m5 = {r['tag']: r for r in csv.DictReader(io.StringIO(read_text(csv_path)))
              if r['tag'] in ('M5_CTRL', 'M5_CAND_gate')}
    records = []
    pin_paths = [*protected, csv_path, log_path]
    base_params = inputs(presets['M5_CTRL'])
    for run, tag, start in [('M5_CTRL', 'M5_CTRL', '12:25:32.034'),
                            ('M5_CAND', 'M5_CAND_gate', '12:25:48.016')]:
        params = inputs(presets[run])
        if params['InpAutoEntry'] != 'true' or params['InpMagicAuto'] != '20261266':
            raise ValueError(f'Tester preset identity mismatch: {run}')
        if float(params['InpRiskPct']) != .5:
            raise ValueError(f'Risk drift: {run}')
        ini = tester / f'SpecA_{run}.ini'
        if f'ExpertParameters={presets[run].name}' not in read_text(ini):
            raise ValueError('Tester inputs not explicitly bound')
        pin_paths.extend([sources[run], sources[run].with_suffix('.ex5'), presets[run], ini])
        messages = m5_log_block(log_path, start)
        gate = gate_counts(messages)
        old = old_m5[tag]
        changes = {k: {'control': base_params.get(k), 'value': v}
                   for k, v in params.items() if base_params.get(k) != v}
        records.append({
            'Run_ID': run, 'status': 'SAVED_SUMMARY_NOT_NEW_BENCHMARK', 'Model': 1,
            'Window': {'FromDate': '2026.01.01', 'ToDate': '2026.09.30',
                       'end_semantics': 'MT5_NATIVE_NOT_REINTERPRETED', 'clock': 'BROKER_UNPINNED'},
            'Build_SHA256': sha(sources[run].with_suffix('.ex5')),
            'Source_SHA256': sha(sources[run]), 'build_matches_historical_run': None,
            'Limits_Placed': int(old['limit_placed']), 'Fills_pct': float(old['fill_rate']),
            'Canceled': int(old['limit_canceled']), 'MinLot_Rejects': int(old['minlot_reject']),
            'Net_PL': float(old['profit']), 'PF': float(old['pf']),
            'Trades': None, 'tester_reported_trades': int(old['trades']),
            'tester_reported_deals': int(old['deals']),
            'Exp_per_closed_position_USD': None, 'R_per_trade': None,
            'reported_expected_payoff': float(old['exp']),
            'Max_equity_DD_USD': float(old['dd_eq']), 'Max_equity_DD_pct': float(old['dd_eq_pct']),
            'Max_balance_DD_USD': float(old['dd_bal']), 'Max_balance_DD_pct': float(old['dd_pct']),
            'PositionModify_done_log_count': int(old['modify_done']),
            'OrderModify': None, 'Blocked_Bars': 0 if run == 'M5_CTRL' else gate['blocked_bars'],
            'gate_summary_evidence': gate, 'preset_diff_vs_control': changes,
            'raw_summary': old,
        })
    requested = [
        ('M5_OOS_GATE_CTRL', 1, '2026.10.01 -> 2026.12.01', 'NOT_RUN_OOS_EXPOSURE_CONFLICT'),
        ('M5_OOS_GATE_CAND', 1, '2026.10.01 -> 2026.12.01', 'NOT_RUN_OOS_EXPOSURE_CONFLICT'),
        ('M5_MODEL4_TICK_CHECK_CTRL', 4, None, 'NOT_RUN_NO_ISOLATED_TESTER_OR_PINNED_TICKS'),
        ('M5_MODEL4_TICK_CHECK_CAND', 4, None, 'NOT_RUN_NO_ISOLATED_TESTER_OR_PINNED_TICKS'),
        ('M5_EXP2_LIMIT_EXPIRY', 4, None, 'NOT_IMPLEMENTED_PENDING_VALID_BASELINE_AND_CONTRACT'),
        ('M5_EXP3_SHALLOW_ENTRY', 4, None, 'NOT_IMPLEMENTED_PENDING_ENTRY_PRICE_CONTRACT'),
        ('M5_EXP3B_MARKET_CONFLUENCE', 4, None, 'NOT_IMPLEMENTED_PENDING_ENTRY_PRICE_CONTRACT'),
        ('M5_EXP4_HTF_GATE', 4, None, 'NOT_IMPLEMENTED_PENDING_VALID_BASELINE_AND_CONTRACT'),
    ]
    for run, model, window, status in requested:
        records.append(dict.fromkeys(['Build_SHA256', 'Limits_Placed', 'Fills_pct', 'Canceled',
                                     'MinLot_Rejects', 'Net_PL', 'PF', 'Trades', 'Exp_per_closed_position_USD',
                                     'R_per_trade', 'Max_equity_DD_USD', 'Max_equity_DD_pct',
                                     'OrderModify', 'Blocked_Bars']) |
                       {'Run_ID': run, 'Model': model, 'Window': window, 'status': status})
    pins = {str(p): sha(p) for p in pin_paths}
    if protected_before != {str(p): sha(p) for p in protected}:
        raise ValueError('Protected M5 files changed during read-only audit')
    result = {
        'schema': 'M5_SPEC_A_EVIDENCE_AUDIT_V1', 'status': 'BLOCKED', 'edge_status': 'UNVERIFIED',
        'verification_stage': 'SAVED_EVIDENCE_INTAKE_NOT_OOS',
        'scope': {'chart_id': '119458612846275', 'symbol': 'BTCUSD', 'timeframe': 'M5', 'magic': 20261266},
        'new_tester_runs': 0, 'terminal_mutations': 0, 'price_datasets_opened': 0,
        'sealed_holdout_accessed': False, 'm15_tested_or_modified': False,
        'tester_request_contract': {'inputs_path': 'REQUIRED_EXPLICIT_ABSOLUTE_TESTER_PRESET_PATH',
                                    'tool_available': False, 'deposit': 10000, 'leverage': '1:500',
                                    'risk_pct': .5, 'optimization': False, 'live_authority': False},
        'findings': [
            'Requested OOS dates overlap previously inspected 2026 DEVELOPMENT through 2026.12.03; no fresh-OOS assertion permitted',
            'No BTCUSD OOS dataset/clock/cost authority or preregistration is registered in the authoritative OOS log',
            'Current source and binary hashes are intake identities, not proof of historical build provenance',
            'Live-named M5 preset has AutoEntry=true and auto magic=20261206; saved CHART06 remains AutoEntry=false; no remediation applied',
            'CSV gate_blocked counts summary lines, not captured blocked-bar values; log-derived value is retained separately',
            'Reported 4.83/4.13 percent are balance DD; equity DD is 5.07/4.65 percent',
            'Reported R divides expectancy by fixed initial $50 budget, not each position initial risk; authoritative R unavailable',
            'Tester trade/deal counts require position-ID and partial-volume reconciliation; closed-position expectancy unavailable',
            'modify_done counts successful PositionModify log entries, not pending OrderModify calls',
            'v1432 gate evaluates closed-bar OPEN timestamp; last allowed bar may submit after 17:00 UTC; EU-DST assumption remains unpinned',
            'Existing pivot-price precedence means 25-percent retracement input alone changes fallback pricing only',
        ],
        'prior_exposure_reference': 'artifacts/p148_revalidation/20261209T164606Z/strategy.json',
        'prior_exposure_sha256': sha(ROOT / 'artifacts/p148_revalidation/20261209T164606Z/strategy.json'),
        'oos_log_sha256': sha(ROOT / 'config/governance/oos_access_log.json'),
        'protected_files_unchanged': True, 'sha256': pins, 'runs': records,
    }
    out.mkdir(parents=True, exist_ok=False)
    (out / 'results.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    (out / 'results.sha256').write_text(sha(out / 'results.json') + '\n', encoding='ascii')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mql-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.mql_root, args.output)
    print(json.dumps({'status': report['status'], 'new_tester_runs': 0,
                      'output': str(args.output / 'results.json')}, indent=2))
