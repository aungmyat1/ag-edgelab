"""Generate a tester-only, confluence-only child from an immutable parent."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PARENT = Path(r'C:\Users\aungp\AppData\Roaming\MetaQuotes\Terminal\9BB124B7D418C7FB69DF2865535BA9BF\MQL5\Experts\Research_Releases\P148_SpecA\v1_483\PivotEmaRsiScalper_v148_Exp5H1SlopeRsi.mq5')
PARENT_SHA = '750e911604a9c8ec8b5b1f56ec8bae23cdeef5b78e79aed200b24e9006453b6a'
CHILD = 'PivotEmaRsiScalper_v1488_PivotOnlyResearch.mq5'


def remove_function(source, name):
    match = re.search(r'^(?:bool|int|double|void) '+name+r'\(', source, re.M)
    assert match, name
    opening = source.index('{', match.start())
    depth = 1
    end = opening + 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[:match.start()] + source[end:]


def prepare():
    raw = PARENT.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PARENT_SHA
    s = raw.decode('utf-8-sig').replace('\r\n', '\n')
    s = re.sub(r'(#property\s+version\s+)"1\.483"', r'\1"1.488"', s)
    s = re.sub(r'(input ulong\s+InpMagicAuto\s*=\s*)20261206', r'\g<1>20261266', s)
    s = re.sub(r'(input ENUM_TIMEFRAMES\s+InpTimeframe\s*=\s*)PERIOD_CURRENT', r'\1PERIOD_M5', s)
    s = remove_function(s, 'CheckSweepConfirmationSignal')
    s = remove_function(s, 'IsSweepRejectionCandle')
    old = '''      int sig = CheckSweepConfirmationSignal(isLong, sl, tp, lvl, sigBar);
      string tag = "AUTO_SWEEP_REJECT";
      if(sig == 0)
      {
         sig = CheckConfluenceSignal(isLong, sl, tp, lvl, sigBar);
         tag = "AUTO_PIVOT_EMA_RSI";
      }'''
    assert old in s
    s = s.replace(old, '''      int sig = CheckConfluenceSignal(isLong, sl, tp, lvl, sigBar);
      string tag = "AUTO_PIVOT_EMA_RSI_DIV";''')
    # Divergence confirms the pivot entry; never replace its level with an old swing.
    for line in ['                  keyLvl    = rates[k].low;\n', '                  keyLvl    = rates[k].high;\n']:
        assert s.count(line) == 1
        s = s.replace(line, '')
    s = remove_function(s, 'ResolveEntryReference')
    helper = '''// v1.488 research-only rules. No live execution or manual-entry route.
long g_upg_signals=0,g_upg_attempts=0,g_upg_partial_requests_done=0;

bool UpgradeResearchContext()
{
   return MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_OPTIMIZATION) &&
          !MQLInfoInteger(MQL_FORWARD) && InpMagicAuto==20261266;
}

double UpgradeSplitLots(const double lots,const double step,const double min_lot)
{
   if(!MathIsValidNumber(lots) || !MathIsValidNumber(step) ||
      !MathIsValidNumber(min_lot) || lots<=0 || step<=0 || min_lot<=0) return 0;
   double result=NormalizeDouble(MathFloor(lots/(2.0*step)+1e-9)*2.0*step,8);
   if(result/2.0+step*1e-7<min_lot) return 0;
   return result;
}

bool UpgradeSplitSelfTest()
{
   return MathAbs(UpgradeSplitLots(.31,.01,.01)-.30)<1e-9 &&
          MathAbs(UpgradeSplitLots(.02,.01,.01)-.02)<1e-9 &&
          UpgradeSplitLots(.01,.01,.01)==0 &&
          UpgradeSplitLots(.2,0,.01)==0 &&
          MathAbs(UpgradeSplitLots(.137,.001,.001)-.136)<1e-9;
}

// Strict Daily Classic Pivot limit price, without a non-pivot retrace fallback.
double ResolveEntryReference(bool isLong,double keyLevel,double slPrice)
{
   if(!MathIsValidNumber(keyLevel) || keyLevel<=0) return 0;
   return NormalizeDouble(keyLevel,_Digits);
}

'''
    s = s.replace('int OnInit()\n{', helper + '''int OnInit()
{
   if(!UpgradeResearchContext() || InpTimeframe!=PERIOD_M5 || !InpAutoEntry ||
      InpExecutionMode!=EXEC_LIMIT_ORDERS || !InpRequireRsiDiv ||
      !InpRequirePivot || !InpRequireEmaAlign || !InpRequireRsiRange ||
      !InpRequire1HTrend || InpExp5Enable || !InpUsePartial ||
      !InpUseBreakeven || !InpUseTrail || InpManageMode!=MGMT_ADVANCED ||
      InpPartialClosePct!=50.0 || InpPartialTriggerRR!=1.0 ||
      InpBeTriggerRR!=1.0 || InpTrailStartRR!=1.0 || InpEnsureNetProfit ||
      InpMinSlAtrMult!=0.0 || InpManageManualTrades ||
      AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
      return INIT_PARAMETERS_INCORRECT;
   if(!UpgradeSplitSelfTest()) return INIT_FAILED;
   Print("PIVOT_ONLY_SELFTEST PASS cases=5 route=CONFLUENCE_DIVERGENCE_ONLY session=BROKER_ALL_HOURS");''')
    old = '   if(HasOpenPositionOrOrder(magicNumber)) return false;'
    assert s.count(old) == 1
    s = s.replace(old, '''   if(!UpgradeResearchContext() || magicNumber!=20261266) return false;
   g_upg_attempts++;
   MqlTick quote={};
   if(!SymbolInfoTick(_Symbol,quote) || quote.bid<=0 || quote.ask<quote.bid ||
      keyLevel<=0 || (isLong ? keyLevel>=quote.ask : keyLevel<=quote.bid)) return false;
''' + old)
    old = '   outLots          = NormalizeVolume(rawLots);'
    assert s.count(old) == 1
    s = s.replace(old, old + '''
   // Floor to two broker volume steps so a legal exact 50/50 split is possible.
   outLots=UpgradeSplitLots(outLots,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),
                           SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN));''')
    s = s.replace('if(trade.PositionClosePartial(ticket, closeVol))',
                  '''if(trade.PositionClosePartial(ticket, closeVol) &&
               (trade.ResultRetcode()==TRADE_RETCODE_DONE || trade.ResultRetcode()==TRADE_RETCODE_DONE_PARTIAL))''')
    s = s.replace('if(idx >= 0) g_meta[idx].partialDone = true;',
                  'if(idx >= 0) { g_meta[idx].partialDone = true; g_upg_partial_requests_done++; }', 1)
    old = 'if(InpUseTrail && reachedTrailStart && atrVal > 0.0)'
    assert s.count(old) == 1
    s = s.replace(old, '''if(InpUseTrail && reachedTrailStart && atrVal > 0.0 && idx>=0 &&
         g_meta[idx].partialDone && g_meta[idx].beDone &&
         MathAbs(curVol-g_meta[idx].initialLots*0.5)<=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP)*1e-6)''')
    s = s.replace('void OnTick()\n{', 'void OnTick()\n{\n   if(!UpgradeResearchContext()) return;')
    s = s.replace('void ProcessAutoEntry()\n{', 'void ProcessAutoEntry()\n{\n   if(!UpgradeResearchContext()) return;')
    s = s.replace('      if(sig != 0)\n      {', '''      if(sig != 0)
      {
         g_upg_signals++;
         PrintFormat("PIVOT_ONLY_SIGNAL bar=%s side=%s pivot=%.8f sl=%.8f tp=%.8f",
            TimeToString(sigBar),isLong ? "BUY" : "SELL",lvl,sl,tp);''', 1)
    s = remove_function(s, 'OnChartEvent')
    for target in ['newBE', 'candidateSL']:
        old = f'if(trade.PositionModify(ticket, {target}, curTP))'
        s = s.replace(old, old[:-1]+' && trade.ResultRetcode()==TRADE_RETCODE_DONE)')
    s = s.replace('void OnDeinit(const int reason)\n{', '''void OnDeinit(const int reason)
{
   if(!MQLInfoInteger(MQL_TESTER)) return;
   PrintFormat("PIVOT_ONLY_V1 signals=%I64d submission_attempts=%I64d partial_requests_done=%I64d physical_release=NOT_PROVEN_IN_TESTER",
      g_upg_signals,g_upg_attempts,g_upg_partial_requests_done);''')
    (ROOT / CHILD).write_text(s, encoding='utf-8')
    seed = ROOT.parent / 'mt5_scalping_backtest/optional_m5_v1483/optional_m5_v1483_candidate.set'
    values = dict(line.split('=',1) for line in seed.read_text(encoding='utf-16').splitlines()
                  if '=' in line and not line.startswith(';'))
    changes = {'InpTimeframe':'5','InpRiskPct':'0.5','InpMagicAuto':'20261266',
               'InpRequireRsiDiv':'true','InpExp5Enable':'false','InpTrendUse3Ema':'false',
               'InpManageManualTrades':'false','InpGateManualTrades':'true',
               'InpEnsureNetProfit':'false','InpMaxSpreadToSL':'12.0',
               'InpMinDailyRangeAtrMult':'0.0','InpManageMode':'0',
               'InpUsePartial':'true','InpPartialClosePct':'50.0','InpPartialTriggerRR':'1.0',
               'InpUseBreakeven':'true','InpBeTriggerRR':'1.0',
               'InpUseTrail':'true','InpTrailStartRR':'1.0','InpTrailAtrMult':'2.0'}
    values.update(changes)
    (ROOT/'FIRST_M5_ALL_HOURS.set').write_text(
        '; TESTER ONLY: confluence + required divergence, exact-half sizing, ATR runner.\n'+
        '\n'.join(f'{k}={v}' for k,v in values.items())+'\n', encoding='utf-16', newline='\r\n')
    (ROOT/'preset_changes.json').write_text(json.dumps({'seed':str(seed),'overrides':changes},indent=2)+'\n')
    (ROOT/'FIRST_M5_ALL_HOURS.ini.template').write_text('''[Tester]
Expert=Research_Releases\\P148_SpecA\\v1_488\\PivotEmaRsiScalper_v1488_PivotOnlyResearch.ex5
ExpertParameters=p1488_FIRST_M5_ALL_HOURS.set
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
ReplaceReport=0
ShutdownTerminal=0
''', encoding='utf-16', newline='\r\n')


if __name__ == '__main__':
    prepare()
