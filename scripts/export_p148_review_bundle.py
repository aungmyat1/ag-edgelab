"""Copy the pinned P148 package into an allowed review root, without launching it."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import shutil
import subprocess
import sys

from stage_p148_isolated_tester import check_package, digest, write_json

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(r'D:\edge lab bybit\p148-isolated-tester\stage-20261209-01')
ALLOWED = Path(r'C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF\MQL5\Files\Temp')
TARGET = ALLOWED / 'P148_STAGE_REVIEW_20261210_01'
ATTACHMENT = Path(r'C:\Users\aungp\.codex\attachments\6e9ce5d4-9042-4906-b760-08440d682b67\Pasted text.txt')


def main():
    before = check_package(SOURCE)
    manifest = json.loads((SOURCE / 'package_manifest.json').read_text(encoding='utf-8'))
    if not TARGET.resolve().is_relative_to(ALLOWED.resolve()) or TARGET.exists():
        raise ValueError('Review destination must be new and inside the allowed Temp root')
    originals = [Path(r['source_path']) for r in manifest['pinned_files'] if 'source_path' in r]
    originals += [SOURCE / 'package_manifest.json', SOURCE / 'package_manifest.sha256',
                  Path(manifest['parent_manifest']['path'])]
    protected_before = {str(path): digest(path) for path in originals}
    TARGET.mkdir(parents=True, exist_ok=False)
    copies = []
    def copy(source, relative):
        target = TARGET / relative
        if not target.resolve().is_relative_to(TARGET.resolve()):
            raise ValueError('Review path escape')
        target.parent.mkdir(parents=True, exist_ok=True)
        expected = digest(source)
        shutil.copyfile(source, target)
        if digest(source) != expected or digest(target) != expected:
            raise ValueError(f'Unstable source or copy failure: {relative}')
        copies.append({'relative_path': relative, 'sha256': expected,
                       'size_bytes': target.stat().st_size})
    # Only explicitly pinned files and receipt files; no recursive terminal copy.
    for record in manifest['pinned_files']:
        source = (SOURCE / record['relative_path']).resolve()
        if not source.is_relative_to(SOURCE.resolve()):
            raise ValueError('Source path escape')
        copy(source, record['relative_path'])
    for name in ('package_manifest.json', 'package_manifest.sha256'):
        copy(SOURCE / name, name)
    copy(Path(manifest['parent_manifest']['path']), 'lineage/strategy.json')
    copy(ATTACHMENT, 'review-evidence/reported_review.txt')
    for name in ('stage_p148_isolated_tester.py', 'audit_p148_exports.py'):
        copy(ROOT / 'scripts' / name, f'review-support/scripts/{name}')
    for name in ('test_p148_isolated_staging.py', 'test_p148_export_audit.py'):
        copy(ROOT / 'tests' / name, f'review-support/tests/{name}')
    # Rerun isolated checks from copies so the reviewing session can reproduce them.
    commands = [
        [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', str(TARGET / 'review-support/tests'), '-p', 'test_p148*.py', '-v'],
        [str(ROOT / '.venv/Scripts/python.exe'), '-B', '-X', 'utf8', '-m', 'pytest',
         'tests/test_p148_isolated_staging.py', 'tests/test_p148_export_audit.py',
         'tests/test_governance_consolidation_r1.py', 'tests/test_governance_consolidation_r2.py',
         '-o', 'addopts=', '-q']
    ]
    results = []
    for index, command in enumerate(commands):
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                encoding='utf-8', errors='replace', timeout=60)
        log = TARGET / f'review-evidence/checks_{index + 1}.txt'
        log.write_text(result.stdout + result.stderr, encoding='utf-8')
        copies.append({'relative_path': log.relative_to(TARGET).as_posix(), 'sha256': digest(log),
                       'size_bytes': log.stat().st_size})
        results.append({'command': command, 'exit_code': result.returncode,
                        'log_relative_path': log.relative_to(TARGET).as_posix()})
        if result.returncode:
            raise ValueError(f'Validation failed; inspect {log}')
    copy_check = check_package(TARGET)
    original_checks = []
    for record in manifest['pinned_files']:
        if 'source_path' not in record:
            continue
        observed = digest(Path(record['source_path']))
        if observed != record['sha256']:
            raise ValueError('Current original differs from pinned source')
        original_checks.append({'path': record['source_path'], 'sha256': observed, 'matches_pin': True})
    protected_after = {str(path): digest(path) for path in originals}
    if protected_before != protected_after:
        raise ValueError('Protected original changed during review export')
    receipt = {
        'schema': 'P148_REVIEW_BUNDLE_RECEIPT_V1', 'created_at_utc': datetime.now(timezone.utc).isoformat(),
        'status': 'REVIEW_ACCESS_COPY_VERIFIED_TESTER_STILL_BLOCKED',
        'review_root': str(TARGET), 'original_package_root': str(SOURCE),
        'role': 'READ_ONLY_REVIEW_COPY_NOT_A_RUNTIME_INSTALLATION',
        'path_note': 'Original manifest paths intentionally remain unchanged to preserve its SHA256. Resolve pinned_files.relative_path under this review root for verification only. Do not launch executables here.',
        'parent_scope': 'Exact Arm C H1-OFF control only, P148v3_H1off_P0U.set. Other arms and the sweep-only hypothesis are not staged by this package.',
        'package_integrity': copy_check['package_integrity'], 'copied_files': copies,
        'original_source_pin_checks': original_checks,
        'protected_originals_unchanged': True, 'protected_before_sha256': protected_before,
        'protected_after_sha256': protected_after, 'test_runs': results,
        'reported_observations': {
            'provenance': 'User-provided review text; not independently queried in this task',
            'raw_report_sha256': digest(ATTACHMENT),
            'custom_symbol_absent_in_reviewed_terminal': True,
            'custom_symbol_presence_in_isolated_runtime': 'NOT_ESTABLISHED_RUNTIME_NOT_LAUNCHED',
            'current_server_offset': 'UTC+2 reported at 2026-12-09T17:36:50Z; historical DST unproven',
            'symbol': {'digits': 2, 'point': 0.01, 'contract_size': 1.0,
                       'volume_min': 0.01, 'volume_step': 0.01, 'volume_max': 100,
                       'spread_float': True, 'swap_mode_raw': 5, 'swap_long': -20.0,
                       'swap_short': 0.0, 'swap_rollover3day_raw': 5.0,
                       'tick_size_reported': 0.0, 'tick_value_reported': 0.0},
            'tick_anomalies': 'Zero tick size/value require native API/specification confirmation; do not substitute point or assume valid risk valuation',
            'commission': 'Not provided; zero commission not established',
            'historical_authority': False
        },
        'clarification': 'No contradiction with staged status: BTCUSD_PINNED was declared as a proposed target, and creation/persistence were explicit blockers. Its absence in the original terminal neither proves nor disproves isolated-runtime persistence.',
        'runtime_launches': 0, 'tester_jobs': 0, 'market_data_imports': 0,
        'account_or_chart_state_accessed': False, 'holdout_accessed': False,
        'blockers': before['blockers'], 'official_edge_verdict': None
    }
    write_json(TARGET / 'REVIEW_RECEIPT.json', receipt)
    (TARGET / 'REVIEW_RECEIPT.sha256').write_text(digest(TARGET / 'REVIEW_RECEIPT.json') + '\n', encoding='ascii')
    print(json.dumps({'review_root': str(TARGET), 'status': receipt['status'],
                      'original_source_pins_matched': len(original_checks),
                      'copied_files_verified': len(copies), 'test_exit_codes': [r['exit_code'] for r in results]}, indent=2))


if __name__ == '__main__':
    main()
