// Separate tester-only family. Supplier original and all repairs are documented.
#property strict
#property version "1.00"
#include <Trade/Trade.mqh>
input int InpSessionStartHour=7;      // FIXED broker-server time; not a NY conversion
input int InpSessionStartMin=0;
input bool InpAllowMultipleTrades=true;
input double InpRiskPercent=0.5;      // Equity; matched comparison budget
input double InpFixedLot=0.0;         // Fixed volume forbidden in this comparison
input double InpRewardRatio=2.0;
input double InpSLBufferPoints=10;
input double InpMaxSpreadPct=12.0;
input int InpMagicNumber=20261292;
input bool InpCapOversizedSL=true;
input double InpMaxBreakoutATR=2.5;
input int InpSwingLookback=6;
CTrade trade;
int atrHandle=INVALID_HANDLE;
datetime lastBar=0,sessionStart=0;
double rangeHigh=0,rangeLow=0,extreme=0;
bool ready=false,sessionTraded=false;
int breakout=0; // 1 above (short setup), -1 below (long setup), 0 none
long candidates=0,terminals=0,requests=0,accepted=0,ranges=0;

datetime Anchor(datetime now,int hour,int minute)
{
   MqlDateTime d; TimeToStruct(now,d); d.hour=hour; d.min=minute; d.sec=0;
   datetime start=StructToTime(d);
   return now<start ? start-86400 : start;
}
double FloorLots(double raw,double step,double minLot,double maxLot)
{
   if(!MathIsValidNumber(raw) || raw<=0 || step<=0 || minLot<=0 || maxLot<minLot) return 0;
   double lots=NormalizeDouble(MathFloor(MathMin(raw,maxLot)/step)*step,8);
   return lots<minLot || lots>raw+1e-9 ? 0 : lots;
}
bool Inside(double close,double low,double high) { return close>low && close<high; }
bool NativeSelfTest()
{
   bool ok=Anchor(D'2026.08.02 06:59',7,0)==D'2026.08.01 07:00' &&
      Anchor(D'2026.08.02 07:00',7,0)==D'2026.08.02 07:00' &&
      FloorLots(0.009,0.01,0.01,100)==0 &&
      MathAbs(FloorLots(0.039,0.01,0.01,100)-0.03)<1e-9 &&
      FloorLots(1,0,0.01,100)==0 && FloorLots(1,0.01,0.01,0.5)==0.5 &&
      Inside(100,99,101) && !Inside(99,99,101) && !Inside(101,99,101);
   Print(ok ? "OR4H_SELFTEST PASS cases=9" : "OR4H_SELFTEST FAIL");
   return ok;
}
bool ResearchContext()
{
   return MQLInfoInteger(MQL_TESTER) && !MQLInfoInteger(MQL_OPTIMIZATION) &&
          !MQLInfoInteger(MQL_FORWARD) && InpMagicNumber==20261292;
}
int OnInit()
{
   if(!ResearchContext() || _Period!=PERIOD_M5 || InpSessionStartHour!=7 || InpSessionStartMin!=0 ||
      InpRiskPercent!=0.5 || InpFixedLot!=0 || InpMaxSpreadPct!=12 || InpRewardRatio!=2 ||
      InpSLBufferPoints!=10 || !InpCapOversizedSL || InpMaxBreakoutATR!=2.5 ||
      InpSwingLookback!=6 || !InpAllowMultipleTrades ||
      AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
      return INIT_PARAMETERS_INCORRECT;
   if(!NativeSelfTest()) return INIT_FAILED;
   trade.SetExpertMagicNumber(InpMagicNumber); trade.SetDeviationInPoints(20);
   trade.SetAsyncMode(false);
   if(!trade.SetTypeFillingBySymbol(_Symbol)) return INIT_FAILED;
   atrHandle=iATR(_Symbol,PERIOD_M5,14);
   if(atrHandle==INVALID_HANDLE) return INIT_FAILED;
   Print("OR4H_INIT anchor=07:00_FIXED_BROKER range=4H schedule=ALL_DAYS risk=0.5_equity tp=2R management=SL_TP_ONLY");
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason)
{
   if(atrHandle!=INVALID_HANDLE) IndicatorRelease(atrHandle);
   if(!MQLInfoInteger(MQL_TESTER)) return;
   PrintFormat("OR4H_SUMMARY candidates=%I64d terminals=%I64d requests=%I64d accepted=%I64d ranges=%I64d",
      candidates,terminals,requests,accepted,ranges);
}
bool Occupied()
{
   for(int i=PositionsTotal()-1;i>=0;i--)
   {
      ulong id=PositionGetTicket(i);
      if(id>0 && PositionGetString(POSITION_SYMBOL)==_Symbol &&
         PositionGetInteger(POSITION_MAGIC)==InpMagicNumber) return true;
   }
   for(int i=OrdersTotal()-1;i>=0;i--)
   {
      ulong id=OrderGetTicket(i);
      if(id>0 && OrderGetString(ORDER_SYMBOL)==_Symbol &&
         OrderGetInteger(ORDER_MAGIC)==InpMagicNumber) return true;
   }
   return false;
}
void UpdateRange(datetime now)
{
   datetime start=Anchor(now,InpSessionStartHour,InpSessionStartMin);
   if(start!=sessionStart)
   {
      sessionStart=start; ready=false; sessionTraded=false; breakout=0;
      extreme=0; rangeHigh=0; rangeLow=0;
   }
   if(ready || now<sessionStart+14400) return;
   MqlRates bars[]; ArraySetAsSeries(bars,false);
   int count=CopyRates(_Symbol,PERIOD_M5,sessionStart,sessionStart+14400-1,bars);
   if(count!=48)
   {
      PrintFormat("OR4H_RANGE_REJECT session=%s reason=NOT_48_BARS observed=%d",TimeToString(sessionStart),count);
      return;
   }
   double hi=-DBL_MAX,lo=DBL_MAX;
   for(int k=0;k<48;k++)
   {
      if(bars[k].time!=sessionStart+k*300 || bars[k].time+300>now ||
         !MathIsValidNumber(bars[k].high) || !MathIsValidNumber(bars[k].low) ||
         bars[k].low<=0 || bars[k].high<bars[k].low)
      { Print("OR4H_RANGE_REJECT reason=GAP_OR_INVALID_BAR"); return; }
      hi=MathMax(hi,bars[k].high); lo=MathMin(lo,bars[k].low);
   }
   if(hi<=lo) { Print("OR4H_RANGE_REJECT reason=ZERO_RANGE"); return; }
   rangeHigh=hi; rangeLow=lo; ready=true; ranges++;
   PrintFormat("OR4H_RANGE session=%s low=%.8f high=%.8f bars=48",TimeToString(start),lo,hi);
}
void FinishCandidate(const string reason,bool called=false,bool api=false,uint retcode=0)
{
   terminals++;
   PrintFormat("OR4H_END id=%I64d reason=%s request_called=%d api_bool=%d retcode=%u order=%I64u deal=%I64u",
      candidates,reason,(int)called,(int)api,retcode,called ? trade.ResultOrder() : 0,called ? trade.ResultDeal() : 0);
}
void Execute(bool buy,double breakoutExtreme,datetime signalBar)
{
   candidates++;
   PrintFormat("OR4H_SIGNAL id=%I64d bar=%s side=%s extreme=%.8f",candidates,
      TimeToString(signalBar,TIME_DATE|TIME_SECONDS),buy ? "BUY" : "SELL",breakoutExtreme);
   MqlTick q={};
   if(!SymbolInfoTick(_Symbol,q) || !MathIsValidNumber(q.bid) || !MathIsValidNumber(q.ask) || q.bid<=0 || q.ask<q.bid)
   { FinishCandidate("INVALID_QUOTE"); return; }
   double entry=buy ? q.ask : q.bid;
   double stop=breakoutExtreme+(buy ? -1 : 1)*InpSLBufferPoints*_Point;
   bool tightened=false;
   if(InpCapOversizedSL)
   {
      double atr[];
      if(CopyBuffer(atrHandle,0,1,1,atr)!=1 || !MathIsValidNumber(atr[0]) || atr[0]<=0)
      { FinishCandidate("ATR_UNAVAILABLE"); return; }
      if(MathAbs(entry-stop)>atr[0]*InpMaxBreakoutATR)
      {
         MqlRates recent[];
         if(CopyRates(_Symbol,PERIOD_M5,1,InpSwingLookback,recent)!=InpSwingLookback)
         { FinishCandidate("STRUCTURE_UNAVAILABLE"); return; }
         double local=buy ? DBL_MAX : -DBL_MAX;
         for(int i=0;i<ArraySize(recent);i++) local=buy ? MathMin(local,recent[i].low) : MathMax(local,recent[i].high);
         double proposed=local+(buy ? -1 : 1)*InpSLBufferPoints*_Point;
         // Never widen or put the proposed protective stop on the wrong side.
         if(buy ? (proposed>stop && proposed<entry) : (proposed<stop && proposed>entry))
         { stop=proposed; tightened=true; }
      }
   }
   double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(tick<=0) { FinishCandidate("TICK_SIZE_UNAVAILABLE"); return; }
   stop=NormalizeDouble((buy ? MathFloor(stop/tick) : MathCeil(stop/tick))*tick,_Digits);
   double distance=buy ? entry-stop : stop-entry;
   if(distance<=0) { FinishCandidate("INVALID_STOP_GEOMETRY"); return; }
   double ratio=(q.ask-q.bid)/distance*100;
   if(ratio>InpMaxSpreadPct) { FinishCandidate("SPREAD_TO_STOP"); return; }
   double target=entry+(buy ? 1 : -1)*distance*InpRewardRatio;
   target=NormalizeDouble(MathRound(target/tick)*tick,_Digits);
   double minDistance=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*_Point;
   // Validate protective orders against the executable opposite quote as well.
   if(buy ? (q.bid-stop<minDistance || target-q.bid<minDistance) :
            (stop-q.ask<minDistance || q.ask-target<minDistance))
   { FinishCandidate("BROKER_STOP_DISTANCE"); return; }
   double unitProfit=0;
   ENUM_ORDER_TYPE type=buy ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
   if(!OrderCalcProfit(type,_Symbol,1.0,entry,stop,unitProfit) || !MathIsValidNumber(unitProfit) || unitProfit>=0)
   { FinishCandidate("RISK_METRICS_UNAVAILABLE"); return; }
   double risk=AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0;
   if(!MathIsValidNumber(risk) || risk<=0) { FinishCandidate("INVALID_RISK_BUDGET"); return; }
   double lots=FloorLots(risk/(-unitProfit),SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),
      SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX));
   if(lots<=0) { FinishCandidate("VOLUME_BELOW_MINIMUM"); return; }
   double planned=-unitProfit*lots;
   if(planned>risk+1e-8) { FinishCandidate("RISK_CAP"); return; }
   double margin=0;
   if(!OrderCalcMargin(type,_Symbol,lots,entry,margin) || !MathIsValidNumber(margin) || margin<0 || margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE))
   { FinishCandidate("MARGIN_UNAVAILABLE_OR_INSUFFICIENT"); return; }
   PrintFormat("OR4H_PLAN id=%I64d entry=%.8f sl=%.8f tp=%.8f lots=%.8f planned_risk=%.8f budget=%.8f spread_pct=%.8f tightened=%d",
      candidates,entry,stop,target,lots,planned,risk,ratio,(int)tightened);
   requests++;
   bool api=buy ? trade.Buy(lots,_Symbol,entry,stop,target,"OR4H_RESEARCH_BUY") :
                  trade.Sell(lots,_Symbol,entry,stop,target,"OR4H_RESEARCH_SELL");
   uint code=trade.ResultRetcode();
   bool ok=api && (code==TRADE_RETCODE_DONE || code==TRADE_RETCODE_DONE_PARTIAL || code==TRADE_RETCODE_PLACED);
   if(ok) { accepted++; sessionTraded=true; }
   FinishCandidate(ok ? "REQUEST_ACCEPTED" : "REQUEST_NOT_ACCEPTED",true,api,code);
}
void OnTick()
{
   if(!ResearchContext()) return;
   datetime forming=iTime(_Symbol,PERIOD_M5,0);
   if(forming<=0 || forming==lastBar) return;
   lastBar=forming; // Advance clock even while a position is open.
   datetime now=TimeCurrent();
   UpdateRange(now);
   if(!ready || now>=sessionStart+86400 || (!InpAllowMultipleTrades && sessionTraded)) return;
   if(Occupied()) { breakout=0; extreme=0; return; }
   MqlRates bars[];
   if(CopyRates(_Symbol,PERIOD_M5,1,1,bars)!=1) return;
   MqlRates bar=bars[0];
   if(bar.time<sessionStart+14400 || bar.time+300>now || bar.time>=sessionStart+86400) return;
   if(bar.close>rangeHigh)
   {
      if(breakout!=1) PrintFormat("OR4H_BREAKOUT bar=%s side=ABOVE previous=%d",TimeToString(bar.time),breakout);
      extreme=breakout==1 ? MathMax(extreme,bar.high) : bar.high;
      breakout=1; return; // An opposite breakout supersedes the old setup.
   }
   if(bar.close<rangeLow)
   {
      if(breakout!=-1) PrintFormat("OR4H_BREAKOUT bar=%s side=BELOW previous=%d",TimeToString(bar.time),breakout);
      extreme=breakout==-1 ? MathMin(extreme,bar.low) : bar.low;
      breakout=-1; return;
   }
   if(breakout==0) return;
   extreme=breakout==1 ? MathMax(extreme,bar.high) : MathMin(extreme,bar.low);
   if(!Inside(bar.close,rangeLow,rangeHigh)) return;
   bool buy=breakout==-1;
   double savedExtreme=extreme;
   breakout=0; extreme=0; // Consume once, including a locally rejected attempt.
   Execute(buy,savedExtreme,bar.time);
}
