"""Reproduce the tester-only child from a hash-pinned local parent; never launch MT5."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def prepare():
    protected = json.loads((ROOT / 'protected_before.json').read_text())
    parent = protected['files'][0]
    raw = Path(parent['path']).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == parent['sha256']
    source = raw.decode('utf-8-sig').replace('\r\n', '\n')
    source = source.replace('#property version "1.432"', '#property version "1.485"')
    # Match whitespace in the original property declaration.
    source = re.sub(r'(#property\s+version\s+)"1\.432"', r'\1"1.485"', source)
    source = re.sub(r'(input ENUM_TIMEFRAMES\s+InpTimeframe\s*=\s*)PERIOD_CURRENT', r'\1PERIOD_M5', source)
    source = re.sub(r'(input ulong\s+InpMagicAuto\s*=\s*)20261206', r'\g<1>20261266', source)
    source = source.replace('#include <Trade\\Trade.mqh>', '''#include <Trade\\Trade.mqh>
#include "P148_VolSpreadFilter.mqh"
// Tester-only M5 v1.432 UTC-ON research child, not an M15 v1.483 port.
input bool   InpUseVolSpreadFilter = true;
input double InpMinAtrPrice = 0.0;
input double InpMinRangeToAtr = 0.50;
input double InpMaxRangeToAtr = 2.50;
input double InpMaxSpreadToSlPct = 15.0;

bool ResearchContextAllowed()
{
   return MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_OPTIMIZATION) &&
          !MQLInfoInteger(MQL_FORWARD) && InpMagicAuto==20261266;
}

bool ResearchFilterAllows(const MqlTick &tick,const double entry,const double stop,bool &retryable)
{
   bool pass=false; string why="";
   bool evaluated=EvalAtrRangeAndSpreadFilterTf(_Symbol,InpTimeframe,1,
      InpUseVolSpreadFilter,tick,entry,stop,InpMinAtrPrice,InpMinRangeToAtr,
      InpMaxRangeToAtr,InpMaxSpreadToSlPct,pass,why);
   // Preserve the parent's spread-rejection retry policy across all arms.
   if(evaluated && !pass && why=="spread_ratio") retryable=true;
   return evaluated && pass;
}
long g_vs_modify_attempts=0,g_vs_modify_requests_accepted=0;
bool ResearchPositionModify(const ulong ticket,const double sl,const double tp)
{
   if(!ResearchContextAllowed()) return false;
   g_vs_modify_attempts++;
   bool result=trade.PositionModify(ticket,sl,tp);
   // CTrade bool does not prove server execution; keep that distinction explicit.
   if(result) g_vs_modify_requests_accepted++;
   return result;
}
''')
    # Preserve every inherited modification's return value and surrounding branch.
    source = source.replace('trade.PositionModify(ticket, initSL, curTP)', 'ResearchPositionModify(ticket, initSL, curTP)')
    source = source.replace('trade.PositionModify(ticket, targetBE, curTP)', 'ResearchPositionModify(ticket, targetBE, curTP)')
    source = source.replace('trade.PositionModify(ticket, candSL, curTP)', 'ResearchPositionModify(ticket, candSL, curTP)')
    needle = '   if(HasOpenPositionOrOrder(magicNumber)) return false;\n\n   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);\n   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);'
    assert source.count(needle) == 1
    source = source.replace(needle, '''   if(!ResearchContextAllowed() || magicNumber!=20261266) return false;
   if(HasOpenPositionOrOrder(magicNumber)) return false;
   MqlTick candidateTick={};
   // One atomic snapshot for candidate geometry and incremental spread gate.
   if(!SymbolInfoTick(_Symbol,candidateTick) ||
      !MathIsValidNumber(candidateTick.ask) || !MathIsValidNumber(candidateTick.bid) ||
      candidateTick.bid<=0 || candidateTick.ask<candidateTick.bid) return false;
   double ask=candidateTick.ask;
   double bid=candidateTick.bid;''')
    for side, entry in [('isLong', 'entryPrice'), ('true', 'limitPrice'), ('false', 'limitPrice')]:
        needle = f'if(!EvaluateRiskAndSize({side}, {entry}, slPrice, lots, outRetryable))'
        assert source.count(needle) == 1
        source = source.replace(needle, f'if(!ResearchFilterAllows(candidateTick,{entry},NormalizeDouble(slPrice,_Digits),outRetryable)) return false;\n      {needle}')
    source = source.replace('int OnInit()\n{', '''int OnInit()
{
   if(!ResearchContextAllowed() || InpTimeframe!=PERIOD_M5 || !InpAutoEntry)
      return INIT_PARAMETERS_INCORRECT;
   if(!P148VsSelfTest()) { Print("VOLSPREAD_SELFTEST FAIL"); return INIT_FAILED; }
   Print("VOLSPREAD_SELFTEST PASS cases=11");
   int mask=0;
   if(P148VsClassify(1,1,0,InpMinAtrPrice,InpMinRangeToAtr,
      InpMaxRangeToAtr,InpMaxSpreadToSlPct,mask)==VS_ERROR)
      return INIT_PARAMETERS_INCORRECT;''')
    source = source.replace('void OnDeinit(const int reason)\n{', '''void OnDeinit(const int reason)
{
   if(!MQLInfoInteger(MQL_TESTER)) return;
   P148VsPrintAndRelease();
   PrintFormat("VOLSPREAD_MODIFY attempts=%I64d ctrade_true=%I64d server_execution=NOT_RECONCILED",
               g_vs_modify_attempts,g_vs_modify_requests_accepted);''')
    source = source.replace('   if(id != CHARTEVENT_OBJECT_CLICK) return;', '   if(!ResearchContextAllowed()) return;\n   if(id != CHARTEVENT_OBJECT_CLICK) return;')
    needle = 'void OnTick()\n{\n   ManagePendingLimits();\n   ManageOpenPositions();'
    assert source.count(needle) == 1
    source = source.replace(needle, '''void OnTick()
{
   if(!ResearchContextAllowed()) return;
   ManagePendingLimits();
   ManageOpenPositions();
   ProcessAutoEntry();
}

void ProcessAutoEntry()
{''')
    assert '"P148_VolSpreadFilter.mqh"' in source
    assert re.search(r'#property\s+version\s+"1.485"', source)
    (ROOT / 'PivotEmaRsiScalper_v1485_VolSpreadResearch.mq5').write_text(source, encoding='utf-8')
    seed = ROOT.parent / 'mt5_scalping_backtest/m5_v1432/m5_v1432_candidate.set'
    base = seed.read_text(encoding='utf-16')
    assert 'InpMagicAuto=20261266' in base and 'InpUtcGateEnable=true' in base
    for arm, enabled, low, high, spread in [('A',False,.5,2.5,15),('B',True,.5,2.5,0),('C',True,0,0,15),('D',True,.5,2.5,15)]:
        extra = {'InpUseVolSpreadFilter':str(enabled).lower(), 'InpMinAtrPrice':0,
                 'InpMinRangeToAtr':low,'InpMaxRangeToAtr':high,'InpMaxSpreadToSlPct':spread}
        text = base.rstrip()+'\n'+'\n'.join(f'{k}={v}' for k,v in extra.items())+'\n'
        (ROOT / f'run_{arm}.set').write_text(text, encoding='utf-16')
        # Deliberately non-runnable extension until runtime/data admission passes.
        (ROOT / f'run_{arm}.ini.template').write_text(f'''[Tester]
Expert=Research_Releases\\P148_SpecA\\v1_485\\PivotEmaRsiScalper_v1485_VolSpreadResearch.ex5
ExpertParameters=run_{arm}.set
Symbol=BTCUSD
Period=M5
Model=4
FromDate=2026.08.01
ToDate=2026.10.01
Deposit=10000
Currency=USD
Leverage=1:500
Optimization=0
ForwardMode=0
UseLocal=1
UseRemote=0
UseCloud=0
Visual=0
ExecutionMode=0
Report=reports\\p1485_run_{arm}
ReplaceReport=0
ShutdownTerminal=1
''', encoding='utf-16')


if __name__ == '__main__':
    prepare()
