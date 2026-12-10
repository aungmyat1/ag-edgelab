"""Create observation-only v1.489; reverse every patch to verify exact parent recovery."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / 'p1488_pivot_ema_rsi_only'
PARENT_NAME = 'PivotEmaRsiScalper_v1488_PivotOnlyResearch.mq5'
CHILD_NAME = 'PivotEmaRsiScalper_v1489_AttemptTraceResearch.mq5'


def function_span(source, name):
    match = re.search(r'^(?:bool|void) '+name+r'\(', source, re.M)
    assert match, name
    start = match.start()
    opening = source.index('{', start)
    depth, end = 1, opening+1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return start, end


def prepare():
    raw = (PARENT/PARENT_NAME).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == '1a19b5e6913fb778411697e11132b80757383ddf1fb6b76a554134f97fb664a4'
    original = raw.decode('utf-8-sig').replace('\r\n','\n')
    source = original
    patches = []
    def patch(before, after):
        nonlocal source
        assert source.count(before)==1, before[:100]
        source = source.replace(before, after, 1)
        patches.append({'before': before, 'after': after})
    def edit_function(name, transform):
        start,end = function_span(source,name)
        before = source[start:end]
        after = transform(before)
        patch(before, after)
    patch('#property version   "1.488"', '#property version   "1.489"')
    patch('double NormalizeVolume(double lots)', '#include "P1489_AttemptTrace.mqh"\n\ndouble NormalizeVolume(double lots)')
    def risk(s):
        reasons=iter(['INVALID_STOP_DISTANCE','BROKER_MIN_STOP_DISTANCE','SPREAD_TO_STOP',
                      'RISK_METRICS_UNAVAILABLE','VOLUME_ZERO_AFTER_SPLIT','INSUFFICIENT_MARGIN'])
        assert s.count('return false;')==6
        s=re.sub(r'return false;',lambda _: 'return ObsReject("'+next(reasons)+'");',s)
        s=s.replace('   double slDist = MathAbs(entryPrice - slPrice);',
                    '   double slDist = MathAbs(entryPrice - slPrice);\n   ObsRiskEntry(entryPrice,slPrice);')
        anchor='                                   (freezeLevel > 0 ? freezeLevel * _Point : _Point));'
        assert anchor in s
        s=s.replace(anchor,anchor+'\n   ObsBrokerMinimum(minAllowedDist);')
        s=s.replace('   double spreadPctOfSL = (spread / slDist) * 100.0;',
                    '   double spreadPctOfSL = (spread / slDist) * 100.0;\n   ObsRiskQuote(ask,bid,spreadPctOfSL,minAllowedDist);')
        anchor='                           SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN));'
        assert anchor in s
        s=s.replace(anchor,anchor+'\n   ObsLots(rawLots,outLots);')
        s=s.replace('if(OrderCalcMargin(', 'if(ObsOrderCalcMargin(')
        s=s.replace('         double freeMargin = AccountInfoDouble(ACCOUNT_MARGIN_FREE);',
                    '         double freeMargin = AccountInfoDouble(ACCOUNT_MARGIN_FREE);\n         ObsFreeMargin(freeMargin);')
        s=s.replace('   return true;', '   ObsRiskPass();\n   return true;')
        return s
    edit_function('EvaluateRiskAndSize',risk)
    def execute(s):
        replacements=iter([
            'return ObsReject("RESEARCH_CONTEXT_OR_MAGIC");',
            'return ObsReject(ObsQuoteFailureReason(quote,isLong,keyLevel));',
            'return ObsReject("EXISTING_POSITION_OR_ORDER");',
            'return ObsPropagateFailure();',
            'return ObsReject("MARKET_REQUEST_NOT_DONE_OR_PLACED");',
            'return ObsReject("BUY_STOP_NOT_BELOW_ENTRY");',
            'return ObsPropagateFailure();',
            'return ObsReject("BUY_LIMIT_REQUEST_FALSE");',
            'return ObsReject("SELL_STOP_NOT_ABOVE_ENTRY");',
            'return ObsPropagateFailure();',
            'return ObsReject("SELL_LIMIT_REQUEST_FALSE");',
            'return ObsReject("UNSUPPORTED_EXECUTION_MODE");'])
        assert s.count('return false;')==12
        s=re.sub(r'return false;',lambda _:next(replacements),s)
        s=s.replace('bool ExecuteScalpOrder(', 'bool ExecuteScalpOrderCore(',1)
        s=s.replace('SymbolInfoTick(_Symbol,quote)', 'ObsReadQuote(_Symbol,quote)')
        for side in ['true','false']:
            line=f'         slPrice = ApplySlAtrFloor({side}, limitPrice, slPrice, atrFill);'
            assert line in s
            s=s.replace(line,line+'\n         ObsGeometry(limitPrice,slPrice);')
        s=s.replace('      if(!ok || (trade.ResultRetcode()',
                    '      ObsTradeResult(ok,entryPrice,slPrice,tpPrice,lots);\n      if(!ok || (trade.ResultRetcode()')
        s=s.replace('trade.BuyLimit(', 'ObsBuyLimit(').replace('trade.SellLimit(', 'ObsSellLimit(')
        return s+'''

bool ExecuteScalpOrder(bool isLong,double slPrice,double tpPrice,double keyLevel,
                       const string commentTag,ulong magicNumber)
{
   ObsAttemptBegin(isLong,keyLevel,slPrice,tpPrice);
   bool returned=ExecuteScalpOrderCore(isLong,slPrice,tpPrice,keyLevel,commentTag,magicNumber);
   ObsAttemptEnd(returned,g_pendTries);
   return returned;
}'''
    edit_function('ExecuteScalpOrder',execute)
    def auto(s):
        s=s.replace('         g_lastDivTime = g_pendBarTime;   // the live order consumed this signal bar',
                    '         ObsSignalEnd("EXISTING_POSITION_OR_ORDER");\n         g_lastDivTime = g_pendBarTime;   // the live order consumed this signal bar')
        old='   if(g_pendActive && (curForm == 0 || curForm != g_lastBarTime))\n      g_pendActive = false;'
        assert old in s
        s=s.replace(old,'''   if(g_pendActive && (curForm == 0 || curForm != g_lastBarTime))
   {
      ObsSignalEnd("SIGNAL_BAR_EXPIRED");
      g_pendActive = false;
   }''')
        s=s.replace('         g_upg_signals++;', '         g_upg_signals++;\n         ObsSignalStart(g_upg_signals,sigBar,isLong,lvl,sl,tp);')
        s=s.replace('      g_lastDivTime = g_pendBarTime;   // consume the signal bar only after success',
                    '      ObsSignalEnd(accepted ? "RETURN_TRUE" : "EXISTING_ORDER_OR_POSITION");\n      g_lastDivTime = g_pendBarTime;   // consume the signal bar only after success')
        s=s.replace('      //--- Fail-closed: mark the bar consumed so we stop retrying this signal.',
                    '      ObsSignalEnd("RETRIES_CONSUMED");\n      //--- Fail-closed: mark the bar consumed so we stop retrying this signal.')
        return s
    edit_function('ProcessAutoEntry',auto)
    edit_function('OnDeinit',lambda s:s.replace('   if(!MQLInfoInteger(MQL_TESTER)) return;',
                  '   if(!MQLInfoInteger(MQL_TESTER)) return;\n   ObsFinish(g_upg_signals,g_upg_attempts);'))
    # An executable witness for the mechanical instrumentation edits, not runtime parity.
    recovered=source
    for item in reversed(patches):
        assert recovered.count(item['after'])==1
        recovered=recovered.replace(item['after'],item['before'],1)
    assert recovered==original
    (ROOT/CHILD_NAME).write_text(source,encoding='utf-8')
    (ROOT/'instrumentation_patches.json').write_text(json.dumps(patches,indent=2)+'\n')
    (ROOT/'source_recovery_check.json').write_text(json.dumps({
        'status':'PASS_EXACT_NORMALIZED_PARENT_RECOVERY','parent_raw_sha256':hashlib.sha256(raw).hexdigest(),
        'normalized_parent_sha256':hashlib.sha256(original.encode()).hexdigest(),
        'recovered_sha256':hashlib.sha256(recovered.encode()).hexdigest(),'patches':len(patches),
        'runtime_parity_proven':False},indent=2)+'\n')
    (ROOT/'TRACE_M5_ALL_HOURS.set').write_bytes((PARENT/'FIRST_M5_ALL_HOURS.set').read_bytes())
    ini=(PARENT/'FIRST_M5_ALL_HOURS.ini.template').read_text(encoding='utf-16')
    ini=ini.replace('v1_488','v1_489').replace('v1488_PivotOnlyResearch','v1489_AttemptTraceResearch').replace('p1488_FIRST_M5_ALL_HOURS.set','p1489_TRACE_M5_ALL_HOURS.set')
    (ROOT/'TRACE_M5_ALL_HOURS.ini.template').write_text(ini,encoding='utf-16',newline='\r\n')


if __name__=='__main__':
    prepare()
