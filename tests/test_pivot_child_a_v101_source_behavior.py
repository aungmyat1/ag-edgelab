"""Policy A engineering checks without native MT5 execution or market data."""
from pathlib import Path
import re
import shutil
import subprocess


def test_policy_a_source_derived_cases():
    node = shutil.which('node')
    assert node, 'Node.js required for source-derived checks'
    result = subprocess.run(
        [node, '--test', str(Path(__file__).with_name('pivot_child_a_v101_source_harness.cjs'))],
        capture_output=True, text=True, encoding='utf-8', errors='strict',
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.search(r'(?:#|ℹ) fail 0\b', result.stdout), result.stdout


def test_policy_a_tester_and_capture_contract():
    root = Path(__file__).resolve().parents[1]
    s = (root / 'config/research/pivot_ema_rsi/policy_a_v101/Pivot_Dual_Ema_Rsi_Child_A_v101.mq5').read_text(encoding='utf-8')
    assert s.count('!MQLInfoInteger(MQL_TESTER)') == 2
    assert s.count('MQLInfoInteger(MQL_OPTIMIZATION)') == 2
    assert s.count('MQLInfoInteger(MQL_FORWARD)') == 2
    assert re.search(r'input bool\s+InpDryRun\s*= true;', s)
    assert 'CopyRates(_Symbol, PERIOD_D1, 1, 1, d1)' in s
    assert 'CopyRates(_Symbol, InpTimeframe, 1, need_bars, bars)' in s
    assert 'CopyBuffer(g_rsi_handle,      0, 1, 2, rsi)' in s
    assert 'SymbolInfoTick(_Symbol,quote)' in s
    assert 'g_trade.ResultPrice()' in s
    assert 'estimated_sl_loss=' in s and 'estimated_margin=' in s
    assert 'tp_rule = "PIVOT_R1"' in s and 'tp_rule = "PIVOT_S1"' in s
    assert '!InpSinglePosGuard' in s  # initialization refuses disabling the baseline guard
