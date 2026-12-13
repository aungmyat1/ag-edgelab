"""Synthetic source-derived checks; these do not execute MT5 or load market data."""
from pathlib import Path
import re
import shutil
import subprocess


def test_sd8ema_source_derived_behavior():
    node = shutil.which('node')
    assert node, 'Node.js required for source-derived tests'
    result = subprocess.run(
        [node, '--test', str(Path(__file__).with_name('sd8ema_v101_source_harness.cjs'))],
        capture_output=True, text=True, encoding='utf-8', errors='strict',
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.search(r'(?:#|ℹ) fail 0\b', result.stdout), result.stdout


def test_sd8ema_tester_boundary_and_signal_contract():
    source = (Path(__file__).resolve().parents[1] / 'config/research/sd_8ema/diagnostic_v101/SD_8EMA_Diag_TesterOnly_v101.mq5').read_text(encoding='utf-8')
    # Guard in both lifecycle entry points; configurable false remains tester-only.
    guard = '!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) || MQLInfoInteger(MQL_FORWARD)'
    assert source.count(guard) == 2
    assert re.search(r'input bool\s+InpDryRun\s*= true;', source)
    assert 'if(!HasZoneOverlap(bars[0], z_low, z_high))' in source
    assert 'bars[1].close <= ema[1] && bars[0].close > ema[0]' in source
    assert 'bars[1].close >= ema[1] && bars[0].close < ema[0]' in source
    assert 'CopyRates(_Symbol, InpTimeframe, 1, need_bars, bars)' in source
    assert 'CopyBuffer(g_ema_handle, 0, 1, 2, ema)' in source
