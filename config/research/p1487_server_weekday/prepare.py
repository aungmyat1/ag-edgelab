"""Build a distinct tester-only weekday child; no terminal launch or live writes."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / 'p1485_volspread'
SOURCE = 'PivotEmaRsiScalper_v1485_VolSpreadResearch.mq5'
CHILD = 'PivotEmaRsiScalper_v1487_WeekdayResearch.mq5'


def prepare():
    raw = (PARENT / SOURCE).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == '2189aca7c7422c69b637444ebd25d59165c91988e66c2549f3cf7856e5cc8265'
    s = raw.decode('utf-8-sig').replace('\r\n', '\n')
    s = re.sub(r'(#property\s+version\s+)"1\.485"', r'\1"1.487"', s)
    helper = '''// Weekday boundaries use broker server time; session gating remains a separate factor.
input bool InpWeekdaysOnlyServer = false;
long g_weekday_blocked_bars=0;
datetime g_weekday_last_blocked_bar=0;

bool IsWeekdayServer(const datetime server_stamp)
{
   MqlDateTime server;
   if(!TimeToStruct(server_stamp,server)) return false;
   return server.day_of_week>=1 && server.day_of_week<=5;
}

bool WeekdayBoundarySelfTest()
{
   return IsWeekdayServer(StringToTime("2026.08.21 23:59:59")) &&
          !IsWeekdayServer(StringToTime("2026.08.22 00:00:00")) &&
          !IsWeekdayServer(StringToTime("2026.08.23 23:59:59")) &&
          IsWeekdayServer(StringToTime("2026.08.24 00:00:00"));
}

bool WeekdaySubmissionAllowed(const datetime server_now)
{
   if(!InpWeekdaysOnlyServer) return true;
   if(server_now<=0) return false;
   return IsWeekdayServer(server_now);
}

'''
    s = s.replace('bool ResearchContextAllowed()', helper + 'bool ResearchContextAllowed()', 1)
    old = 'if(!ResearchContextAllowed() || magicNumber!=20261266) return false;'
    assert s.count(old) == 1
    s = s.replace(old, old + '\n   if(!WeekdaySubmissionAllowed(TimeCurrent())) return false;')
    old = '   if(!ResearchContextAllowed() || InpTimeframe!=PERIOD_M5 || !InpAutoEntry)'
    assert s.count(old) == 1
    s = s.replace(old, '   if(!ResearchContextAllowed() || InpTimeframe!=PERIOD_M5 || !InpAutoEntry ||\n      InpUseVolSpreadFilter)')
    s = s.replace('   if(!P148VsSelfTest())', '''   if(!WeekdayBoundarySelfTest()) { Print("WEEKDAY_SELFTEST FAIL"); return INIT_FAILED; }
   Print("WEEKDAY_SELFTEST PASS cases=4");
   if(!P148VsSelfTest())''', 1)
    old = 'void ProcessAutoEntry()\n{\n'
    assert s.count(old) == 1
    s = s.replace(old, old + '''   if(!WeekdaySubmissionAllowed(TimeCurrent()))
   {
      datetime bar=iTime(_Symbol,InpTimeframe,0);
      if(bar>0 && bar!=g_weekday_last_blocked_bar)
      {
         g_weekday_last_blocked_bar=bar;
         g_weekday_blocked_bars++;
      }
      return;
   }
''')
    old = '   P148VsPrintAndRelease();'
    s = s.replace(old, '''   PrintFormat("WEEKDAY_SERVER_V1 enabled=%s blocked_observed_bars=%I64d timezone=BROKER_SERVER pending_policy=KEEP_MANAGING_AND_ALLOW_FILL",
      InpWeekdaysOnlyServer ? "true" : "false",g_weekday_blocked_bars);
''' + old)
    (ROOT / CHILD).write_text(s, encoding='utf-8')
    for name in ['P148_VolSpreadFilter.mqh', 'P148_VolSpreadRules.mqh', 'P148_TfHelpers.pinned.mqh']:
        (ROOT / name).write_bytes((PARENT / name).read_bytes())
    base = (PARENT / 'run_A.set').read_text(encoding='utf-16').rstrip()
    for arm, enabled, session in [('ALL_DAYS', 'false', True), ('WEEKDAYS', 'true', True),
                                  ('ALL_DAYS_24H', 'false', False), ('WEEKDAYS_24H', 'true', False)]:
        seed = base if session else base.replace('InpUtcGateEnable=true', 'InpUtcGateEnable=false')
        (ROOT / f'{arm}.set').write_text(seed+'\nInpWeekdaysOnlyServer='+enabled+'\n', encoding='utf-16', newline='\r\n')
        text = f'''[Tester]
Expert=Research_Releases\\P148_SpecA\\v1_487\\PivotEmaRsiScalper_v1487_WeekdayResearch.ex5
ExpertParameters=p1487_{arm}.set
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
'''
        (ROOT / f'{arm}.ini.template').write_text(text, encoding='utf-16', newline='\r\n')


if __name__ == '__main__':
    prepare()
