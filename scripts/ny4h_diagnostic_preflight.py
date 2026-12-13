"""Read-only, fail-closed NY4H diagnostic readiness check. Does not launch MT5."""
import argparse
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check(manifest_path):
    manifest_path = Path(manifest_path)
    m = json.loads(manifest_path.read_text(encoding='utf-8'))
    blockers = []
    for item in m['artifacts']:
        p = Path(item['path'])
        if not p.exists() or sha(p) != item['sha256']:
            blockers.append('ARTIFACT_MISSING_OR_CHANGED:' + str(p))
    if m.get('dry_run') is not True or m.get('performance_launches') != 0:
        blockers.append('DRY_RUN_ONLY_REQUIRED')
    if m.get('launches_consumed') != 0 or m.get('launch_allowance') != 1 or m.get('retries') != 0:
        blockers.append('NO_AVAILABLE_DIAGNOSTIC_ALLOWANCE')
    # A launch consumption event is deliberately outside the immutable build manifest.
    if Path(m['consumption_path']).exists():
        blockers.append('LAUNCH_ALREADY_CONSUMED_OR_RESERVED')
    if m.get('clock_authority_status') != 'QUALIFIED_HISTORICAL_RECORDS':
        blockers.append('HISTORICAL_CLOCK_AUTHORITY_NOT_AVAILABLE')
    if m.get('independent_review_status') != 'PASS':
        blockers.append('INDEPENDENT_REVIEW_PENDING')
    if m.get('native_test_status') != 'PASS':
        if m.get('source_derived_tests_status') != 'PASS':
            blockers.append('RULE_VALIDATION_PENDING')
        elif m.get('independent_validation_scope_acceptance') != 'PASS':
            blockers.append('SOURCE_DERIVED_VALIDATION_REQUIRES_REVIEW')
    if m.get('frozen_launch_package') is not True:
        blockers.append('LAUNCH_PACKAGE_NOT_FROZEN')
    return {'ready': not blockers, 'blockers': blockers,
            'edge_status': 'UNVERIFIED', 'launch_performed': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    result = check(parser.parse_args().manifest)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['ready'] else 2)
