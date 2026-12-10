"""Check test-double wiring; these checks do not execute the MQL5 fixtures."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / 'config/research/liquidity_sweep_reclaim_v011'


def test_every_execution_api_dependency_is_intercepted():
    header = (DIR / 'LSR_V011_Execution.mqh').read_text()
    fixture = (DIR / 'LSR_V011_ExecutionFixtures.mq5').read_text()
    include = fixture.index('#include "LSR_V011_Execution.mqh"')
    dependencies = ('MQLInfoInteger', 'SymbolInfoTick', 'SymbolInfoDouble', 'SymbolInfoInteger',
                    'GlobalVariableCheck', 'GlobalVariableSet', 'GlobalVariableDel',
                    'GlobalVariablesFlush', 'OrderCheck', 'OrderSend')
    for name in dependencies:
        assert re.search(r'\b' + name + r'\(', header)
        assert fixture.index(f'#define {name} FX_{name}') < include
        assert fixture.index(f'#undef {name}') > include
    # No newly introduced stateful/data APIs may silently escape interception.
    allowed = set(dependencies) | {'ResetLastError', 'GetLastError', 'MathIsValidNumber',
                                  'MathAbs', 'MathRound', 'Print', 'PrintFormat'}
    definitions = set(re.findall(r'\b(?:bool|void|uint)\s+(LSR11_\w+)\(', header))
    calls = set(re.findall(r'\b([A-Z]\w+)\(', re.sub(r'//[^\n]*', '', header)))
    assert calls <= allowed | definitions


def test_fixture_has_no_direct_order_or_data_operations():
    fixture = (DIR / 'LSR_V011_ExecutionFixtures.mq5').read_text()
    assert not re.search(r'\b(?:OrderSend|OrderCheck|CopyRates|CopyTicksRange|GlobalVariableSet|GlobalVariableDel)\s*\(', fixture)
    for refused in ('actual!=expected', 'actual==active', 'TERMINAL_CONNECTED', 'TERMINAL_TRADE_ALLOWED'):
        assert refused in fixture


def test_expected_cases_are_unique_and_cover_unknown_outcomes():
    fixture = (DIR / 'LSR_V011_ExecutionFixtures.mq5').read_text()
    cases = re.findall(r'Expect\("([^"]+)"', fixture)
    assert len(cases) == len(set(cases)) == 26
    assert {'timeout_no_duplicate', 'reinit_store_preserved', 'partial_acceptance_quarantine',
            'intent_write_failure', 'clear_failure_no_duplicate', 'reject_with_order_identity',
            'placed_missing_identity', 'false_send_with_success_code'} <= set(cases)
