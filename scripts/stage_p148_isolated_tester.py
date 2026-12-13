"""Stage a credential-free portable MT5 package. Never launch MT5 or import history.

The package remains blocked until historical market, clock, specification and
cost evidence are independently supplied and checked. This is not verification.
"""
import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'artifacts/p148_revalidation/20261209T164606Z/strategy.json'
INSTALL = Path(r'C:\Program Files\VT Markets (Pty) MT5 Terminal')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def ini_text(start, end, report):
    return '\n'.join([
        '; STAGED ONLY. Do not run until pinning and runtime-isolation gates pass.',
        '[Common]', 'NewsEnable=0', 'CertInstall=0',
        '[Charts]', 'ProfileLast=P148_EMPTY', 'SaveDeleted=0',
        '[Experts]', 'Enabled=0', 'AllowLiveTrading=0', 'AllowDllImport=0',
        '[Tester]',
        r'Expert=Research_Releases\H1_RegimeGate\PivotEmaRsiScalper_v148_H1.ex5',
        'ExpertParameters=P148_PINNED.set', 'Symbol=BTCUSD_PINNED',
        'Period=M5', 'Model=1', 'Optimization=0', 'ForwardMode=0',
        f'FromDate={start}', f'ToDate={end}', 'Deposit=10000',
        'Currency=USD', 'Leverage=1:100', 'ProfitInPips=0',
        'ExecutionMode=0', 'Visual=0', 'UseLocal=1', 'UseRemote=0',
        'UseCloud=0', 'Port=39301', f'Report=reports\\{report}',
        'ReplaceReport=0', 'ShutdownTerminal=1', ''])


def check_package(package):
    manifest = json.loads((package / 'package_manifest.json').read_text(encoding='utf-8'))
    expected_manifest_hash = (package / 'package_manifest.sha256').read_text().strip()
    if digest(package / 'package_manifest.json') != expected_manifest_hash:
        raise ValueError('Manifest bytes changed')
    for record in manifest['pinned_files']:
        path = (package / record['relative_path']).resolve()
        if not path.is_relative_to(package.resolve()) or path.is_symlink():
            raise ValueError('Package path escapes isolation root')
        if digest(path) != record['sha256']:
            raise ValueError(f'Package hash mismatch: {record["relative_path"]}')
    terminal = package / 'terminal'
    for forbidden in ['Config/accounts.dat', 'Config/servers.dat', 'Config/community.ini',
                      'Config/common.ini', 'MQL5/Files', 'bases', 'Profiles/Charts']:
        if (terminal / forbidden).exists():
            raise ValueError(f'Unexpected runtime/account/data state: {forbidden}')
    return {'package_integrity': 'PASS', 'file_count': len(manifest['pinned_files']),
            'runtime_started': False, 'smoke_test': 'BLOCKED',
            'blockers': manifest['blockers']}


def stage(package):
    package = package.resolve()
    if package.is_relative_to(ROOT.resolve()):
        raise ValueError('Runtime must be outside the research repository')
    if package.exists():
        raise FileExistsError('Refusing to overwrite an existing package')
    parent = json.loads(PARENT.read_text(encoding='utf-8'))
    protected = [PARENT, *[Path(parent[k]['path']) for k in ('source', 'binary', 'settings')]]
    protected += list(PARENT.parent.glob('*.json'))
    before = {str(p): digest(p) for p in set(protected)}
    for key in ('source', 'binary', 'settings'):
        item = parent[key]
        if digest(Path(item['path'])) != item['sha256']:
            raise ValueError(f'Parent {key} pin mismatch; stop without reinterpretation')
    # Only these installed executables are copied. No terminal state directories.
    for name in ('terminal64.exe', 'metatester64.exe', 'MetaEditor64.exe'):
        if not (INSTALL / name).is_file():
            raise FileNotFoundError(INSTALL / name)
    package.mkdir(parents=True, exist_ok=False)
    terminal = package / 'terminal'
    terminal.mkdir()
    (terminal / 'reports').mkdir()
    (terminal / 'MQL5/Profiles/Charts/P148_EMPTY').mkdir(parents=True)
    (package / 'evidence').mkdir()
    pins = []
    def pin(path, role, source=None):
        record = {'relative_path': path.relative_to(package).as_posix(),
                  'sha256': digest(path), 'size_bytes': path.stat().st_size, 'role': role}
        if source:
            record['source_path'] = str(source)
        pins.append(record)
    def copy(source, relative, role):
        destination = package / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        expected = digest(source)
        shutil.copyfile(source, destination)
        if digest(source) != expected or digest(destination) != expected:
            raise ValueError('Unstable source or failed copy')
        pin(destination, role, source)
    for name in ('terminal64.exe', 'metatester64.exe', 'MetaEditor64.exe'):
        copy(INSTALL / name, f'terminal/{name}', 'MT5_ENGINE_BINARY')
    for key, relative in [
        ('source', 'terminal/MQL5/Experts/Research_Releases/H1_RegimeGate/PivotEmaRsiScalper_v148_H1.mq5'),
        ('binary', 'terminal/MQL5/Experts/Research_Releases/H1_RegimeGate/PivotEmaRsiScalper_v148_H1.ex5'),
        ('settings', 'terminal/MQL5/Profiles/Tester/P148_PINNED.set')]:
        copy(Path(parent[key]['path']), relative, f'STRATEGY_{key.upper()}')
    configs = package / 'run-configs'
    configs.mkdir()
    for name, start, end in [('smoke', '2025.01.05', '2025.01.07'),
                             ('reproduce_2025', '2025.01.01', '2025.08.13'),
                             ('reproduce_2026', '2026.01.01', '2026.12.03')]:
        path = configs / f'{name}.ini'
        path.write_text(ini_text(start, end, name), encoding='utf-8')
        pin(path, 'TESTER_INI_DRAFT_NOT_RUN')
    blockers = [
        'Historical server-time/DST mapping and quote/trading sessions not pinned',
        'No normalized M1/tick dataset admitted for the test ranges plus justified lookback',
        'Historical symbol specification and account-specific dated cost schedule missing',
        'Custom symbol has not been created, imported, selected, reopened or verified',
        'Tester commission override and swap/session settings have not been applied or round-trip verified',
        'Portable runtime data path, clean chart/account state, offline network boundary and agent isolation not demonstrated',
        'Saved source/binary relation pinned but original compilation provenance not established',
        'Smoke test and order/deal reconciliation not yet executed'
    ]
    contract = {
        'schema': 'BTCUSD_PINNING_EVIDENCE_REQUEST_V1', 'status': 'MISSING_EVIDENCE_NOT_A_CONFIG',
        'original_symbol': 'BTCUSD', 'isolated_symbol': 'BTCUSD_PINNED', 'custom_group': 'Custom',
        'venue': 'VT Markets; exact account contract and historical applicability to be established',
        'data_role': 'DEVELOPMENT_ALREADY_INSPECTED',
        'windows': [{'from_date': '2025.01.01', 'tester_to_date': '2025.08.13'},
                    {'from_date': '2026.01.01', 'tester_to_date': '2026.12.03'}],
        'end_date_semantics': 'Match MT5 tester end-date semantics; do not assume inclusive full final day',
        'lookback': {'required': ['D1 ATR14 with previous-day access', 'D1 five-day movement',
                                  'H1 EMA50', 'M5 EMA21/55/100, RSI14, ATR14 and swing history'],
                     'actual_indicator_initialization_start': None,
                     'minimum_usable_bars_and_convergence_policy': None,
                     'note': 'Period length alone does not establish EMA convergence or broker D1-session equivalence'},
        'clock': {'timestamp_basis': None, 'source_timezone': None, 'historical_dst_rules': None,
                  'broker_daily_boundary': None, 'quote_sessions': None, 'trade_sessions': None,
                  'authority_evidence': None},
        'history': {'m1_export_path': None, 'm1_sha256': None, 'ticks_export_path': None,
                    'ticks_sha256': None, 'quality_audit': None, 'gap_classification_policy': None,
                    'duplicate_tick_policy': 'Multiple valid ticks may share a millisecond; distinguish exact duplicate records from timestamp collisions',
                    'bar_rules': 'Chronological M1 opens; unique bar timestamps; valid OHLC and nonnegative volumes/spreads',
                    'tick_rules': 'Nondecreasing time_msc; sequence and flags preserved; positive valid bid/ask with ask >= bid',
                    'outlier_policy': 'Flag anomalies for review; never silently clip or interpolate',
                    'coverage_policy': 'Check actual first/last records and sessions, classify every gap; do not infer completeness from cache filenames',
                    'derived_timeframes': 'Pin causal D1/H1/M5 resampling against broker sessions and verify after import'},
        'specification': {key: None for key in [
            'digits', 'point', 'trade_tick_size', 'trade_tick_value_profit', 'trade_tick_value_loss',
            'trade_contract_size', 'currency_base', 'currency_profit', 'currency_margin',
            'trade_calc_mode', 'trade_mode', 'order_mode', 'filling_mode', 'expiration_mode',
            'trade_stops_level', 'trade_freeze_level', 'volume_min', 'volume_max', 'volume_step',
            'volume_limit', 'margin_initial', 'margin_maintenance', 'margin_rates', 'margin_hedged',
            'quote_sessions', 'trade_sessions', 'effective_from', 'effective_until', 'raw_evidence']},
        'spread': {'mode': None, 'fixed_points': None, 'source_bid_ask_or_bar_spread': None,
                   'evidence': None, 'example_1694_points_is_not_authority': True,
                   'price_spread_formula': 'points * SYMBOL_POINT; tick size is independently pinned',
                   'strategy_gates': {'InpMaxSpreadToSL': parent['inputs']['InpMaxSpreadToSL'],
                                      'InpMaxSpreadPointsCost': parent['inputs']['InpMaxSpreadPointsCost']},
                   'zero_cost_cap_meaning': 'InpMaxSpreadPointsCost=0 disables the cap, not the spread charge'},
        'commission': {'mode': None, 'units': None, 'per_lot_or_per_deal': None,
                       'charged_on_entry_exit_or_both': None, 'instant_daily_or_monthly': None,
                       'rates_and_tiers': None, 'minimum_maximum': None,
                       'account_type': None, 'effective_dates': None, 'raw_evidence': None,
                       'note': 'Explicit zero is valid only with authoritative evidence; do not invent nonzero fees'},
        'swap': {'mode': None, 'long': None, 'short': None, 'rollover_timezone_and_time': None,
                 'weekday_multipliers': None, 'triple_swap_rule': None,
                 'effective_dates': None, 'raw_evidence': None},
        'round_trip_checks': ['Specification reopened with every field compared',
                              'Custom symbol persists and is selected in Market Watch',
                              'Re-exported bars/ticks semantically reconcile with normalized imported records',
                              'Tester fee/group settings and their effective files are hashed',
                              'Short smoke has no missing-history, compile or runtime errors',
                              'Native position IDs preferred; otherwise validate single-open FIFO volume sequence',
                              'Partial disabled: one completed position per closing deal, with entry/exit fills separately counted',
                              'Net includes all signed fees/swap once, including separate daily/monthly cash-charge deals'],
        'smoke_status': 'NOT_RUN', 'full_runs_status': 'NOT_RUN'
    }
    write_json(package / 'evidence/pinning_requirements.json', contract)
    pin(package / 'evidence/pinning_requirements.json', 'MISSING_EVIDENCE_CONTRACT')
    after = {str(p): digest(p) for p in set(protected)}
    if before != after:
        raise ValueError('Protected parent files changed while staging; stop')
    manifest = {
        'schema': 'P148_ISOLATED_TESTER_PACKAGE_V1',
        'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'STAGED_NOT_STARTED_BLOCKED_PENDING_DATA_AND_COST_PINS',
        'package_root': str(package), 'portable_installation': str(terminal),
        'parent_manifest': {'path': str(PARENT), 'sha256': digest(PARENT), 'role': 'LINEAGE_ONLY_NOT_FRESH_EVIDENCE'},
        'parent_disposition': 'RETIRED_NOT_PROMOTED', 'strategy_behavior_changed': False,
        'custom_symbol_changes_instrument_identity': True,
        'pinned_files': pins, 'protected_source_before_sha256': before,
        'protected_source_after_sha256': after, 'protected_source_unchanged': True,
        'excluded': ['All account credentials and authentication stores', 'Server and community configuration',
                     'All chart profiles/templates, running terminal state and global variables',
                     'All market-data caches and raw holdout or unclassified windows', 'Shared MQL5 Common/Files'],
        'runtime_launches': 0, 'tester_jobs': 0, 'imports': 0, 'network_requests_to_broker': 0,
        'account_or_chart_state_accessed': False, 'live_or_demo_orders_sent': False,
        'holdout_accessed': False, 'data_role': 'DEVELOPMENT_ALREADY_INSPECTED',
        'offline_network_enforcement': 'NOT_ESTABLISHED_NO_RUNTIME_LAUNCHED',
        'agent_isolation': 'Draft dedicated port 39301; local agents only; actual binding and paths unverified',
        'blockers': blockers,
        'launch_policy': 'No automatic launcher provided. Do not launch staged INIs until all evidence and runtime isolation checks pass. Use only this copied executable with /portable, never the original installation.',
        'official_edge_verdict': None,
        'references': ['https://www.metatrader5.com/en/terminal/help/start_advanced/start',
                       'https://www.metatrader5.com/en/terminal/help/algotrading/testing',
                       'https://www.mql5.com/en/docs/constants/environment_state/marketinfoconst']
    }
    write_json(package / 'package_manifest.json', manifest)
    (package / 'package_manifest.sha256').write_text(digest(package / 'package_manifest.json') + '\n', encoding='ascii')
    return check_package(package)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--check', action='store_true', help='Check staged hashes only; never launch')
    args = parser.parse_args()
    result = check_package(args.output.resolve()) if args.check else stage(args.output)
    print(json.dumps({'package': str(args.output.resolve()), **result}, indent=2))


if __name__ == '__main__':
    main()
