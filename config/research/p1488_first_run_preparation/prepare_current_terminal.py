"""Verify and install new tester files only. Never launch or control MT5.

Default is read-only. --install creates missing files and refuses different
existing content. --id reuses one preparation's unique INI/evidence paths.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent / 'p1488_pivot_ema_rsi_only'
MQL5 = Path(r'C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF\MQL5')
EXPERT = 'PivotEmaRsiScalper_v1488_PivotOnlyResearch'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_file(path, expected):
    raw = path.read_bytes()
    if sha(raw) != expected:
        raise ValueError(f'Hash mismatch: {path}')
    return raw


def prepare(install, preparation_id):
    if not re.fullmatch(r'P1488_PREP_[0-9]{8}T[0-9]{6}Z', preparation_id):
        raise ValueError('Invalid preparation identifier')
    manifest_path = PACKAGE / 'artifact_manifest.json'
    manifest = json.loads(manifest_path.read_text())
    handoff = Path(manifest['root']).resolve()
    for item in manifest['files']:
        target = (handoff / item['path']).resolve()
        if not target.is_relative_to(handoff):
            raise ValueError('Handoff path escapes root')
        verify_file(target, item['sha256'])
    build = json.loads((PACKAGE / 'build_receipt.json').read_text())
    for item in build['includes']:
        verify_file(Path(item['path']), item['sha256'])
    protected = json.loads((PACKAGE / 'protected_parents.json').read_text())
    for item in protected['files']:
        verify_file(Path(item['path']), item['sha256'])
    accepted = json.loads((HERE.parent / 'p1488_trade_management_workflow_v1.json').read_text())
    for item in accepted['baseline_artifacts']:
        verify_file(HERE.parents[2] / item['path'], item['sha256'])
    binary = (handoff / manifest['nominated_binary']).resolve()
    if not binary.is_relative_to(handoff):
        raise ValueError('Binary escapes handoff root')
    binary_raw = verify_file(binary, build['binary_sha256'])
    source_raw = verify_file(PACKAGE / (EXPERT + '.mq5'), build['source_sha256'])
    preset_raw = (PACKAGE / 'FIRST_M5_ALL_HOURS.set').read_bytes()
    ini_raw = (PACKAGE / 'FIRST_M5_ALL_HOURS.ini.template').read_bytes()
    assert ini_raw.startswith(b'\xff\xfe') and preset_raw.startswith(b'\xff\xfe')
    ini = ini_raw.decode('utf-16')
    assert 'ShutdownTerminal=0' in ini and '\r\n' in ini
    assert 'ExpertParameters=p1488_FIRST_M5_ALL_HOURS.set' in ini
    destinations = [
        (MQL5 / f'Experts/Research_Releases/P148_SpecA/v1_488/{EXPERT}.mq5', source_raw),
        (MQL5 / f'Experts/Research_Releases/P148_SpecA/v1_488/{EXPERT}.ex5', binary_raw),
        (MQL5 / 'Profiles/Tester/p1488_FIRST_M5_ALL_HOURS.set', preset_raw),
        (MQL5 / f'Profiles/Tester/{preparation_id}/FIRST_M5_ALL_HOURS.ini', ini_raw),
    ]
    # Validate every target before any writes; never replace preexisting content.
    for target, raw in destinations:
        if not target.resolve().is_relative_to(MQL5.resolve()):
            raise ValueError('Destination escapes MQL5 root')
        if target.exists() and target.read_bytes() != raw:
            raise ValueError(f'Refusing to overwrite different content: {target}')
    actions = []
    for target, raw in destinations:
        existed = target.exists()
        if install and not existed:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(raw)
        if install:
            verify_file(target, sha(raw))
        actions.append({'path': str(target), 'sha256': sha(raw), 'bytes': len(raw),
                        'action': 'ALREADY_IDENTICAL' if existed else 'CREATED' if install else 'WOULD_CREATE'})
    for item in protected['files']:
        verify_file(Path(item['path']), item['sha256'])
    evidence = handoff / 'evidence' / preparation_id
    receipt = {
        'preparation_id': preparation_id, 'status': 'FILES_INSTALLED_NATIVE_CHECK_PENDING' if install else 'DRY_RUN_PASS',
        'strategy_id': 'P1488_M5_PIVOT_EMA_RSI_DIV_50_ATR_V1',
        'baseline_commit': '74fe55604178f42b785dc09bccddaf42ebf83815',
        'manifest_sha256': sha(manifest_path.read_bytes()),
        'files': actions, 'expected_evidence_directory': str(evidence),
        'protected_files_verified_after': len(protected['files']),
        'schedule': 'ALL_DAYS_ALL_BROKER_SERVER_HOURS_SUBJECT_TO_NATIVE_SESSIONS',
        'parameters': {'symbol': 'BTCUSD', 'period': 'M5', 'model': 4,
                       'from_broker_date': '2026.08.01', 'to_broker_date_exclusive': '2026.10.01',
                       'deposit_usd': 10000, 'leverage': '1:500', 'risk_target_pct': 0.5, 'magic': 20261266},
        'native_expert_load_checked': False, 'native_selftests_executed': False,
        'tester_started': False, 'terminal_restarted': False,
        'live_charts_orders_positions_settings_changed': False,
        'daily_loss_limit_added': False, 'stalled_trade_exit_added': False,
        'edge_status': 'UNVERIFIED',
    }
    if install:
        evidence.mkdir(parents=True, exist_ok=True)
        receipt_dir = handoff / 'preparations' / preparation_id
        receipt_dir.mkdir(parents=True, exist_ok=True)
        output = receipt_dir / 'preparation_receipt.json'
        # Receipts are append-only: an idempotency check gets a distinct receipt.
        if output.exists():
            output = receipt_dir / ('verification_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
        output.write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
        receipt['receipt_path'] = str(output)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--install', action='store_true')
    parser.add_argument('--id', default='P1488_PREP_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
    args = parser.parse_args()
    print(json.dumps(prepare(args.install, args.id), indent=2))
