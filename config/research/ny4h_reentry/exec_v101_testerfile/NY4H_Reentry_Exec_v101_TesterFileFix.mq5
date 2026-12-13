// Source-only transport repair; not compiled or launched.
// NY4H_REENTRY_EXEC_V1_00 - performance-capable NY 4H range re-entry child.
// Distinct from dry-run-only NY4H_REENTRY_RESEARCH_V1_02.
// Order path exists but is double-gated: InpDryRun=true by default AND
// InpExecAuthorized=false by default. Tester-only; no chart/demo/live route.
#property strict
#property version "1.01"
#property tester_file "PROVISIONAL_DIAGNOSTIC_ONLY_UNVERIFIED_BROKER_CLOCK.csv"
#include <Trade/Trade.mqh>

input bool   InpDryRun             = true;   // true = plan audit only, no orders
input bool   InpExecAuthorized     = false;  // must be true for InpDryRun=false
input string InpRunId              = "NY4H_EXEC_V101_DEV";
input ulong  InpMagicNumber        = 114498506;
input double InpRiskPercent        = 0.25;
input double InpMaxSpreadToSLPct   = 15.0;
input int    InpMaxTradesPerNYDay  = 3;
input int    InpCutoffNYHour       = 22;
input int    InpRangeLookbackBars  = 12;
input int    InpAtrPeriod          = 14;
input double InpMaxBreakoutATRMult = 2.5;
input double InpSLBufferPoints     = 10;
input double InpMinRangePoints     = 20;
input double InpRewardToRisk       = 2.0;
// CSV, no header: server_from_epoch,server_to_exclusive_epoch,server_minus_ny_seconds.
// Must be supplied from qualified historical clock authority; no guessed defaults.
input string InpClockSchedule      = "";
input string InpClockAuthorityId   = "";
input string InpAuditFile          = "NY4H_EXEC_V101_DEV.csv";

struct ClockSegment { datetime first; datetime end; int shift; };
ClockSegment clockSegments[];
CTrade trade;
int atrHandle=INVALID_HANDLE,audit=INVALID_HANDLE,dayKey=0,side=0,dayCount=0;
datetime g_lastM5BarTime=0,lastObserved=0;
double rangeHigh=0,rangeLow=0,extreme=0;
bool ready=false,rangeRejected=false;
long signals=0,terminals=0,qualified=0,accepted=0;

bool Valid(double x) { return MathIsValidNumber(x); }
bool TesterContext() { return MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_OPTIMIZATION) &&
                              !MQLInfoInteger(MQL_FORWARD); }
bool Context() { return TesterContext() && (InpDryRun || InpExecAuthorized); }
int DateKey(datetime t) { MqlDateTime d; TimeToStruct(t,d); return d.year*10000+d.mon*100+d.day; }
bool ToNY(datetime server,datetime &ny,int &segment)
{
   for(int i=0;i<ArraySize(clockSegments);i++)
      if(server>=clockSegments[i].first && server<clockSegments[i].end)
      { ny=server-clockSegments[i].shift; segment=i; return true; }
   return false;
}
void Event(string kind,string reason,datetime bar=0,double entry=0,double stop=0,
           double target=0,double lots=0,double risk=0,double margin=0,double spread=0,
           uint retcode=0,ulong order=0,ulong deal=0)
{
   FileWrite(audit,InpRunId,kind,reason,TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS),
      TimeToString(bar,TIME_DATE|TIME_SECONDS),signals,dayKey,side,rangeLow,rangeHigh,
      entry,stop,target,lots,risk,margin,spread,AccountInfoDouble(ACCOUNT_EQUITY),
      (long)retcode,(long)order,(long)deal);
   FileFlush(audit);
}
void Reject(string reason,datetime bar) { terminals++; Event("REJECT",reason,bar); }
bool Occupied()
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   { ulong ticket=PositionGetTicket(i); if(ticket && PositionGetString(POSITION_SYMBOL)==_Symbol &&
      (ulong)PositionGetInteger(POSITION_MAGIC)==InpMagicNumber) return true; }
   for(int i=OrdersTotal()-1;i>=0;i--)
   { ulong ticket=OrderGetTicket(i); if(ticket && OrderGetString(ORDER_SYMBOL)==_Symbol &&
      (ulong)OrderGetInteger(ORDER_MAGIC)==InpMagicNumber) return true; }
   return false;
}
bool LoadClock()
{
   if(InpClockSchedule=="" || InpClockAuthorityId=="") return false;
   int f=FileOpen(InpClockSchedule,FILE_READ|FILE_CSV|FILE_ANSI,',');
   if(f==INVALID_HANDLE) { PrintFormat("NY4H_CLOCK_OPEN_FAILED file=%s error=%d data=%s",InpClockSchedule,GetLastError(),TerminalInfoString(TERMINAL_DATA_PATH)); return false; }
   bool ok=true;
   while(!FileIsEnding(f))
   {
      long first=StringToInteger(FileReadString(f));
      long end=StringToInteger(FileReadString(f));
      long shift=StringToInteger(FileReadString(f));
      int n=ArraySize(clockSegments);
      if(first<=0 || end<=first || shift < -86400 || shift > 86400 || shift%60!=0 ||
         (n>0 && first!=clockSegments[n-1].end)) { ok=false; break; }
      ArrayResize(clockSegments,n+1);
      clockSegments[n].first=(datetime)first; clockSegments[n].end=(datetime)end;
      clockSegments[n].shift=(int)shift;
   }
   FileClose(f); return ok && ArraySize(clockSegments)>0;
}
bool BuildRange(datetime now,datetime nyNow,int nowSegment)
{
   if(ready || rangeRejected) return ready;
   MqlDateTime d; TimeToStruct(nyNow,d); if(d.hour<4) return false;
   d.hour=0; d.min=0; d.sec=0;
   datetime nyStart=StructToTime(d);
   datetime serverStart=nyStart+clockSegments[nowSegment].shift;
   // Reject a day whose required window intersects an unqualified clock transition.
   datetime firstNY,lastNY; int a,b;
   if(!ToNY(serverStart,firstNY,a) || !ToNY(serverStart+14399,lastNY,b) ||
      a!=nowSegment || b!=nowSegment || firstNY!=nyStart || lastNY!=nyStart+14399)
   { rangeRejected=true; Event("RANGE_REJECT","CLOCK_TRANSITION"); return false; }
   MqlRates bars[]; ArraySetAsSeries(bars,false);
   int n=CopyRates(_Symbol,PERIOD_M5,serverStart,serverStart+14399,bars);
   if(n!=48) { rangeRejected=true; Event("RANGE_REJECT","NOT_48_BARS"); return false; }
   double hi=-DBL_MAX,lo=DBL_MAX;
   for(int i=0;i<48;i++)
   {
      if(bars[i].time!=serverStart+i*300 || bars[i].time+300>now ||
         !Valid(bars[i].high) || !Valid(bars[i].low) || bars[i].low<=0 || bars[i].high<bars[i].low)
      { rangeRejected=true; Event("RANGE_REJECT","GAP_OR_INVALID"); return false; }
      hi=MathMax(hi,bars[i].high); lo=MathMin(lo,bars[i].low);
   }
   if(hi<=lo || (hi-lo)/_Point<InpMinRangePoints)
   { rangeRejected=true; Event("RANGE_REJECT","MINIMUM_HEIGHT"); return false; }
   rangeHigh=hi; rangeLow=lo; ready=true; Event("RANGE_LOCKED","COMPLETE_48"); return true;
}
void Plan(bool buy,double savedExtreme,datetime signalBar)
{
   signals++;
   datetime ny; int seg; MqlDateTime d;
   if(!ToNY(TimeCurrent(),ny,seg)) { Reject("ENTRY_CLOCK_UNAVAILABLE",signalBar); return; }
   TimeToStruct(ny,d);
   if(DateKey(ny)!=dayKey || d.hour>=InpCutoffNYHour)
   { Reject("ENTRY_CUTOFF_OR_DAY",signalBar); return; }
   if(dayCount>=InpMaxTradesPerNYDay) { Reject("DAILY_CAP",signalBar); return; }
   if(Occupied()) { Reject("OCCUPIED",signalBar); return; }
   MqlTick q={};
   if(!SymbolInfoTick(_Symbol,q) || !Valid(q.bid) || !Valid(q.ask) || q.bid<=0 || q.ask<q.bid)
   { Reject("INVALID_QUOTE",signalBar); return; }
   double entry=buy?q.ask:q.bid;
   double stop=savedExtreme+(buy?-1:1)*InpSLBufferPoints*_Point;
   double atr[];
   if(CopyBuffer(atrHandle,0,1,1,atr)!=1 || !Valid(atr[0]) || atr[0]<=0)
   { Reject("ATR_UNAVAILABLE",signalBar); return; }
   MqlRates recent[];
   if(CopyRates(_Symbol,PERIOD_M5,1,InpRangeLookbackBars,recent)!=InpRangeLookbackBars)
   { Reject("ROLLING_HISTORY_UNAVAILABLE",signalBar); return; }
   if(MathAbs(entry-stop)>atr[0]*InpMaxBreakoutATRMult)
   {
      double local=buy?DBL_MAX:-DBL_MAX;
      for(int i=0;i<ArraySize(recent);i++)
      {
         if(!Valid(recent[i].low) || !Valid(recent[i].high) || recent[i].low<=0 || recent[i].high<recent[i].low)
         { Reject("INVALID_ROLLING_BAR",signalBar); return; }
         if(buy && recent[i].low<entry) local=MathMin(local,recent[i].low);
         if(!buy && recent[i].high>entry) local=MathMax(local,recent[i].high);
      }
      double proposed=local+(buy?-1:1)*InpSLBufferPoints*_Point;
      if(buy?(proposed>stop && proposed<entry):(proposed<stop && proposed>entry)) stop=proposed;
   }
   double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(!Valid(tick) || tick<=0) { Reject("INVALID_TICK_SIZE",signalBar); return; }
   stop=NormalizeDouble((buy?MathFloor(stop/tick):MathCeil(stop/tick))*tick,_Digits);
   double distance=buy?entry-stop:stop-entry;
   if(!Valid(distance) || distance<=0) { Reject("STOP_DIRECTION",signalBar); return; }
   double spread=(q.ask-q.bid)/distance*100;
   if(spread>InpMaxSpreadToSLPct) { Reject("SPREAD_TO_STOP",signalBar); return; }
   double target=NormalizeDouble(MathRound((entry+(buy?1:-1)*distance*InpRewardToRisk)/tick)*tick,_Digits);
   double minDistance=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point;
   if(buy?(q.bid-stop<minDistance || target-q.bid<minDistance):
          (stop-q.ask<minDistance || q.ask-target<minDistance))
   { Reject("BROKER_STOP_DISTANCE",signalBar); return; }
   ENUM_ORDER_TYPE action=buy?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
   double unit=0,equity=AccountInfoDouble(ACCOUNT_EQUITY);
   if(!Valid(equity) || equity<=0 || !OrderCalcProfit(action,_Symbol,1.0,entry,stop,unit) || !Valid(unit) || unit>=0)
   { Reject("RISK_METRICS",signalBar); return; }
   double budget=equity*InpRiskPercent/100.0;
   double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),minLot=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double maxLot=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   if(!Valid(step) || !Valid(minLot) || !Valid(maxLot) || step<=0 || minLot<=0 || maxLot<minLot)
   { Reject("VOLUME_SPEC",signalBar); return; }
   double raw=budget/(-unit);
   bool clampedDown=(raw>maxLot);
   double lots=NormalizeDouble(MathFloor(MathMin(raw,maxLot)/step)*step,8);
   if(!Valid(lots) || lots<minLot) { Reject("VOLUME_BELOW_MINIMUM",signalBar); return; }
   if((-unit)*lots>budget+1e-8) { Reject("RISK_CAP",signalBar); return; }
   double margin=0,free=AccountInfoDouble(ACCOUNT_MARGIN_FREE);
   if(!OrderCalcMargin(action,_Symbol,lots,entry,margin) || !Valid(margin) || margin<0 || !Valid(free) || margin>free)
   { Reject("MARGIN",signalBar); return; }
   dayCount++; qualified++;
   if(InpDryRun)
   {
      terminals++;
      Event("DRY_RUN_PLAN",buy?"BUY":"SELL",signalBar,entry,stop,target,lots,(-unit)*lots,margin,spread);
      // Diagnostic plans do not create positions, reserve margin, change equity or simulate exits.
      return;
   }
   if(clampedDown) Event("SIZE_CLAMPED_TO_MAX_LOT","CLAMP",signalBar,entry,stop,target,lots,(-unit)*lots,margin,spread);
   trade.SetExpertMagicNumber(InpMagicNumber);
   bool ok = buy ? trade.Buy(lots,_Symbol,entry,stop,target,"NY4H_EXEC_BUY")
                 : trade.Sell(lots,_Symbol,entry,stop,target,"NY4H_EXEC_SELL");
   uint code=trade.ResultRetcode();
   bool done = ok && (code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_DONE_PARTIAL || code==TRADE_RETCODE_PLACED);
   if(done) accepted++;
   terminals++;
   Event(done?"ENTRY_ACCEPTED":"ENTRY_REJECTED",buy?"BUY":"SELL",signalBar,entry,stop,target,
      lots,(-unit)*lots,margin,spread,code,trade.ResultOrder(),trade.ResultDeal());
}
int OnInit()
{
   if(!Context() || _Period!=PERIOD_M5 || InpRunId=="" || InpAuditFile=="" ||
      InpMagicNumber!=114498506 || InpRiskPercent!=0.25 || InpMaxSpreadToSLPct!=15 ||
      InpMaxTradesPerNYDay!=3 || InpCutoffNYHour!=22 || InpRangeLookbackBars!=12 ||
      InpAtrPeriod!=14 || InpMaxBreakoutATRMult!=2.5 || InpSLBufferPoints!=10 ||
      InpMinRangePoints!=20 || InpRewardToRisk!=2 || !LoadClock())
      return INIT_PARAMETERS_INCORRECT;
   if(!InpDryRun && !InpExecAuthorized) return INIT_PARAMETERS_INCORRECT;
   // Refuse overwrite even in tester sandbox. Use a new run-bound evidence path.
   if(FileIsExist(InpAuditFile)) return INIT_FAILED;
   audit=FileOpen(InpAuditFile,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(audit==INVALID_HANDLE) return INIT_FAILED;
   FileWrite(audit,"run_id","event","reason","server_time","signal_bar","signal_id","ny_day",
      "side","range_low","range_high","entry","sl","tp","lots","planned_risk","margin",
      "spread_pct","equity","retcode","order","deal");
   atrHandle=iATR(_Symbol,PERIOD_M5,InpAtrPeriod);
   if(atrHandle==INVALID_HANDLE) return INIT_FAILED;
   if(!InpDryRun) trade.SetTypeFillingBySymbol(_Symbol);
   PrintFormat("NY4H_EXEC_INIT dry_run=%d exec_authorized=%d tester_only=1 leverage=%I64d clock_authority=%s",
      (int)InpDryRun,(int)InpExecAuthorized,AccountInfoInteger(ACCOUNT_LEVERAGE),InpClockAuthorityId);
   Event("INIT",InpClockAuthorityId); return INIT_SUCCEEDED;
}
void OnTick()
{
   if(!Context()) return;
   datetime forming=iTime(_Symbol,PERIOD_M5,0);
   if(forming<=0 || forming==g_lastM5BarTime) return;
   datetime previous=g_lastM5BarTime; g_lastM5BarTime=forming;
   datetime now=TimeCurrent(),ny; int seg;
   if(!ToNY(now,ny,seg)) { side=0; extreme=0; Event("CLOCK_REJECT","NO_MAPPING"); return; }
   int key=DateKey(ny);
   if(key!=dayKey)
   { dayKey=key;ready=false;rangeRejected=false;side=0;extreme=0;dayCount=0;rangeHigh=0;rangeLow=0; }
   if(!BuildRange(now,ny,seg)) return;
   if(Occupied()) { side=0;extreme=0;Event("OCCUPIED","RESET");return; }
   if(previous==0 || forming-previous!=300 || now-forming>=300)
   { side=0;extreme=0;Event("SKIP","STARTUP_GAP_OR_STALE");return; }
   MqlDateTime d;TimeToStruct(ny,d);if(d.hour>=InpCutoffNYHour) return;
   MqlRates bars[];if(CopyRates(_Symbol,PERIOD_M5,1,1,bars)!=1) return;
   MqlRates b=bars[0];datetime barNY;int bs;
   if(!ToNY(b.time,barNY,bs) || bs!=seg || DateKey(barNY)!=dayKey || b.time+300!=forming ||
      b.time<=lastObserved) { side=0;extreme=0;Event("SKIP","BAR_CLOCK_OR_SEQUENCE");return; }
   lastObserved=b.time;TimeToStruct(barNY,d);if(d.hour<4) return;
   if(!Valid(b.close) || !Valid(b.low) || !Valid(b.high) || b.low<=0 || b.high<b.low ||
      b.close<b.low || b.close>b.high)
   { side=0;extreme=0;Event("SKIP","INVALID_SIGNAL_BAR");return; }
   if(b.close>rangeHigh) { extreme=side==1?MathMax(extreme,b.high):b.high;side=1;return; }
   if(b.close<rangeLow) { extreme=side==-1?MathMin(extreme,b.low):b.low;side=-1;return; }
   if(side==0) return;
   extreme=side==1?MathMax(extreme,b.high):MathMin(extreme,b.low);
   if(!(b.close>rangeLow && b.close<rangeHigh)) return;
   bool buy=side==-1;double saved=extreme;side=0;extreme=0;Plan(buy,saved,b.time);
}
void OnDeinit(const int reason)
{
   if(atrHandle!=INVALID_HANDLE) IndicatorRelease(atrHandle);
   if(audit!=INVALID_HANDLE)
   { Event("SUMMARY",StringFormat("reason=%d signals=%I64d terminals=%I64d qualified=%I64d accepted=%I64d dry_run=%d",
      reason,signals,terminals,qualified,accepted,(int)InpDryRun));FileClose(audit); }
}
