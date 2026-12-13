"""Audit one arm's bounded tester journal; do not infer performance from counters.

Usage: python audit_run.py path/to/single-arm-journal.log
Raw log bytes are hashed. Input must contain exactly one deinit per timeframe.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

FIELDS = ('passed', 'rej_low_atr', 'rej_low_range', 'rej_high_range',
          'rej_spread_ratio', 'eval_errors')


def audit_text(text):
    buckets = {}
    errors = []
    for line in text.splitlines():
        if 'VOLSPREAD_V1 ' not in line:
            continue
        values = dict(re.findall(r'(\w+)=(\S+)', line.split('VOLSPREAD_V1 ', 1)[1]))
        tf = values.get('tf')
        if tf not in ('PERIOD_M5', 'PERIOD_M15', 'OTHER') or tf in buckets:
            raise ValueError('Unknown or duplicate timeframe summary; isolate one run')
        counts = {}
        for key in ('candidates_seen', *FIELDS, 'bypassed', 'overlap'):
            value = values.get(key, '')
            if not re.fullmatch(r'\d+', value):
                raise ValueError(f'Missing or invalid {key}')
            counts[key] = int(value)
        counts['closure_ok'] = sum(counts[k] for k in FIELDS) == counts['candidates_seen']
        if not counts['closure_ok'] or values.get('closure') != 'PASS':
            errors.append(f'{tf}: counter closure failed')
        if counts['bypassed'] > counts['passed'] or counts['overlap'] > counts['candidates_seen']:
            errors.append(f'{tf}: diagnostic counts impossible')
        if counts['eval_errors']:
            errors.append(f'{tf}: evaluation errors present')
        counts['pass_rate_pct'] = (100 * counts['passed'] / counts['candidates_seen']
                                   if counts['candidates_seen'] else None)
        buckets[tf] = counts
    if set(buckets) != {'PERIOD_M5', 'PERIOD_M15', 'OTHER'}:
        errors.append('Missing complete deinitialization summaries')
    if not buckets.get('PERIOD_M5', {}).get('candidates_seen', 0):
        errors.append('No measured M5 candidates; empty closure is not a successful run')
    lifecycle = re.findall(r'VOLSPREAD_LIFECYCLE handles_created=(\d+) release_requests=(\d+) logical_alive_after=(\d+)', text)
    if len(lifecycle) != 1:
        errors.append('Missing or ambiguous filter handle lifecycle')
        logical_cleanup = False
    else:
        created, released, alive = map(int, lifecycle[0])
        logical_cleanup = created == released and alive == 0
        if not logical_cleanup:
            errors.append('Filter logical handle cleanup failed')
    fallback = [line.strip() for line in text.splitlines()
                if re.search(r'real ticks discarded|every tick generation used|no real ticks|real ticks absent', line, re.I)]
    if fallback:
        errors.append('Tick fallback detected; Model=4 is not proof of real-tick purity')
    masks = {}
    for tf, mask, count in re.findall(r'VOLSPREAD_MASK tf=(\S+) mask=(\d+) count=(\d+)', text):
        if tf not in buckets or int(mask) > 15 or (tf, int(mask)) in masks:
            raise ValueError('Invalid or duplicate overlap mask')
        masks[tf, int(mask)] = int(count)
    for tf, counts in buckets.items():
        observed = {mask: count for (bucket, mask), count in masks.items() if bucket == tf}
        if sum(observed.values()) != counts['candidates_seen'] - counts['eval_errors'] - counts['bypassed']:
            errors.append(f'{tf}: mask population mismatch')
        overlap = sum(count for mask, count in observed.items() if mask & (mask - 1))
        if overlap != counts['overlap']:
            errors.append(f'{tf}: overlap mismatch')
        classified = dict.fromkeys(FIELDS[:-1], 0)
        for mask, count in observed.items():
            first = ('rej_low_atr' if mask & 1 else 'rej_low_range' if mask & 2 else
                     'rej_high_range' if mask & 4 else 'rej_spread_ratio' if mask & 8 else 'passed')
            classified[first] += count
        classified['passed'] += counts['bypassed']
        if any(classified[key] != counts[key] for key in classified):
            errors.append(f'{tf}: first-failure mask attribution mismatch')
    return {'status': 'PASS_DIAGNOSTICS_ONLY' if not errors else 'FAIL_OR_INCOMPLETE',
            'errors': errors, 'buckets': buckets, 'tick_fallback_lines': fallback,
            'logical_filter_cleanup_ok': logical_cleanup,
            'physical_indicator_release': 'NOT_PROVEN_IN_TESTER',
            'economic_verdict': 'NOT_ESTIMABLE', 'edge_status': 'UNVERIFIED'}


if __name__ == '__main__':
    raw = Path(sys.argv[1]).read_bytes()
    encoding = 'utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig'
    result = audit_text(raw.decode(encoding))
    result['journal_sha256'] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(result, indent=2))
    sys.exit(0 if result['status'] == 'PASS_DIAGNOSTICS_ONLY' else 1)
