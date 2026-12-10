"""Fail-closed packaging/route checks; native execution is separately required."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'config/research/p1488_pivot_ema_rsi_only'


def source():
    return (ROOT / 'PivotEmaRsiScalper_v1488_PivotOnlyResearch.mq5').read_text()


def test_no_entry_route_bypasses_divergence():
    s = source()
    assert 'CheckSweepConfirmationSignal' not in s
    assert 'IsSweepRejectionCandle' not in s
    auto = s.split('void ProcessAutoEntry()', 1)[1].split('void OnTick()', 1)[0]
    assert auto.count('CheckConfluenceSignal(') == 1
    assert '!InpRequireRsiDiv' in s.split('int OnInit()', 1)[1]
    assert 'void OnChartEvent(' not in s


def test_divergence_does_not_replace_daily_pivot_with_old_swing():
    s = source()
    assert 'keyLvl    = rates[k].low' not in s
    assert 'keyLvl    = rates[k].high' not in s
    reference = s.split('double ResolveEntryReference(', 1)[1].split('int OnInit()', 1)[0]
    assert 'return NormalizeDouble(keyLevel,_Digits);' in reference
    assert 'InpLimitRetracePct' not in reference


def test_safety_and_management_order():
    s = source()
    tick = s.split('void OnTick()', 1)[1].split('void OnTradeTransaction', 1)[0]
    assert tick.index('UpgradeResearchContext') < tick.index('ManagePendingLimits();')
    assert tick.index('ManagePendingLimits();') < tick.index('ManageOpenPositions();') < tick.index('ProcessAutoEntry();')
    assert 'magicNumber!=20261266' in s
    assert 'MQLInfoInteger(MQL_OPTIMIZATION)' in s
    assert 'MQLInfoInteger(MQL_FORWARD)' in s
    assert 'if(!MQLInfoInteger(MQL_TESTER)) return;' in s


def test_exact_half_size_and_runner_confirmation():
    s = source()
    assert 'outLots=UpgradeSplitLots(outLots,' in s
    assert 'MathFloor(lots/(2.0*step)+1e-9)*2.0*step' in s
    assert 'g_meta[idx].partialDone && g_meta[idx].beDone' in s
    assert 'MathAbs(curVol-g_meta[idx].initialLots*0.5)' in s
    assert 'trade.ResultRetcode()==TRADE_RETCODE_DONE_PARTIAL' in s
    assert 'double trailDist = atrVal * InpTrailAtrMult;' in s


def test_preset_matches_owner_strategy():
    raw = (ROOT / 'FIRST_M5_ALL_HOURS.set').read_bytes()
    assert raw[:2] == b'\xff\xfe'
    values = dict(line.split('=', 1) for line in raw.decode('utf-16').splitlines()
                  if '=' in line and not line.startswith(';'))
    expected = {'InpTimeframe':'5','InpMagicAuto':'20261266','InpRequireRsiDiv':'true',
                'InpRequirePivot':'true','InpRequireEmaAlign':'true','InpRequireRsiRange':'true',
                'InpExecutionMode':'1','InpUsePartial':'true','InpPartialClosePct':'50.0',
                'InpPartialTriggerRR':'1.0','InpUseBreakeven':'true','InpBeTriggerRR':'1.0',
                'InpUseTrail':'true','InpTrailStartRR':'1.0','InpTrailAtrMult':'2.0',
                'InpManageMode':'0','InpEnsureNetProfit':'false','InpExp5Enable':'false',
                'InpMinDailyRangeAtrMult':'0.0','InpManageManualTrades':'false'}
    assert {key: values[key] for key in expected} == expected


def test_template_cannot_shutdown_current_terminal():
    raw = (ROOT / 'FIRST_M5_ALL_HOURS.ini.template').read_bytes()
    assert raw.startswith(b'\xff\xfe')
    text = raw.decode('utf-16')
    assert '\r\n' in text and 'ShutdownTerminal=0' in text
    assert 'ExpertParameters=p1488_FIRST_M5_ALL_HOURS.set' in text
    assert 'Optimization=0' in text and 'UseCloud=0' in text
