// Engineering fixture source only. Compile is not execution or a passing test.
#property strict
#property version "1.010"
#include "D1PivotGuard.mqh"

int failures=0;
void Require(const bool condition,const string name)
{
   Print("LSR|PIVOT_FIXTURE|",name,"|",condition ? "PASS" : "FAIL");
   if(!condition) failures++;
}

void OnStart()
{
   MqlRates bar;
   ZeroMemory(bar);
   bar.time=D'2025.01.01 00:00';
   bar.open=100; bar.high=110; bar.low=90; bar.close=100;
   SD1PivotSnapshot snapshot;
   Require(CalculateD1ClassicPivots(bar,2,snapshot) && snapshot.valid &&
           snapshot.levels.pp==100 && snapshot.levels.r1==110 &&
           snapshot.levels.r2==120 && snapshot.levels.s1==90 &&
           snapshot.levels.s2==80,"classic_five_levels");
   MqlRates changed=bar;
   changed.high=100; changed.low=100;
   Require(CalculateD1ClassicPivots(changed,2,snapshot) && snapshot.levels.s2==100,
           "flat_bar_equality_allowed");
   changed=bar; changed.close=111;
   Require(!CalculateD1ClassicPivots(changed,2,snapshot) && !snapshot.valid &&
           snapshot.status==D1_INVALID_BAR_OHLC,"close_outside_range");
   changed=bar; changed.open=89;
   Require(!CalculateD1ClassicPivots(changed,2,snapshot),"open_outside_range");
   changed=bar; changed.low=111;
   Require(!CalculateD1ClassicPivots(changed,2,snapshot),"inverted_high_low");
   changed=bar; changed.close=0;
   Require(!CalculateD1ClassicPivots(changed,2,snapshot),"zero_price");
   changed=bar; changed.time=0;
   Require(!CalculateD1ClassicPivots(changed,2,snapshot),"missing_bar_time");
   Require(!CalculateD1ClassicPivots(bar,-1,snapshot) &&
           snapshot.status==D1_INVALID_DIGITS,"invalid_digits");
   changed=bar; changed.open=2; changed.high=110; changed.low=1; changed.close=2;
   Require(!CalculateD1ClassicPivots(changed,2,snapshot) &&
           snapshot.status==D1_PIVOT_ZERO_OR_NON_POSITIVE,"negative_derived_support");
   changed=bar; changed.high=DBL_MAX;
   Require(!CalculateD1ClassicPivots(changed,2,snapshot),"absurd_price");
   PrintFormat("LSR|PIVOT_FIXTURE|failures=%d",failures);
   // CopyRates failure, partial history, completion timing, consumer refusal and
   // order submission must be exercised separately in an authorized runtime.
}
