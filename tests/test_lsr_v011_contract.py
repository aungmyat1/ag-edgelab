"""Offline integration/lineage checks; do not claim MQL5 runtime acceptance."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'config/research/liquidity_sweep_reclaim_v010'
CHILD = ROOT / 'config/research/liquidity_sweep_reclaim_v011'


def source(folder, name):
    return (folder / name).read_text(encoding='utf-8')


def function(text, name):
    match = re.search(r'\b(?:bool|void|double|int)\s+' + name + r'\s*\(', text)
    assert match, name
    start = text.index('{', match.start())
    depth = 1
    end = start + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[match.start():end]


def test_parent_checksum_and_child_input_parity():
    manifest = PARENT / 'manifest.json'
    assert hashlib.sha256(manifest.read_bytes()).hexdigest() == (PARENT / 'manifest.sha256').read_text().split()[0]
    for item in json.loads(manifest.read_text())['artifacts'].values():
        if isinstance(item, dict) and item.get('path') and item.get('sha256'):
            path = Path(item['path'])
            if not path.is_absolute():
                path = ROOT / path
            assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256']
    assert (CHILD / 'LiquiditySweepReclaim_v011_ExecutionChecked.set').read_bytes() == (PARENT / 'LiquiditySweepReclaim_v010_RegimeON.set').read_bytes()


def test_signal_risk_and_management_are_unchanged():
    parent = source(PARENT, 'LiquiditySweepReclaim_v010_RegimeON.mq5')
    child = source(CHILD, 'LiquiditySweepReclaim_v011_ExecutionChecked.mq5')
    for name in ('CheckSweepConfirmationSignal', 'EvaluateRiskAndSize', 'ComputeTakeProfit',
                 'ResolveEntryReference', 'ManagePendingLimits', 'ManageOpenPositions',
                 'ProcessAutoEntry', 'OnTradeTransaction'):
        assert function(parent, name) == function(child, name), name
    assert source(PARENT, 'LSR_V010_Guards.mqh').replace('LSR_V010', 'LSR_V011') == source(CHILD, 'LSR_V011_Guards.mqh')


def test_no_pending_ctrade_bypass():
    child = source(CHILD, 'LiquiditySweepReclaim_v011_ExecutionChecked.mq5')
    assert 'trade.BuyLimit(' not in child
    assert 'trade.SellLimit(' not in child
    assert child.count('if(LSR11_SendLimit(') == 2
    assert 'if(!LSR_CanOpenNewTrade() || !LSR11_ExecutionUnlocked())' in child


def test_checked_request_is_not_changed_before_send():
    header = source(CHILD, 'LSR_V011_Execution.mqh')
    start = header.index('OrderCheck(request,check)')
    end = header.index('OrderSend(request,result)')
    assert start < end
    assert not re.search(r'request\.\w+\s*=', header[start:end])
    assert 'check.retcode!=0' in header[start:end]
    assert header.index('GlobalVariableSet(LSR11_LOCK_KEY,1)') < end
    assert header.index('GlobalVariablesFlush();', start) < end


def test_ambiguous_response_cannot_clear_lock():
    header = source(CHILD, 'LSR_V011_Execution.mqh')
    assert header.count('OrderSend(') == 1
    assert header.count('GlobalVariableDel(') == 1
    assert 'LSR11_DefiniteRejection(result.retcode) && result.order==0 && result.deal==0' in header
    reject = function(header, 'LSR11_DefiniteRejection')
    for code in ('TRADE_RETCODE_TIMEOUT', 'TRADE_RETCODE_CONNECTION', 'TRADE_RETCODE_DONE_PARTIAL'):
        assert 'case ' + code not in reject
    assert 'GlobalVariableCheck(LSR11_LOCK_KEY)' in function(header, 'LSR11_ExecutionUnlocked')


def test_no_unpinned_startup_bypass():
    pins = source(CHILD, 'LSR_V011_Pins.mqh')
    for flag in ('LSR_SPEC_PIN_READY', 'LSR_COST_PIN_READY', 'LSR_HISTORY_PIN_READY'):
        assert f'{flag}=false;' in pins
    header = source(CHILD, 'LSR_V011_Execution.mqh')
    assert '!MQLInfoInteger(MQL_TESTER) || !g_lsrStartupValidated' in header
