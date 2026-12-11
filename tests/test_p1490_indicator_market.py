import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT/'config/research/p1490_indicator_market'
spec = importlib.util.spec_from_file_location('p1490_prepare', PACKAGE/'prepare.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_management_and_risk_unchanged():
    parent=(module.PARENT/module.PARENT_NAME).read_text(encoding='utf-8-sig')
    for recovery in (False,True):
        child=module.build_source(recovery)
        for name in ('ManageOpenPositions','ManagePendingLimits','OnTick','EvaluateRiskAndSize'):
            a,b=module.span(parent,name); c,d=module.span(child,name)
            assert parent[a:b]==child[c:d]


def test_execution_ablation_keeps_original_signal_detector():
    parent=(module.PARENT/module.PARENT_NAME).read_text(encoding='utf-8-sig')
    child=module.build_source(False)
    a,b=module.span(parent,'CheckConfluenceSignal'); c,d=module.span(child,'CheckConfluenceSignal')
    assert parent[a:b]==child[c:d]


def test_recovery_uses_completed_bars_and_strict_pivot():
    child=module.build_source(True)
    a,b=module.span(child,'CheckConfluenceSignal'); signal=child[a:b]
    assert 'CopyBuffer(g_hRsi,0,1,2,rsi)' in signal
    assert 'RecoveryCross(buy,rsi[1],rsi[0])' in signal
    assert 'InpRequireRsiDiv' not in signal
    assert 'PivotReclaimed(buy,bars[1].low,bars[1].high,bars[1].close,v)' in signal


def test_market_price_geometry_and_target_checked_before_risk():
    for recovery in (False,True):
        child=module.build_source(recovery)
        a,b=module.span(child,'ExecuteScalpOrderCore'); core=child[a:b]
        market=core[core.index('if(InpExecutionMode == EXEC_MARKET_ORDERS)'):core.index('//--- Mode B:')]
        assert market.index('slPrice>=entryPrice')<market.index('EvaluateRiskAndSize')<market.index('trade.Buy(')
        assert market.index('tpPrice=ComputeTakeProfit')<market.index('EvaluateRiskAndSize')
        assert 'keyLevel>=quote.ask' not in core


def test_fail_closed_research_and_one_attempt():
    for recovery in (False,True):
        child=module.build_source(recovery)
        assert 'MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_OPTIMIZATION)' in child
        assert 'InpRetryFailedSignals || InpMaxSignalTries!=1' in child
        assert 'InpExecutionMode!=EXEC_MARKET_ORDERS' in child
        assert 'INDICATOR_RULE_SELFTEST PASS cases=12' in child
        a,b=module.span(child,'ProcessAutoEntry'); process=child[a:b]
        assert process.index('firstTickOfBar=IsNewBar()')<process.index('if(HasOpenPositionOrOrder')
        assert 'gateOk && firstTickOfBar' in process
