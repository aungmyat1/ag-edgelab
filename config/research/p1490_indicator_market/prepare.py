"""Reproducible tester-only market-entry children; never launches a terminal."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / 'p1489_attempt_trace'
PARENT_NAME = 'PivotEmaRsiScalper_v1489_AttemptTraceResearch.mq5'
PARENT_SHA = 'c31a4907a4fa91d72ca6e46abe9afcca5a791f81f0a8a141602bc41d78e5b22d'


def span(source, name):
    start = re.search(r'^(?:bool|void|int|double) '+name+r'\(', source, re.M).start()
    pos = source.index('{', start) + 1
    depth = 1
    while depth:
        depth += (source[pos] == '{') - (source[pos] == '}')
        pos += 1
    return start, pos


def replace_function(source, name, replacement):
    a, b = span(source, name)
    return source[:a] + replacement + source[b:]


RULE_HELPERS = '''bool RecoveryCross(bool buy,double previous,double closed)
{
   return buy ? (previous<=40.0 && closed>40.0) : (previous>=60.0 && closed<60.0);
}
bool PivotReclaimed(bool buy,double low,double high,double close,double level)
{
   return level>0 && low<=level && high>=level && (buy ? close>level : close<level);
}
bool IndicatorRuleSelfTest()
{
   bool ok=RecoveryCross(true,40,41) && !RecoveryCross(true,39,40) &&
      !RecoveryCross(true,41,42) && RecoveryCross(false,60,59) &&
      !RecoveryCross(false,61,60) && !RecoveryCross(false,59,58) &&
      PivotReclaimed(true,99,102,101,100) && !PivotReclaimed(true,101,103,102,100) &&
      !PivotReclaimed(true,99,102,100,100) && PivotReclaimed(false,98,101,99,100) &&
      !PivotReclaimed(false,98,99,98,100) && !PivotReclaimed(false,98,101,100,100);
   Print(ok ? "INDICATOR_RULE_SELFTEST PASS cases=12" : "INDICATOR_RULE_SELFTEST FAIL");
   return ok;
}
'''

RECOVERY = '''int CheckConfluenceSignal(bool &outIsLong, double &outSL, double &outTP, double &outLevel, datetime &outSignalBarTime)
{
   outIsLong=false; outSL=0; outTP=0; outLevel=0; outSignalBarTime=0;
   MqlRates bars[]; ArraySetAsSeries(bars,true);
   if(CopyRates(_Symbol,g_execTf,0,3,bars)!=3) return 0;
   if(bars[1].time==g_lastDivTime) return 0;
   double fast[],mid[],slow[],rsi[];
   ArraySetAsSeries(fast,true); ArraySetAsSeries(mid,true);
   ArraySetAsSeries(slow,true); ArraySetAsSeries(rsi,true);
   if(CopyBuffer(g_hEmaFast,0,1,1,fast)!=1 ||
      CopyBuffer(g_hEmaMid,0,1,1,mid)!=1 ||
      CopyBuffer(g_hEmaSlow,0,1,1,slow)!=1 ||
      CopyBuffer(g_hRsi,0,1,2,rsi)!=2) return 0;
   // Series RSI[0] is shift 1, RSI[1] shift 2. Never use forming-bar RSI.
   TPivots piv=ComputeDailyPivots();
   double levels[5]={piv.s2,piv.s1,piv.pp,piv.r1,piv.r2};
   for(int side=0; side<2; side++)
   {
      bool buy=(side==0);
      if((buy && !InpTradeLongs) || (!buy && !InpTradeShorts)) continue;
      if(!Passes1HTrend(buy) || !PassesEmaAlignment(buy,fast[0],mid[0],slow[0])) continue;
      bool crossed=RecoveryCross(buy,rsi[1],rsi[0]);
      if(!crossed) continue;
      double level=0,nearest=DBL_MAX;
      for(int k=0;k<5;k++)
      {
         double v=levels[k];
         bool reclaim=PivotReclaimed(buy,bars[1].low,bars[1].high,bars[1].close,v);
         double distance=MathAbs(bars[1].close-v);
         if(reclaim && distance<nearest) { level=v; nearest=distance; }
      }
      if(level<=0) continue;
      outIsLong=buy; outLevel=level; outSignalBarTime=bars[1].time;
      outSL=buy ? bars[1].low-InpSlBufferPoints*_Point : bars[1].high+InpSlBufferPoints*_Point;
      outTP=ComputeTakeProfit(buy,ResolveEntryReference(buy,level,outSL),outSL,piv);
      return buy ? 1 : -1;
   }
   return 0;
}'''


def build_source(recovery=False):
    raw = (PARENT/PARENT_NAME).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PARENT_SHA
    source = raw.decode('utf-8-sig').replace('\r\n', '\n')
    version = '1.491' if recovery else '1.490'
    source = source.replace('#property version   "1.489"', f'#property version   "{version}"')
    source = source.replace('int OnInit()', RULE_HELPERS+'\nint OnInit()',1)
    source = source.replace('InpExecutionMode!=EXEC_LIMIT_ORDERS || !InpRequireRsiDiv ||',
        'InpExecutionMode!=EXEC_MARKET_ORDERS || '+('InpRequireRsiDiv || InpRequireRsiRange ||' if recovery else '!InpRequireRsiDiv ||'))
    if recovery:
        source = source.replace('!InpRequirePivot || !InpRequireEmaAlign || !InpRequireRsiRange ||',
                                '!InpRequirePivot || !InpRequireEmaAlign ||')
        source = replace_function(source, 'CheckConfluenceSignal', RECOVERY)
    # Execution bundle: one attempt, first available tick; no delayed opportunistic retries.
    source = source.replace('   if(!UpgradeSplitSelfTest()) return INIT_FAILED;', '''   if(InpRetryFailedSignals || InpMaxSignalTries!=1 || InpTrendTf!=PERIOD_H1 ||
      InpTrendEmaLen!=50 || InpTrendUse3Ema || InpEmaFast!=21 || InpEmaMid!=55 ||
      InpEmaSlow!=100 || InpRsiPeriod!=14 || InpRiskPct!=0.5 ||
      InpMaxSpreadToSL!=12.0 || InpAtrPeriod!=14 || InpTrailAtrMult!=2.0)
      return INIT_PARAMETERS_INCORRECT;
   if(!IndicatorRuleSelfTest() || !UpgradeSplitSelfTest()) return INIT_FAILED;''')
    source = source.replace('PIVOT_ONLY_SELFTEST PASS cases=5 route=CONFLUENCE_DIVERGENCE_ONLY',
                            f'INDICATOR_MARKET_{version} SELFTEST PASS cases=5 route='+('RSI_RECOVERY' if recovery else 'DIVERGENCE'))
    source = replace_function(source,'ResolveEntryReference', '''double ResolveEntryReference(bool isLong,double keyLevel,double slPrice)
{
   MqlTick tick={};
   if(!SymbolInfoTick(_Symbol,tick) || tick.bid<=0 || tick.ask<tick.bid) return 0;
   return NormalizeDouble(isLong ? tick.ask : tick.bid,_Digits);
}''')
    old='''   if(!ObsReadQuote(_Symbol,quote) || quote.bid<=0 || quote.ask<quote.bid ||
      keyLevel<=0 || (isLong ? keyLevel>=quote.ask : keyLevel<=quote.bid)) return ObsReject(ObsQuoteFailureReason(quote,isLong,keyLevel));'''
    assert old in source
    source=source.replace(old,'''   if(!ObsReadQuote(_Symbol,quote)) return ObsReject("QUOTE_READ_FAILED");
   if(quote.bid<=0 || quote.ask<quote.bid) return ObsReject("INVALID_QUOTE");''')
    a,b=span(source,'ExecuteScalpOrderCore')
    core=source[a:b].replace('   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);\n   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);',
                          '   double ask = quote.ask;\n   double bid = quote.bid;')
    source=source[:a]+core+source[b:]
    anchor='      double entryPrice = isLong ? ask : bid;'
    source=source.replace(anchor,anchor+'''
      ObsGeometry(entryPrice,slPrice);
      if(isLong ? slPrice>=entryPrice : slPrice<=entryPrice)
         return ObsReject(isLong ? "BUY_STOP_NOT_BELOW_ENTRY" : "SELL_STOP_NOT_ABOVE_ENTRY");
      // Recompute structural TP from the current requested market entry, not pivot price.
      tpPrice=ComputeTakeProfit(isLong,entryPrice,slPrice,ComputeDailyPivots());''',1)
    source=source.replace('string tag = "AUTO_PIVOT_EMA_RSI_DIV";',
                          'string tag = "'+('P1491_RSI_RECOVERY' if recovery else 'P1490_DIV_MARKET')+'";')
    a,b=span(source,'ProcessAutoEntry')
    process=source[a:b].replace('   if(!g_autoEnabled) return;',
        '   if(!g_autoEnabled) return;\n   // Advance bar clock even while occupied: never enter late after a mid-bar exit.\n   bool firstTickOfBar=IsNewBar();')
    process=process.replace('if(!g_pendActive && gateOk && IsNewBar())',
                            'if(!g_pendActive && gateOk && firstTickOfBar)')
    source=source[:a]+process+source[b:]
    # Management implementation must remain byte-for-byte equal to the parent.
    parent=raw.decode('utf-8-sig').replace('\r\n','\n')
    for name in ('ManageOpenPositions','ManagePendingLimits','OnTick','EvaluateRiskAndSize'):
        a,b=span(parent,name); c,d=span(source,name)
        assert parent[a:b]==source[c:d], name
    return source


def prepare():
    out=ROOT/'generated'; out.mkdir(exist_ok=True)
    (out/'P1489_AttemptTrace.mqh').write_bytes((PARENT/'P1489_AttemptTrace.mqh').read_bytes())
    preset=(PARENT/'TRACE_M5_ALL_HOURS.set').read_text(encoding='utf-16')
    ini=(PARENT/'TRACE_M5_ALL_HOURS.ini.template').read_text(encoding='utf-16')
    files=[]
    for version,recovery in ((1490,False),(1491,True)):
        name=f'PivotEmaRsiScalper_v{version}_IndicatorMarketResearch'
        (out/(name+'.mq5')).write_text(build_source(recovery),encoding='utf-8')
        settings=preset.replace('InpExecutionMode=1','InpExecutionMode=0').replace('InpRetryFailedSignals=true','InpRetryFailedSignals=false').replace('InpMaxSignalTries=3','InpMaxSignalTries=1')
        if recovery:
            settings=settings.replace('InpRequireRsiDiv=true','InpRequireRsiDiv=false').replace('InpRequireRsiRange=true','InpRequireRsiRange=false')
        setname=f'p{version}_M5_MARKET_r2.set'
        (out/setname).write_text(settings,encoding='utf-16',newline='\r\n')
        cfg=ini.replace('v1_489',f'v1_{str(version)[1:]}_r2').replace('PivotEmaRsiScalper_v1489_AttemptTraceResearch',name).replace('p1489_TRACE_M5_ALL_HOURS.set',setname)
        (out/f'P{version}.ini').write_text(cfg,encoding='utf-16',newline='\r\n')
    # Fresh parent is mandatory; sealed history is a reference, not a substitute run.
    (out/'P1489_CONTROL.ini').write_text(ini,encoding='utf-16',newline='\r\n')
    for p in sorted(out.iterdir()):
        if p.suffix in ('.mq5','.mqh','.set','.ini'):
            b=p.read_bytes(); files.append({'path':p.name,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)})
    (ROOT/'source_manifest.json').write_text(json.dumps({'parent_sha256':PARENT_SHA,'files':files},indent=2)+'\n')


if __name__=='__main__':
    prepare()
