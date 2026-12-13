import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('ny4h_preflight', ROOT/'scripts/ny4h_diagnostic_preflight.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def prepared(tmp_path):
    artifact = tmp_path/'source.txt'
    artifact.write_text('synthetic readiness fixture, not strategy or market data')
    m = {'artifacts': [{'path': str(artifact), 'sha256': module.sha(artifact)}],
         'dry_run': True, 'performance_launches': 0, 'launches_consumed': 0,
         'launch_allowance': 1, 'retries': 0,
         'consumption_path': str(tmp_path/'consumed.json'),
         'clock_authority_status': 'QUALIFIED_HISTORICAL_RECORDS',
         'independent_review_status': 'PASS', 'native_test_status': 'PASS',
         'frozen_launch_package': True}
    return m, tmp_path/'manifest.json'


def run(m, path):
    path.write_text(json.dumps(m))
    return module.check(path)


def test_missing_clock_blocks_even_with_budget(tmp_path):
    m, p = prepared(tmp_path)
    m['clock_authority_status'] = 'not available'
    assert 'HISTORICAL_CLOCK_AUTHORITY_NOT_AVAILABLE' in run(m, p)['blockers']


def test_changed_source_blocks_without_changing_manifest(tmp_path):
    m, p = prepared(tmp_path)
    Path(m['artifacts'][0]['path']).write_text('changed fixture')
    assert any(x.startswith('ARTIFACT_MISSING_OR_CHANGED') for x in run(m, p)['blockers'])


def test_prior_consumption_blocks_retry(tmp_path):
    m, p = prepared(tmp_path)
    Path(m['consumption_path']).write_text('{}')
    assert 'LAUNCH_ALREADY_CONSUMED_OR_RESERVED' in run(m, p)['blockers']


def test_qualified_metadata_does_not_launch(tmp_path):
    m, p = prepared(tmp_path)
    result = run(m, p)
    assert result['ready'] and not result['launch_performed']
    assert not Path(m['consumption_path']).exists()


def test_performance_mode_or_missing_review_blocks(tmp_path):
    m, p = prepared(tmp_path)
    m.update(dry_run=False, independent_review_status='PENDING')
    result = run(m, p)
    assert 'DRY_RUN_ONLY_REQUIRED' in result['blockers']
    assert 'INDEPENDENT_REVIEW_PENDING' in result['blockers']


def test_translated_tests_do_not_claim_native_parity_or_skip_review(tmp_path):
    m, p = prepared(tmp_path)
    m.update(native_test_status='NOT_RUN', source_derived_tests_status='PASS',
             independent_validation_scope_acceptance='PENDING')
    assert 'SOURCE_DERIVED_VALIDATION_REQUIRES_REVIEW' in run(m, p)['blockers']
    assert m['native_test_status'] == 'NOT_RUN'
