"""Source-derived demo account, cash/margin and persistent one-request guards."""
from pathlib import Path
import re
import shutil
import subprocess
import importlib.util

ROOT = Path(__file__).resolve().parents[1]


def test_demo_one_shot_source_cases():
    node = shutil.which('node')
    assert node
    r = subprocess.run([node, '--test', str(ROOT / 'tests/demo_one_shot_source_harness.cjs')],
                       capture_output=True, text=True, encoding='utf-8', errors='strict')
    assert r.returncode == 0, r.stdout + r.stderr
    assert re.search(r'(?:#|ℹ) fail 0\b', r.stdout), r.stdout


def test_every_order_path_consumes_the_permit_and_binds_account():
    text = (ROOT / 'config/research/demo_one_shot_20261214/Pivot_A_Demo_OneShot_v100.mq5').read_text()
    assert text.count('if(!SpendPermit()) return;') == 2
    for side in ['Buy', 'Sell']:
        assert re.search(r'if\(!SpendPermit\(\)\) return;\s*if\(g_trade\.' + side, text)
    assert 'FileFlush(g_permit);g_permit_spent=true;' in text
    assert 'ACCOUNT_TRADE_MODE_DEMO' in text
    assert 'AccountInfoInteger(ACCOUNT_LOGIN)==1144985' in text
    assert 'AccountInfoString(ACCOUNT_SERVER)=="VTMarkets-Demo"' in text
    assert 'FILE_READ|FILE_WRITE|FILE_BIN|FILE_COMMON' in text
    assert 'FILE_SHARE_WRITE' not in text
    assert 'InpMarginCap > 10.0' in text and 'InpCashRiskCap > 10.0' in text


def test_monitor_does_not_relabel_stale_heartbeat_as_running(tmp_path):
    spec = importlib.util.spec_from_file_location('demo_status', ROOT / 'scripts/demo_one_shot_status.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    p = tmp_path / 'status.csv'
    p.write_text('account,server,symbol,status\n1144985,VTMarkets-Demo,BTCUSD,ARMED_WAITING_VALID_SIGNAL\n')
    assert module.status(p, now=p.stat().st_mtime + 5)['running_confirmed']
    assert not module.status(p, now=p.stat().st_mtime + 31)['running_confirmed']
    assert not module.status(tmp_path / 'missing.csv')['running_confirmed']
