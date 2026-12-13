"""Read the demo EA heartbeat without placing orders or changing its permit."""
import argparse
import csv
import io
import json
from pathlib import Path
import time

DEFAULT_STATUS = Path(r'C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\Common\Files\EdgeLab_DemoOneShot\PIVOTA_1144985_20261214_01_status.csv')


def status(path=DEFAULT_STATUS, now=None):
    path = Path(path)
    if not path.is_file():
        return {'running_confirmed': False, 'status': 'HEARTBEAT_NOT_AVAILABLE', 'path': str(path)}
    rows = list(csv.DictReader(io.StringIO(path.read_text(encoding='utf-8-sig'))))
    if len(rows) != 1:
        return {'running_confirmed': False, 'status': 'HEARTBEAT_INCOMPLETE', 'path': str(path)}
    row = rows[0]
    age = (time.time() if now is None else now) - path.stat().st_mtime
    bound = row.get('account') == '1144985' and row.get('server') == 'VTMarkets-Demo' and row.get('symbol') == 'BTCUSD'
    fresh = 0 <= age <= 30
    return {'running_confirmed': bound and fresh, 'status': row.get('status') if bound and fresh else 'STALE_OR_WRONG_ACCOUNT',
            'heartbeat_age_seconds': round(age, 2), 'path': str(path), 'native_observation': row,
            'note': 'Observed demo data only; one request maximum; do not reset/delete permit. No order action performed.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--status-file', type=Path, default=DEFAULT_STATUS)
    print(json.dumps(status(parser.parse_args().status_file), indent=2))
