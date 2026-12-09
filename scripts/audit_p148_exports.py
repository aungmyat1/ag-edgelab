"""Independent read-only accounting audit of saved P148 MT5 exports.

Outputs are DEVELOPMENT diagnostics, never a replay or verification verdict.
Uses exact decimal money and rejects unsupported position sequences.
"""
import argparse
import hashlib
import json
import re
import zipfile
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
ZERO = Decimal('0')


def read_rows(path):
    with zipfile.ZipFile(path) as archive:
        shared = []
        if 'xl/sharedStrings.xml' in archive.namelist():
            shared = [''.join(t.text or '' for t in e.findall('.//m:t', NS))
                      for e in ET.fromstring(archive.read('xl/sharedStrings.xml')).findall('m:si', NS)]
        sheets = [n for n in archive.namelist() if re.fullmatch(r'xl/worksheets/sheet\d+\.xml', n)]
        if len(sheets) != 1:
            raise ValueError('Expected one export sheet')
        rows = []
        for row in ET.fromstring(archive.read(sheets[0])).findall('.//m:row', NS):
            cells = {}
            for cell in row.findall('m:c', NS):
                if cell.find('m:f', NS) is not None:
                    cells.setdefault('__formula_columns', []).append(re.sub(r'\d', '', cell.attrib['r']))
                value = cell.find('m:v', NS)
                value = value.text if value is not None else ''
                kind = cell.get('t')
                if kind == 's':
                    value = shared[int(value)]
                elif kind == 'inlineStr':
                    value = ''.join(t.text or '' for t in cell.findall('.//m:t', NS))
                elif kind == 'e':
                    raise ValueError('Excel error in raw export')
                elif value and kind in (None, 'n'):
                    value = Decimal(value)
                cells[re.sub(r'\d', '', cell.attrib['r'])] = value
            rows.append((row.attrib['r'], cells))
        return rows


def number(value):
    # Blank charge cells in this report format mean no charge; other blanks fail.
    return ZERO if value == '' else Decimal(str(value).replace(',', ''))


def reconstruct(rows):
    active = None
    positions = []
    ids = set()
    previous = None
    cash = ZERO
    balance = ZERO
    in_deals = False
    fill_count = 0
    for row_id, row in rows:
        if row.get('A') == 'Deals':
            in_deals = True
            continue
        if not in_deals or not row.get('A') or row.get('A') == 'Time':
            continue
        if row.get('__formula_columns'):
            raise ValueError(f'Formula in raw deal row {row_id}')
        when = datetime.strptime(row['A'], '%Y.%m.%d %H:%M:%S')
        if previous and when < previous:
            raise ValueError(f'Nonchronological deal row {row_id}')
        previous = when
        deal_id = str(row['B'])
        if deal_id in ids:
            raise ValueError(f'Duplicate deal {deal_id}')
        ids.add(deal_id)
        charges = sum((number(row.get(c, '')) for c in ('I', 'J')), ZERO)
        pnl = number(row['K'])
        balance += charges + pnl
        if abs(balance - number(row['L'])) > Decimal('.005'):
            raise ValueError(f'Balance mismatch at row {row_id}')
        if row['D'] == 'balance':
            cash += pnl + charges
            continue
        if row['C'] != 'BTCUSD' or row['D'] not in ('buy', 'sell'):
            raise ValueError(f'Unsupported deal type/symbol at {row_id}')
        fill_count += 1
        volume = number(row['F'])
        if volume <= 0:
            raise ValueError('Nonpositive fill volume')
        direction = row['E']
        if direction == 'in':
            if active is not None:
                raise ValueError('Overlapping/scaled positions require native POSITION_ID')
            active = {'entry_time_server': row['A'], 'entry_deal': deal_id,
                      'entry_order': str(row['H']), 'side': row['D'],
                      'entry_price': number(row['G']), 'initial_volume': volume,
                      'remaining': volume, 'tag': row.get('M', ''),
                      'net': pnl + charges, 'commission': number(row.get('I', '')),
                      'swap': number(row.get('J', '')), 'rows': [row_id], 'exit_legs': 0}
        elif direction == 'out':
            if active is None or active['side'] == row['D'] or volume > active['remaining']:
                raise ValueError(f'Unmatched/reversed/excess exit at row {row_id}')
            active['remaining'] -= volume
            active['net'] += pnl + charges
            active['commission'] += number(row.get('I', ''))
            active['swap'] += number(row.get('J', ''))
            active['rows'].append(row_id)
            active['exit_legs'] += 1
            if active['remaining'] == 0:
                active['exit_time_server'] = row['A']
                positions.append(active)
                active = None
        else:
            raise ValueError(f'Unsupported direction {direction}')
    if active is not None:
        raise ValueError('Open position at end; never fabricate a close')
    if not positions or sum((p['net'] for p in positions), ZERO) != balance - cash:
        raise ValueError('Empty population or unreconciled balance')
    return positions, fill_count


def metrics(positions):
    net = sum((p['net'] for p in positions), ZERO)
    wins = sum((p['net'] for p in positions if p['net'] > 0), ZERO)
    loss = -sum((p['net'] for p in positions if p['net'] < 0), ZERO)
    return {'positions': len(positions), 'net_usd': float(net),
            'position_net_pf': round(float(wins / loss), 6) if loss else None,
            'mean_net_usd': round(float(net / len(positions)), 6) if positions else None,
            'win_rate_pct': round(100 * sum(p['net'] > 0 for p in positions) / len(positions), 4) if positions else None,
            'commission_usd': float(sum((p['commission'] for p in positions), ZERO)),
            'swap_usd': float(sum((p['swap'] for p in positions), ZERO))}


def identity(path):
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}


def audit(source):
    runs, pooled = {}, defaultdict(list)
    for arm in ('H1off', 'H1on', 'H1offP0', 'H1onP0', 'H1offP0U', 'H1onP0U'):
        for year in ('2025', '2026'):
            key = f'{arm}_{year}'
            path = source / f'{key}.xlsx'
            report = source / f'{key}.json'
            control = json.loads(report.read_text(encoding='utf-8-sig'))
            positions, fills = reconstruct(read_rows(path))
            m = metrics(positions)
            if abs(Decimal(str(m['net_usd'])) - Decimal(str(control['profit']))) > Decimal('.005'):
                raise ValueError(f'{key}: report profit mismatch')
            if fills != control['deals'] or sum(p['exit_legs'] for p in positions) != control['trades']:
                raise ValueError(f'{key}: deal/trade count mismatch')
            if 'P0U' in arm and any(p['exit_legs'] != 1 for p in positions):
                raise ValueError(f'{key}: unexpected partial')
            groups = defaultdict(list)
            for p in positions:
                groups[p['tag']].append(p)
                p['run_id'] = control['run_id']
            runs[key] = {'xlsx': identity(path), 'json': identity(report),
                         'status': 'ACCOUNTING_RECONCILED', 'metrics': m,
                         'entry_tag_diagnostics': {tag: metrics(ps) for tag, ps in groups.items()}}
            pooled[arm].extend(positions)
    combined = {}
    for arm, positions in pooled.items():
        groups = defaultdict(list)
        for p in positions:
            groups[p['tag']].append(p)
        is_b4 = lambda p: '2026.06.18' <= p['entry_time_server'] < '2026.08.13'
        combined[arm] = {'all': metrics(positions),
                         'b4_by_entry_time': metrics([p for p in positions if is_b4(p)]),
                         'excluding_b4': metrics([p for p in positions if not is_b4(p)]),
                         'entry_tag_diagnostics': {tag: metrics(ps) for tag, ps in groups.items()}}
    return {'schema': 'P148_INDEPENDENT_ACCOUNTING_AUDIT_V1',
            'observed_at_utc': datetime.now(timezone.utc).isoformat(),
            'status': 'ACCOUNTING_RECONCILED_NOT_EDGE_VERIFIED',
            'data_role': 'DEVELOPMENT_ALREADY_INSPECTED', 'runs': runs, 'combined': combined,
            'limitations': ['No new strategy replay or fresh OOS',
                           'Position IDs reconstructed from validated single-open-position volume sequence',
                           'Entry-tag subsets are observational, not replays with the other branch disabled',
                           'Net PF includes exported commission and swap; differs from tester trading-profit PF',
                           'R unavailable without independently pinned original risk and symbol contract',
                           'No UTC conversion without broker timezone authority',
                           'No continuous equity or pooled drawdown claim across independent deposit resets',
                           'Model and fill/cost realism not independently established']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps({'output': str(args.output), 'status': result['status'],
                      'runs': len(result['runs']), 'clean_control': result['combined']['H1offP0U']}, indent=2))


if __name__ == '__main__':
    main()
