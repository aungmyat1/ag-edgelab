import ast
from pathlib import Path

SOURCE=Path(__file__).resolve().parents[1]/'config/research/or4h_fakeout/capture_live5_costs.py'


def test_live_capture_only_calls_readers():
    tree=ast.parse(SOURCE.read_text(encoding='utf-8'))
    calls={n.func.attr for n in ast.walk(tree) if isinstance(n,ast.Call)
        and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='mt5'}
    assert calls<={'initialize','last_error','terminal_info','account_info','symbol_info','symbol_info_tick',
                  'copy_ticks_range','history_deals_get','shutdown'}


def test_credentials_and_pnl_not_selected_for_export():
    tree=ast.parse(SOURCE.read_text(encoding='utf-8'))
    strings={n.value for n in ast.walk(tree) if isinstance(n,ast.Constant) and isinstance(n.value,str)}
    assert not {'login','password','balance','equity','profit','comment'} & strings
    assert 'VTMarkets-Live 5' in strings and 'BTCUSD' in strings
