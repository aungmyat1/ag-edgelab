"""Validate native sampled graph exports; never infer per-tick equity/margin."""
import argparse
import csv
from datetime import datetime
from decimal import Decimal
import hashlib
import json
from pathlib import Path

HEADER = ['<DATE>', '<BALANCE>', '<EQUITY>', '<DEPOSIT LOAD>']


def inspect(data: bytes) -> dict:
    text = data.decode('utf-16' if data[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
    lines = list(csv.reader(text.splitlines(), delimiter='\t'))
    if not lines or lines[0] != HEADER:
        raise ValueError('unsupported native graph header')
    points, stamps = [], []
    for row in lines[1:]:
        if not row:
            continue
        if len(row) != 4:
            raise ValueError('incomplete graph row')
        stamp = datetime.strptime(row[0], '%Y.%m.%d %H:%M')
        values = [Decimal(x) for x in row[1:]]
        if not all(x.is_finite() for x in values) or values[2] < 0:
            raise ValueError('invalid graph values')
        if stamps and stamp < stamps[-1]:
            raise ValueError('graph timestamps reversed')
        points.append(dict(zip(HEADER, row)))
        stamps.append(stamp)
    if len(points) < 2:
        raise ValueError('insufficient graph points')
    gaps = [int((b-a).total_seconds()) for a,b in zip(stamps,stamps[1:])]
    return {'schema': 'MT5_SAMPLED_GRAPH_RECEIPT_V1',
            'native_input_sha256': hashlib.sha256(data).hexdigest(),
            'point_count': len(points), 'first': points[0], 'last': points[-1],
            'minimum_gap_seconds': min(gaps), 'maximum_gap_seconds': max(gaps),
            'same_minute_adjacent_points': gaps.count(0),
            'timestamp_precision': 'BROKER_LABEL_MINUTE_NO_UTC_INFERENCE',
            'sampling': 'NATIVE_GRAPH_IRREGULAR_NOT_PER_TICK',
            'direct_order_calc_margin': None, 'exact_intr_tick_equity_dd': None,
            'points': points}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--graph', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    result = inspect(args.graph.read_bytes())
    result['producer_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with args.output.open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)


if __name__ == '__main__':
    main()
