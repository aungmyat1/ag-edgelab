"""Partition captured, already-reconciled round trips by entry weekday.

Uses the native broker server calendar by default; optional UTC attribution
retains the strategy's declared offset model for explicit comparisons only.
This is historical attribution, never a simulated weekday-only strategy.
"""
import argparse
import calendar
from datetime import datetime, timedelta
from decimal import Decimal
import hashlib
import json
from pathlib import Path


def last_sunday(year, month):
    day = calendar.monthrange(year, month)[1]
    date = datetime(year, month, day)
    return day - (date.weekday() + 1) % 7


def server_to_utc(value, standard_offset, dst_auto):
    stamp = datetime.strptime(value, '%Y.%m.%d %H:%M:%S')
    approximate = stamp - timedelta(hours=standard_offset)
    start = datetime(approximate.year, 3, last_sunday(approximate.year, 3), 1)
    end = datetime(approximate.year, 10, last_sunday(approximate.year, 10), 1)
    dst = int(dst_auto and start <= approximate < end)
    return stamp - timedelta(hours=standard_offset + dst)


def money(value):
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError('Nonfinite monetary value')
    return result


def analyze(data, standard_offset=2, dst_auto=True, time_basis='server'):
    if time_basis not in ('server', 'utc_model'):
        raise ValueError('Unsupported clock basis')
    if data.get('open_at_end') or data.get('unmatched_out_deals'):
        raise ValueError('Unreconciled/open populations cannot establish closed-trade attribution')
    trips = data['round_trips']
    if not trips:
        raise ValueError('No recovered closed round trips')
    groups = {'weekday': [], 'weekend': []}
    rows = []
    for index, trip in enumerate(trips):
        convert = (lambda t: datetime.strptime(t, '%Y.%m.%d %H:%M:%S')) if time_basis == 'server' else (
            lambda t: server_to_utc(t, standard_offset, dst_auto))
        entry = convert(trip['entry_time'])
        exit_utc = convert(trip['exit_time'])
        if exit_utc < entry:
            raise ValueError('Exit precedes entry')
        net = sum((money(trip[k]) for k in ('profit', 'commission', 'swap')), Decimal(0))
        group = 'weekend' if entry.weekday() >= 5 else 'weekday'
        groups[group].append(net)
        rows.append({'sequence': index + 1, 'entry_server': trip['entry_time'],
                     'entry_classification_time': entry.isoformat()+('Z' if time_basis == 'utc_model' else ''),
                     'entry_day': entry.strftime('%A'), 'classification_clock': time_basis,
                     'exit_classification_time': exit_utc.isoformat()+('Z' if time_basis == 'utc_model' else ''), 'group': group,
                     'reported_profit_plus_commission_swap_usd': float(net)})
    def summarize(values):
        gp = sum((v for v in values if v > 0), Decimal(0))
        gl = -sum((v for v in values if v < 0), Decimal(0))
        total = sum(values, Decimal(0))
        return {'trades': len(values), 'reported_pnl_usd': float(total),
                'winners': sum(v > 0 for v in values), 'losers': sum(v < 0 for v in values),
                'win_rate_pct': 100*sum(v > 0 for v in values)/len(values) if values else None,
                'profit_factor': float(gp/gl) if gl else None,
                'reported_pnl_per_trade_usd': float(total/len(values)) if values else None,
                'spread_to_stop': 'NOT_RECORDED_AT_SUBMISSION',
                'equity_drawdown_contribution': 'NOT_ESTIMABLE_FROM_CLOSED_TRADE_PARTITION'}
    all_values = groups['weekday'] + groups['weekend']
    # Independently reconcile the closed-trade partition to the native deal ledger.
    deal_total = sum((sum((money(d[k]) for k in ('profit', 'commission', 'swap')), Decimal(0))
                      for d in data['deals'] if d.get('type') != 'balance'), Decimal(0))
    if deal_total != sum(all_values, Decimal(0)):
        raise ValueError('Round-trip P&L does not reconcile to deal ledger')
    return {'status': 'DESCRIPTIVE_ONLY', 'clock_basis': 'BROKER_SERVER' if time_basis == 'server' else 'INHERITED_DECLARED_OFFSET_NOT_VERIFIED_BROKER_HISTORY',
            'standard_offset_hours': standard_offset if time_basis == 'utc_model' else None,
            'eu_dst_auto': dst_auto if time_basis == 'utc_model' else None,
            'grouping': 'ENTRY_FILL_TIME_NOT_ORDER_SUBMISSION_TIME',
            'all': summarize(all_values), **{k: summarize(v) for k, v in groups.items()},
            'rows': rows, 'new_backtest_run': False, 'weekday_counterfactual_established': False,
            'edge_status': 'UNVERIFIED'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('capture', type=Path)
    parser.add_argument('--standard-offset', type=int, default=2)
    parser.add_argument('--no-dst', action='store_true')
    parser.add_argument('--time-basis', choices=['server', 'utc_model'], default='server')
    args = parser.parse_args()
    raw = args.capture.read_bytes()
    result = analyze(json.loads(raw.decode('utf-8-sig')), args.standard_offset, not args.no_dst, args.time_basis)
    result['capture_path'] = str(args.capture.resolve())
    result['capture_sha256'] = hashlib.sha256(raw).hexdigest()
    print(json.dumps(result, indent=2))
