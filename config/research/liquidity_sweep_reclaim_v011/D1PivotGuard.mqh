#ifndef LSR_D1_PIVOT_GUARD_MQH
#define LSR_D1_PIVOT_GUARD_MQH

struct TPivots
{
   double pp;
   double r1;
   double r2;
   double s1;
   double s2;
};

enum ENUM_D1_PIVOT_STATUS
{
   D1_PIVOT_OK=0,
   D1_RATES_COPY_FAILED,
   D1_INSUFFICIENT_BARS,
   D1_INVALID_BAR_OHLC,
   D1_PIVOT_NON_FINITE,
   D1_PIVOT_ZERO_OR_NON_POSITIVE,
   D1_PIVOT_ORDER_INVALID,
   D1_BAR_NOT_COMPLETED,
   D1_INVALID_DIGITS
};

struct SD1PivotSnapshot
{
   bool valid;
   ENUM_D1_PIVOT_STATUS status;
   datetime d1_bar_time;
   int last_error;
   int copied;
   TPivots levels;
};

string D1PivotStatusToString(const ENUM_D1_PIVOT_STATUS status)
{
   switch(status)
   {
      case D1_PIVOT_OK: return "D1_PIVOT_OK";
      case D1_RATES_COPY_FAILED: return "D1_RATES_COPY_FAILED";
      case D1_INSUFFICIENT_BARS: return "D1_INSUFFICIENT_BARS";
      case D1_INVALID_BAR_OHLC: return "D1_INVALID_BAR_OHLC";
      case D1_PIVOT_NON_FINITE: return "D1_PIVOT_NON_FINITE";
      case D1_PIVOT_ZERO_OR_NON_POSITIVE: return "D1_PIVOT_ZERO_OR_NON_POSITIVE";
      case D1_PIVOT_ORDER_INVALID: return "D1_PIVOT_ORDER_INVALID";
      case D1_BAR_NOT_COMPLETED: return "D1_BAR_NOT_COMPLETED";
      case D1_INVALID_DIGITS: return "D1_INVALID_DIGITS";
   }
   return "D1_PIVOT_UNKNOWN_STATUS";
}

bool D1ValidPositivePrice(const double value)
{
   return MathIsValidNumber(value) && value>0 && value<DBL_MAX*0.5;
}

// Pure calculation for explicit fixtures. No replacement high/low/midpoint levels.
bool CalculateD1ClassicPivots(const MqlRates &bar, const int digits,
                            SD1PivotSnapshot &snapshot)
{
   ZeroMemory(snapshot);
   snapshot.status=D1_INVALID_BAR_OHLC;
   snapshot.d1_bar_time=bar.time;
   if(bar.time<=0 || !D1ValidPositivePrice(bar.open) ||
      !D1ValidPositivePrice(bar.high) || !D1ValidPositivePrice(bar.low) ||
      !D1ValidPositivePrice(bar.close) || bar.high<bar.low ||
      bar.open<bar.low || bar.open>bar.high || bar.close<bar.low || bar.close>bar.high)
      return false;
   if(digits<0 || digits>8) { snapshot.status=D1_INVALID_DIGITS; return false; }
   // Match ancestor rounding order exactly: PP is normalized before R/S arithmetic.
   snapshot.levels.pp=NormalizeDouble((bar.high+bar.low+bar.close)/3.0,digits);
   snapshot.levels.r1=NormalizeDouble(2.0*snapshot.levels.pp-bar.low,digits);
   snapshot.levels.s1=NormalizeDouble(2.0*snapshot.levels.pp-bar.high,digits);
   snapshot.levels.r2=NormalizeDouble(snapshot.levels.pp+(bar.high-bar.low),digits);
   snapshot.levels.s2=NormalizeDouble(snapshot.levels.pp-(bar.high-bar.low),digits);
   double levels[5]={snapshot.levels.s2,snapshot.levels.s1,snapshot.levels.pp,
                     snapshot.levels.r1,snapshot.levels.r2};
   for(int i=0;i<5;i++)
   {
      if(!MathIsValidNumber(levels[i])) { snapshot.status=D1_PIVOT_NON_FINITE; return false; }
      if(!D1ValidPositivePrice(levels[i])) { snapshot.status=D1_PIVOT_ZERO_OR_NON_POSITIVE; return false; }
      // Equality is legitimate for flat bars or rounded levels.
      if(i>0 && levels[i]<levels[i-1]) { snapshot.status=D1_PIVOT_ORDER_INVALID; return false; }
   }
   snapshot.valid=true;
   snapshot.status=D1_PIVOT_OK;
   return true;
}

// This strategy always uses shift 1. Shift 0 is deliberately not configurable.
bool EvaluateD1PivotFailClosed(const string symbol, SD1PivotSnapshot &snapshot)
{
   ZeroMemory(snapshot);
   snapshot.status=D1_RATES_COPY_FAILED;
   MqlRates rates[];
   ArraySetAsSeries(rates,true);
   ResetLastError();
   int copied=CopyRates(symbol,PERIOD_D1,0,2,rates);
   int error=GetLastError();
   snapshot.copied=copied;
   snapshot.last_error=error;
   if(copied!=2 || error!=0)
   {
      snapshot.status=(copied<0 || error!=0) ? D1_RATES_COPY_FAILED : D1_INSUFFICIENT_BARS;
      return false;
   }
   snapshot.d1_bar_time=rates[1].time;
   if(rates[1].time<=0 || rates[0].time<=rates[1].time || rates[0].time>TimeCurrent())
   { snapshot.status=D1_BAR_NOT_COMPLETED; return false; }
   ResetLastError();
   long digits=0;
   if(!SymbolInfoInteger(symbol,SYMBOL_DIGITS,digits))
   { snapshot.status=D1_INVALID_DIGITS; snapshot.last_error=GetLastError(); return false; }
   bool ok=CalculateD1ClassicPivots(rates[1],(int)digits,snapshot);
   snapshot.copied=copied;
   return ok;
}

bool TryComputeDailyPivots(TPivots &levels, const string context)
{
   ZeroMemory(levels);
   SD1PivotSnapshot snapshot;
   if(!EvaluateD1PivotFailClosed(_Symbol,snapshot))
   {
      PrintFormat("LSR|FAIL_CLOSED|D1_PIVOT|context=%s|symbol=%s|status=%s|error=%d|copied=%d|d1=%I64d|pp=%.8f|r1=%.8f|r2=%.8f|s1=%.8f|s2=%.8f",
                  context,_Symbol,D1PivotStatusToString(snapshot.status),snapshot.last_error,
                  snapshot.copied,(long)snapshot.d1_bar_time,snapshot.levels.pp,
                  snapshot.levels.r1,snapshot.levels.r2,snapshot.levels.s1,snapshot.levels.s2);
      return false;
   }
   levels=snapshot.levels;
   return true;
}
#endif
