"""Staging and read-only readiness must never grant or perform a tester launch."""
from pathlib import Path
import configparser
import importlib.util
import json
import shutil
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
module_spec = importlib.util.spec_from_file_location('prepare_batch', ROOT / 'scripts/prepare_mt5_batch.py')
batch = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(batch)


def fixture(tmp_path):
    terminal = tmp_path / 'MT5Research'
    terminal.mkdir()
    (terminal / 'terminal64.exe').write_bytes(b'SYNTHETIC_NOT_EXECUTABLE')
    (terminal / 'Tester/Agent-127.0.0.1-3000').mkdir(parents=True)
    candidates = []
    for label in ['NY4H', 'SD8EMA', 'PIVOTA']:
        row = {'label': label, 'candidate_id': label}
        for role, suffix in [('source', '.mq5'), ('binary', '.ex5'), ('preset', '.set')]:
            p = tmp_path / (label + suffix)
            p.write_text('InpDryRun=true\n' + ('InpExecAuthorized=false\nInpRunId=FIXTURE\nInpAuditFile=FIXTURE.csv\n' if label == 'NY4H' else ''), encoding='utf-8')
            if label == 'NY4H' and role == 'source':
                p.write_text('#property tester_file "clock.csv"\n' + p.read_text())
            row[role] = {'path': str(p), 'sha256': batch.digest(p)}
        if label == 'NY4H':
            p = tmp_path / 'clock.csv'
            p.write_bytes(b'1,2,25200\n')
            row['clock'] = {'path': str(p), 'sha256': batch.digest(p)}
            row['tester_file_compile_binding'] = {'file_present_before_compile': True, 'sha256': batch.digest(p)}
        candidates.append(row)
    p = tmp_path / 'spec.json'
    p.write_text(json.dumps(dict(batch_id='UNIT_BATCH', terminal_root=str(terminal), package_root=str(tmp_path / 'package'),
                                 symbol='BTCUSD', from_date='2026.08.01', to_date='2026.10.01',
                                 candidates=candidates, assumptions=['synthetic test only'])))
    return p


def test_six_staged_runs_are_phase_bound_and_unauthorized(tmp_path):
    spec = fixture(tmp_path)
    receipt = batch.stage(spec)
    result = batch.check(tmp_path / 'package/staging_manifest.json')
    assert result['technical_ready'] and not result['launch_authorized']
    assert result['tester_launches'] == 0 and result['runs_staged'] == 6
    for run in receipt['runs']:
        assert run['launches_authorized'] == run['launches_consumed'] == run['retries'] == 0
        params = batch.parse_set(run['preset_path'])
        assert params['InpDryRun'] == str(run['phase'] == 'DIAG').lower()
        if run['candidate_id'] == 'NY4H':
            assert params['InpExecAuthorized'] == str(run['phase'] == 'PERF').lower()
            assert params['InpAuditFile'] == run['run_id'] + '.csv'
        parser = configparser.ConfigParser()
        parser.read_string(Path(run['ini_path']).read_text(encoding='utf-16'))
        assert parser['Tester']['Model'] == '4'
        assert parser['Tester']['Deposit'] == '10000'
        assert parser['Tester']['PipsCalculation'] == '0'


def test_declared_clock_in_terminal_and_idempotent_stage(tmp_path):
    p = fixture(tmp_path)
    first = batch.stage(p)
    assert batch.stage(p) == first
    for role in ['clock_terminal']:
        assert any(a['role'] == role and Path(a['path']).read_bytes() == b'1,2,25200\n' for a in first['artifacts'])


def test_changed_input_rejected_before_staging(tmp_path):
    p = fixture(tmp_path)
    (tmp_path / 'NY4H.mq5').write_text('changed')
    with pytest.raises(ValueError, match='Input binding changed'):
        batch.stage(p)
    assert not (tmp_path / 'package').exists()


def test_staged_binary_tamper_and_missing_ini_block(tmp_path):
    p = fixture(tmp_path)
    m = batch.stage(p)
    a = next(a for a in m['artifacts'] if a['role'] == 'binary')
    Path(a['path']).write_bytes(b'tampered')
    Path(m['runs'][0]['ini_path']).unlink()
    result = batch.check(tmp_path / 'package/staging_manifest.json')
    assert not result['technical_ready'] and not result['launch_authorized']
    assert any(x.startswith('RUN_SETTINGS_MISSING') for x in result['technical_blockers'])
    with pytest.raises(ValueError, match='Existing staged package changed'):
        batch.stage(p)


def test_new_local_agent_relies_on_declared_transport_not_preseed(tmp_path):
    p = fixture(tmp_path)
    batch.stage(p)
    (tmp_path / 'MT5Research/Tester/Agent-127.0.0.1-3001').mkdir()
    result = batch.check(tmp_path / 'package/staging_manifest.json')
    assert result['technical_ready']


def test_preseed_without_declared_tester_file_is_not_ready(tmp_path):
    p = fixture(tmp_path)
    spec = json.loads(p.read_text())
    source = Path(spec['candidates'][0]['source']['path'])
    source.write_text('InpDryRun=true\n')
    spec['candidates'][0]['source']['sha256'] = batch.digest(source)
    p.write_text(json.dumps(spec))
    batch.stage(p)
    result = batch.check(tmp_path / 'package/staging_manifest.json')
    assert not result['technical_ready']
    assert any('TESTER_CLOCK_INPUT_NOT_DECLARED' in b for b in result['technical_blockers'])


def test_declared_file_without_compile_time_binding_is_not_ready(tmp_path):
    p = fixture(tmp_path)
    spec = json.loads(p.read_text())
    spec['candidates'][0].pop('tester_file_compile_binding')
    p.write_text(json.dumps(spec))
    batch.stage(p)
    result = batch.check(tmp_path / 'package/staging_manifest.json')
    assert not result['technical_ready']
    assert any('COMPILE_TIME_BINDING_NOT_AVAILABLE' in b for b in result['technical_blockers'])


def test_ny4h_source_repair_changes_transport_not_strategy_functions():
    base = (ROOT / 'config/research/ny4h_reentry/exec_v100/NY4H_Reentry_Exec_v100.mq5').read_text()
    fixed = (ROOT / 'config/research/ny4h_reentry/exec_v101_testerfile/NY4H_Reentry_Exec_v101_TesterFileFix.mq5').read_text()
    assert '#property tester_file "PROVISIONAL_DIAGNOSTIC_ONLY_UNVERIFIED_BROKER_CLOCK.csv"' in fixed
    for name in ['BuildRange', 'Plan', 'OnTick']:
        def body(text):
            start = text.index(('bool ' if name == 'BuildRange' else 'void ') + name + '(')
            brace = text.index('{', start)
            depth, end = 1, brace + 1
            while depth:
                depth += (text[end] == '{') - (text[end] == '}')
                end += 1
            return text[start:end]
        assert body(base) == body(fixed), name


def test_destination_escape_and_overwrite_are_rejected(tmp_path):
    with pytest.raises(ValueError, match='escapes'):
        batch.inside(tmp_path, '../elsewhere')
    p = tmp_path / 'existing'
    p.write_bytes(b'keep')
    with pytest.raises(ValueError, match='Refusing to replace'):
        batch.immutable_write(p, b'different')
    assert p.read_bytes() == b'keep'


def test_prep_receipt_cannot_grant_budget(tmp_path):
    p = fixture(tmp_path)
    m = batch.stage(p)
    m['runs'][0]['launches_authorized'] = 1
    manifest = tmp_path / 'package/staging_manifest.json'
    manifest.write_text(json.dumps(m))
    result = batch.check(manifest)
    assert not result['technical_ready'] and not result['launch_authorized']


def scope_policy(tmp_path, manifest):
    path = tmp_path / 'policy.json'
    path.write_text(json.dumps({'batch_id': 'UNIT_BATCH', 'reviewed_staging_manifest_sha256': batch.digest(manifest),
                                'candidate_modes': {cid: {'DIAG': True, 'PERF': False, 'verdict': 'DIAGNOSTIC_ONLY'}
                                                    for cid in ['NY4H', 'SD8EMA', 'PIVOTA']}}))
    return path


def test_review_scope_allows_diag_mode_but_never_authorizes_launch(tmp_path):
    batch.stage(fixture(tmp_path))
    manifest = tmp_path / 'package/staging_manifest.json'
    policy = scope_policy(tmp_path, manifest)
    result = batch.check(manifest, policy, 'UNIT_BATCH_NY4H_DIAG')
    assert result['technical_ready']
    assert result['selected_run_scope']['mode_eligible_under_review']
    assert not result['launch_authorized']


@pytest.mark.parametrize('candidate', ['SD8EMA', 'PIVOTA', 'NY4H'])
def test_adopted_review_scope_blocks_unapproved_performance_mode(tmp_path, candidate):
    batch.stage(fixture(tmp_path))
    manifest = tmp_path / 'package/staging_manifest.json'
    result = batch.check(manifest, scope_policy(tmp_path, manifest), 'UNIT_BATCH_' + candidate + '_PERF')
    assert not result['technical_ready'] and not result['launch_authorized']
    assert 'SELECTED_RUN_OUTSIDE_ADOPTED_REVIEW_SCOPE' in result['technical_blockers']


def test_review_cannot_silently_bind_another_staging_manifest(tmp_path):
    batch.stage(fixture(tmp_path))
    manifest = tmp_path / 'package/staging_manifest.json'
    policy = scope_policy(tmp_path, manifest)
    m = json.loads(manifest.read_text())
    m['unreviewed_extra_field'] = True
    manifest.write_text(json.dumps(m))
    result = batch.check(manifest, policy)
    assert 'REVIEW_MANIFEST_BINDING_MISMATCH' in result['technical_blockers']


def test_ny4h_exec_source_derived_cases():
    node = shutil.which('node')
    assert node
    result = subprocess.run([node, '--test', str(ROOT / 'tests/ny4h_exec_v100_source_harness.cjs')],
                            capture_output=True, text=True, encoding='utf-8', errors='strict')
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'fail 0' in result.stdout
