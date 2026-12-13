"""Stage immutable tester packages and inspect readiness. Never starts MT5."""
import argparse
import configparser
import hashlib
import json
import re
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inside(root, relative):
    root = Path(root).resolve()
    target = (root / relative).resolve()
    if not target.is_relative_to(root):
        raise ValueError('Destination escapes designated root: ' + str(target))
    return target


def immutable_write(path, payload):
    path = Path(path)
    if path.exists():
        if path.read_bytes() != payload:
            raise ValueError('Refusing to replace different staged artifact: ' + str(path))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(payload)


def mt5_text(value):
    return ('\ufeff' + value.replace('\r\n', '\n').replace('\n', '\r\n')).encode('utf-16-le')


def parse_set(path):
    raw = Path(path).read_bytes()
    text = raw.decode('utf-16') if raw.startswith((b'\xff\xfe', b'\xfe\xff')) else raw.decode('utf-8-sig')
    return {k.strip(): v.strip() for line in text.splitlines() if '=' in line and not line.lstrip().startswith(';')
            for k, v in [line.split('=', 1)]}


def stage(spec_path):
    spec_path = Path(spec_path).resolve()
    spec = json.loads(spec_path.read_text(encoding='utf-8'))
    terminal, package = Path(spec['terminal_root']).resolve(), Path(spec['package_root']).resolve()
    if terminal == package or not (terminal / 'terminal64.exe').is_file():
        raise ValueError('Dedicated terminal executable and separate package directory required')
    if not spec['batch_id'].replace('_', '').isalnum():
        raise ValueError('Unsafe batch ID')
    # Validate the entire input set before staging anything.
    for candidate in spec['candidates']:
        for role in ('source', 'binary', 'preset'):
            pin = candidate[role]
            if digest(pin['path']) != pin['sha256']:
                raise ValueError('Input binding changed: ' + pin['path'])
        if candidate.get('clock') and digest(candidate['clock']['path']) != candidate['clock']['sha256']:
            raise ValueError('Clock binding changed')
    receipt_path = package / 'staging_manifest.json'
    if receipt_path.exists():
        old = json.loads(receipt_path.read_text())
        if old['spec_sha256'] != digest(spec_path):
            raise ValueError('Batch identity already bound to another specification')
        result = check(receipt_path)
        if not result['technical_ready']:
            raise ValueError('Existing staged package changed: ' + str(result['technical_blockers']))
        return old
    artifacts, runs = [], []

    def emit(path, payload, role):
        immutable_write(path, payload)
        artifacts.append({'path': str(path), 'sha256': digest(path), 'bytes': path.stat().st_size, 'role': role})

    agents = sorted(p for p in (terminal / 'Tester').glob('Agent-127.0.0.1-*') if p.is_dir())
    if not agents:
        agents = [inside(terminal, 'Tester/Agent-127.0.0.1-3000')]
    for candidate in spec['candidates']:
        label = candidate['label']
        if not label.isalnum():
            raise ValueError('Unsafe candidate label')
        expert_dir = 'EdgeLab_Prepared/' + spec['batch_id'] + '/' + label
        for role in ('source', 'binary'):
            origin = Path(candidate[role]['path'])
            emit(inside(terminal, 'MQL5/Experts/' + expert_dir + '/' + origin.name), origin.read_bytes(), role)
        if candidate.get('clock'):
            origin = Path(candidate['clock']['path'])
            emit(inside(terminal, 'MQL5/Files/' + origin.name), origin.read_bytes(), 'clock_terminal')
            # MT5 clears agent sandboxes before a test. Transport must be declared
            # with tester_file in the compiled EA, never inferred from pre-seeding.
        for phase, dry in [('DIAG', True), ('PERF', False)]:
            run_id = spec['batch_id'] + '_' + label + '_' + phase
            params = parse_set(candidate['preset']['path'])
            params['InpDryRun'] = str(dry).lower()
            if 'InpExecAuthorized' in params:
                params['InpExecAuthorized'] = str(not dry).lower()
            if 'InpRunId' in params:
                params['InpRunId'] = run_id
                params['InpAuditFile'] = run_id + '.csv'
            set_name = run_id + '.set'
            preset_path = inside(terminal, 'MQL5/Profiles/Tester/' + set_name)
            emit(preset_path, mt5_text('\n'.join(k + '=' + v for k, v in params.items()) + '\n'), 'preset_' + phase)
            native_report_dir = inside(terminal, 'reports/EdgeLab_Prepared/' + run_id)
            native_report_dir.mkdir(parents=True, exist_ok=True)
            report_stem = str(native_report_dir / 'native_report')
            settings = dict(Expert=expert_dir.replace('/', '\\') + '\\' + Path(candidate['binary']['path']).name,
                            ExpertParameters=set_name, Symbol=spec['symbol'], Period='M5', Model='4',
                            ExecutionMode='0', Optimization='0', FromDate=spec['from_date'], ToDate=spec['to_date'],
                            ForwardMode='0', Deposit='10000', Currency='USD', Leverage='1:100',
                            UseLocal='1', UseRemote='0', UseCloud='0', Visual='0', Report=report_stem,
                            ReplaceReport='0', ShutdownTerminal='0', PipsCalculation='0')
            ini_path = inside(terminal, 'config/EdgeLab_Prepared/' + spec['batch_id'] + '/' + run_id + '.ini')
            emit(ini_path, mt5_text('[Tester]\n' + '\n'.join(k + '=' + v for k, v in settings.items()) + '\n'), 'ini_' + phase)
            capture = inside(package, 'captures/' + run_id)
            for folder in ('native', 'deals', 'audit', 'logs', 'equity'):
                (capture / folder).mkdir(parents=True, exist_ok=True)
            runs.append({'run_id': run_id, 'candidate_id': candidate['candidate_id'], 'phase': phase,
                         'preset_path': str(preset_path), 'ini_path': str(ini_path), 'capture_root': str(capture),
                         'report_stem': report_stem, 'expected_audit_name': params.get('InpAuditFile'),
                         'launches_authorized': 0, 'launches_consumed': 0, 'retries': 0,
                         'measurement_status': 'NOT_MEASURED'})
    prefixes = []
    for folder in [terminal / 'logs', terminal / 'Tester/logs', *[a / 'logs' for a in agents]]:
        logs = sorted(folder.glob('*.log'))
        if logs:
            p = logs[-1]
            prefixes.append({'path': str(p), 'bytes': p.stat().st_size, 'sha256': digest(p),
                             'scope': 'preparation snapshot only; refresh immediately before approved Start'})
    history = []
    for month in ('202608', '202609'):
        p = inside(terminal, 'bases/VTMarkets-Demo/ticks/' + spec['symbol'] + '/' + month + '.tkc')
        history.append({'path': str(p), 'exists': p.is_file(), 'bytes': p.stat().st_size if p.is_file() else None,
                        'scope': 'file metadata only; tick completeness/modeling quality not verified'})
    receipt = {'record_type': 'MT5_THREE_CANDIDATE_STAGING_V1', 'batch_id': spec['batch_id'],
               'spec_path': str(spec_path), 'spec_sha256': digest(spec_path), 'terminal_root': str(terminal),
               'terminal_executable_sha256': digest(terminal / 'terminal64.exe'), 'artifacts': artifacts,
               'runs': runs, 'local_agents': [str(a) for a in agents], 'log_prefixes': prefixes,
               'history_metadata': history, 'technical_status': 'STAGED', 'launch_status': 'NOT_AUTHORIZED',
               'tester_launches': 0, 'edge_status': 'UNVERIFIED', 'assumptions': spec['assumptions'],
               'capture_precision': 'native exports where available; sampled equity remains sampled; absent values NULL',
               'liquidation_treatment': 'preserve native tester end-of-window closures separately from strategy exits'}
    immutable_write(receipt_path, (json.dumps(receipt, indent=2) + '\n').encode())
    return receipt


def check(manifest_path, policy_path=None, selected_run=None):
    m = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    blockers, gates = [], ['OWNER_LAUNCH_BUDGET_REQUIRED', 'FROZEN_PACKAGE_REVIEW_OR_EXPLORATORY_DEFERRAL_REQUIRED']
    root = Path(m['terminal_root'])
    if not (root / 'terminal64.exe').is_file() or digest(root / 'terminal64.exe') != m['terminal_executable_sha256']:
        blockers.append('TERMINAL_CHANGED_OR_MISSING')
    if not Path(m['spec_path']).is_file() or digest(m['spec_path']) != m['spec_sha256']:
        blockers.append('SPEC_CHANGED')
    for a in m['artifacts']:
        if a['role'] == 'clock_agent':
            continue  # historical R1 cache, not a persistent transported input
        p = Path(a['path'])
        if not p.is_file() or p.stat().st_size != a['bytes'] or digest(p) != a['sha256']:
            blockers.append('STAGED_ARTIFACT_CHANGED:' + str(p))
    # Observed native failure: a pre-seeded clock vanished at initialization.
    # Source declaration plus a compile-time file binding are required instead.
    spec = json.loads(Path(m['spec_path']).read_text(encoding='utf-8')) if Path(m['spec_path']).is_file() else {}
    for candidate in spec.get('candidates', []):
        if not candidate.get('clock'):
            continue
        name = Path(candidate['clock']['path']).name
        source = Path(candidate['source']['path'])
        text = source.read_text(encoding='utf-8-sig') if source.is_file() else ''
        directive = r'#property\s+tester_file\s+"' + re.escape(name) + r'"'
        if not re.search(directive, text):
            blockers.append('TESTER_CLOCK_INPUT_NOT_DECLARED:' + candidate['candidate_id'])
        binding = candidate.get('tester_file_compile_binding')
        if not binding or binding.get('file_present_before_compile') is not True or binding.get('sha256') != candidate['clock']['sha256']:
            blockers.append('TESTER_CLOCK_COMPILE_TIME_BINDING_NOT_AVAILABLE:' + candidate['candidate_id'])
    for run in m['runs']:
        if not Path(run['ini_path']).is_file() or not Path(run['preset_path']).is_file():
            blockers.append('RUN_SETTINGS_MISSING:' + run['run_id'])
            continue
        config = configparser.ConfigParser(interpolation=None)
        config.read_string(Path(run['ini_path']).read_text(encoding='utf-16'))
        t = config['Tester']
        params = parse_set(run['preset_path'])
        expected_dry = str(run['phase'] == 'DIAG').lower()
        if params.get('InpDryRun') != expected_dry:
            blockers.append('WRONG_DRY_RUN_PHASE:' + run['run_id'])
        if t['Model'] != '4' or t['Optimization'] != '0' or t['ForwardMode'] != '0' or t['UseCloud'] != '0' or t['UseRemote'] != '0':
            blockers.append('UNEXPECTED_TESTER_MODE:' + run['run_id'])
        if run.get('launches_authorized', 0) != 0 or run.get('launches_consumed', 0) != 0:
            blockers.append('PREPARATION_MANIFEST_MUST_NOT_GRANT_EXECUTION_AUTHORITY')
    if policy_path is None:
        default_policy = Path(__file__).resolve().parents[1] / 'config/governance/mt5_three_candidate_review_scope_20261214.json'
        policy_path = default_policy if default_policy.is_file() else None
    scope, policy_pin = {}, None
    if policy_path:
        policy = json.loads(Path(policy_path).read_text(encoding='utf-8'))
        if policy['batch_id'] == m['batch_id']:
            policy_pin = digest(policy_path)
            if policy.get('reviewed_staging_manifest_sha256') != digest(manifest_path):
                blockers.append('REVIEW_MANIFEST_BINDING_MISMATCH')
            for run in m['runs']:
                rule = policy['candidate_modes'].get(run['candidate_id'], {})
                scope[run['run_id']] = {'candidate_id': run['candidate_id'], 'phase': run['phase'],
                                        'mode_eligible_under_review': rule.get(run['phase']) is True,
                                        'verdict': rule.get('verdict', 'NOT_REVIEWED'),
                                        'launch_authorized': False}
    selected = None
    if selected_run:
        if not any(r['run_id'] == selected_run for r in m['runs']):
            blockers.append('UNKNOWN_SELECTED_RUN')
        selected = scope.get(selected_run, {'mode_eligible_under_review': False, 'verdict': 'NOT_REVIEWED'})
        if not selected['mode_eligible_under_review']:
            blockers.append('SELECTED_RUN_OUTSIDE_ADOPTED_REVIEW_SCOPE')
    return {'technical_ready': not blockers, 'technical_blockers': blockers, 'launch_authorized': False,
            'authorization_gates': gates, 'tester_launches': 0, 'performance': 'NOT_MEASURED',
            'edge_status': 'UNVERIFIED', 'runs_staged': len(m['runs']),
            'review_scope_sha256': policy_pin, 'run_scope': scope, 'selected_run_scope': selected}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_mutually_exclusive_group(required=True)
    commands.add_argument('--stage', type=Path)
    commands.add_argument('--check', type=Path)
    parser.add_argument('--policy', type=Path, help='Adopted review scope; never grants launch authority')
    parser.add_argument('--run-id', help='Inspect one run against the adopted per-candidate mode restrictions')
    args = parser.parse_args()
    result = stage(args.stage) if args.stage else check(args.check, args.policy, args.run_id)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if args.stage or result['technical_ready'] else 2)
