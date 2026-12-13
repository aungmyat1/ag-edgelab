//+------------------------------------------------------------------+
//| PivotEmaRsiScalper_v1432_UtcGateResearch.mq5
//| Spec A research candidate v1.432 (CHART06 BTCUSD M5 candidate build)
//| Single behavioural change vs v1.431: explicit UTC entry-window gate.
//| The gate blocks FRESH signal evaluation and NEW entry submissions only.
//| Pending limits and open positions keep normal management, partial exits
//| and the cash runner trail ($8 start / $5 gap / $0.50 step) outside the
//| window, because management runs before the gate in OnTick().
//| Everything else is unchanged from v1.431: limit pricing, GTC lifespan,
//| 0.50% target risk, 12% max spread/SL, 50% partial at 1R, trail params.
//| Parent source SHA256: ca83353c0c6068470ca0263e02690fae850bc7dbc2191857874f9bc76c1a858b
//| UNPROVEN HYPOTHESIS. DEVELOPMENT only; not EDGE_VERIFIED. This build is
//| never attached to a live chart and never flips a terminal InpAutoEntry.
//+------------------------------------------------------------------+
#property copyright "Professional Scalping Workflow"
#property link      "https://www.mql5.com"
#property version   "1.487"

#include <Trade\Trade.mqh>
#include "P148_VolSpreadFilter.mqh"
// Tester-only M5 v1.432 UTC-ON research child, not an M15 v1.483 port.
input bool   InpUseVolSpreadFilter = true;
input double InpMinAtrPrice = 0.0;
input double InpMinRangeToAtr = 0.50;
input double InpMaxRangeToAtr = 2.50;
input double InpMaxSpreadToSlPct = 15.0;

// Weekday boundaries use broker server time; session gating remains a separate factor.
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


CTrade trade;

enum ENUM_EXECUTION_MODE
{
   EXEC_MARKET_ORDERS = 0, // Instant Market Execution
   EXEC_LIMIT_ORDERS  = 1  // Limit Orders at Level / Retrace
};

enum ENUM_SIGNAL_ENGINE
{
   ENGINE_SWEEP_REJECT = 0, // Sweep + Rejection Candle Only
   ENGINE_CONFLUENCE   = 1, // Pivot Confluence / RSI Divergence Only
   ENGINE_BOTH         = 2  // Sweep Rejection First, Then Confluence
};

//--- Inputs: Strategy, Pivots & Confluence
input group "=== Strategy, Pivots & Confluence ==="
input ENUM_TIMEFRAMES    InpTimeframe            = PERIOD_M5;    // Execution timeframe
input ENUM_SIGNAL_ENGINE InpSignalEngine         = ENGINE_BOTH;       // Signal engine selection
input bool               InpAutoEntry            = true;              // Enable automated signal entries
input ENUM_TIMEFRAMES    InpTrendTf              = PERIOD_H1;         // Higher-TF trend timeframe
input int                InpTrendEmaLen          = 50;                // Higher-TF trend EMA period
input bool               InpRequire1HTrend       = true;              // Require closed bar aligned with HTF EMA
input bool               InpRequirePivot         = true;              // Require price interaction near Pivot level
input bool               InpRequirePivotBias     = true;              // Require Pivot directional bias
input bool               InpDrawPivotLines       = true;              // Draw daily PP/R1/R2/S1/S2 lines on chart
input bool               InpRequireEmaAlign      = true;              // Require 21/55/100 EMA stack alignment
input bool               InpRequireRsiRange      = true;              // Require RSI within range
input double             InpRsiMinLong           = 35.0;              // RSI min for longs
input double             InpRsiMaxLong           = 70.0;              // RSI max for longs
input double             InpRsiMinShort          = 30.0;              // RSI min for shorts
input double             InpRsiMaxShort          = 65.0;              // RSI max for shorts
input bool               InpRequireRsiDiv        = false;             // Require RSI swing divergence in Confluence mode
input int                InpEmaFast              = 21;                // Fast EMA period
input int                InpEmaMid               = 55;                // Medium EMA period
input int                InpEmaSlow              = 100;               // Slow EMA period
input int                InpRsiPeriod            = 14;                // RSI period
input int                InpSwingLookback        = 14;                // Bars back to scan swing pivots
input int                InpMinSwingBars         = 3;                 // Min bar separation for swing points
input double             InpMinSwingAtrMult      = 0.5;               // Min swing prominence in ATR multiples
input double             InpPivotTolPoints       = 150.0;             // Fallback pivot tolerance (points)
input double             InpPivotTolAtrMult      = 0.5;               // Pivot zone tolerance in M5 ATR multiples
input double             InpMinDailyRangeAtrMult = 0.60;              // Daily dead-zone gate: (PrevH-PrevL) >= mult * D1 ATR
input bool               InpLogDailyGate         = true;              // Log daily range vs. D1 ATR ratio once per day
input double             InpMinRoomToPivotRR     = 1.20;              // Min reward-to-risk distance to next opposing pivot
input double             InpSlBufferPoints       = 30.0;              // Extra SL buffer beyond swing/sweep extreme (points)
input double             InpMinRR                = 1.50;              // Minimum initial R:R for TP selection
input double             InpMinWickToBodyRatio   = 2.0;               // Min wick-to-body ratio for sweep rejection candle

//--- Inputs: Execution & Limit Orders
input group "=== Execution & Limit Orders ==="
input ENUM_EXECUTION_MODE InpExecutionMode     = EXEC_LIMIT_ORDERS; // Order Execution Mode
input double              InpCancelLimitAtRR     = 1.0;               // Auto-cancel unfilled limit if price moves X R away
input double              InpLimitRetracePct     = 0.50;              // Limit retrace factor when fallback price used
input int                 InpMaxSignalRetries    = 3;                 // Max retries per bar on transient spread/margin reject

//--- Inputs: Risk & Capital Protection
input group "=== Risk & Capital Protection ==="
input double             InpRiskPct              = 0.50;              // Fractional equity risk per trade (%)
input double             InpMaxSpreadToSL        = 12.0;              // Max spread as % of initial SL distance
input bool               InpCheckMargin          = true;              // Pre-trade margin requirement check
input ulong              InpMagicAuto            = 20261266;          // Magic number for automated trades
input ulong              InpMagicManual          = 20261207;          // Magic number for manual chart button trades
input bool               InpManageManualTrades   = true;              // Manage manual button trades
input bool               InpManageMagicZero      = false;             // Manage discretionary manual trades (Magic=0)
input int                InpSlippagePoints       = 10;                // Max slippage in points

//--- Inputs: Trade Management (BE1R_Partial2R)
input group "=== Trade Management (BE1R_Partial1R_RunnerTrail) ==="
input double             InpFallbackRiskCash     = 5.00;              // Initial SL target in account currency if SL is 0 ($)
input double             InpBeTriggerRR          = 1.00;              // R multiple to move SL to breakeven + buffer
input double             InpBeBufferCash         = 1.50;              // Profit buffer above/below entry at +1R ($)
input double             InpPartialTriggerRR     = 1.00;              // R multiple to trigger partial close (1.0 default)
input double             InpPartialClosePct      = 50.0;              // % of current volume closed at partial milestone
input bool               InpEnableRunnerTrail    = true;             // Enable cash runner trail after BE & partial (v1.431 default on)
input double             InpTrailStartCash       = 8.00;              // Floating profit ($) required to start runner trailing
input double             InpTrailGapCash         = 5.00;              // Cash gap kept behind executable price while trailing ($)
input double             InpTrailStepCash        = 0.50;              // Min cash improvement ($) required to ratchet SL
input int                InpAtrPeriod            = 14;                // ATR period for volatility helpers
input double             InpMaxTpRR              = 3.00;              // Fallback TP R:R if no pivot target qualifies

//--- Inputs: Spec A research - UTC entry window (v1.432 candidate only)
input group "=== Spec A Research: UTC Entry Window ==="
input bool               InpUtcGateEnable        = true;              // Enable UTC entry-window gate (Spec A)
input int                InpUtcWindowStartHour   = 13;                // Window start hour in UTC (inclusive, 0..23)
input int                InpUtcWindowEndHour     = 17;                // Window end hour in UTC (exclusive, 0..23)
input int                InpBrokerUtcOffsetHours = 2;                 // Broker server standard offset from UTC (hours)
input bool               InpBrokerDstAuto        = true;              // Apply EU DST rule (+1h) to server offset
input bool               InpLogUtcGate           = true;              // Log UTC gate mapping and blocked-bar count

//--- Global Handles & State
int      g_hTrendEma    = INVALID_HANDLE;
int      g_hEmaFast     = INVALID_HANDLE;
int      g_hEmaMid      = INVALID_HANDLE;
int      g_hEmaSlow     = INVALID_HANDLE;
int      g_hRsi         = INVALID_HANDLE;
int      g_hAtr         = INVALID_HANDLE;
int      g_hDailyAtr    = INVALID_HANDLE;

datetime g_lastBarTime    = 0;
datetime g_attemptBarTime = 0;
int      g_barRetriesUsed = 0;
datetime g_pivotDayTime   = 0;
datetime g_deadZoneLogged = 0;
bool     g_dailyRangeOk   = true;
bool     g_autoEnabled    = false;

//--- Spec A research: UTC gate telemetry (v1.432, logging only)
datetime g_utcLastBlockedBar = 0;
int      g_utcBlockedBars    = 0;

struct TPivots
{
   double pp;
   double r1;
   double r2;
   double r3;
   double s1;
   double s2;
   double s3;
};

TPivots g_pivots;

struct TTradeMeta
{
   ulong  ticket;
   ulong  magic;
   double entryPrice;
   double initialSL;
   double initialRisk;
   bool   partialDone;
   bool   beDone;
};

TTradeMeta g_meta[];

#define BTN_AUTO   "Scalper_Btn_Auto"
#define BTN_BUY    "Scalper_Btn_Buy"
#define BTN_SELL   "Scalper_Btn_Sell"
#define PIV_PREFIX "Scalper_Piv_"

//+------------------------------------------------------------------+
//| Helper: Current server hour                                      |
//+------------------------------------------------------------------+
int GetServerHour()
{
   MqlDateTime dt;
   TimeToStruct(TimeCurrent(), dt);
   return dt.hour;
}

//+------------------------------------------------------------------+
//| Spec A research: server-time <-> UTC mapping (v1.432)            |
//| VT Markets MT5 server runs EET/EEST: UTC+2 winter, UTC+3 summer. |
//| DST follows the EU rule: last Sunday of March and last Sunday of |
//| October, 01:00 UTC. The standard offset is an explicit input so  |
//| every historical bar stamp maps deterministically to UTC.        |
//+------------------------------------------------------------------+
int LastSundayOfMonth(const int year, const int month)
{
   static const int daysInMonth[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
   int dim = daysInMonth[month - 1];
   bool isLeap = ((year % 4 == 0 && year % 100 != 0) || (year % 400 == 0));
   if(month == 2 && isLeap) dim = 29;

   MqlDateTime probe;
   probe.year = year; probe.mon = month; probe.day = dim;
   probe.hour = 0;    probe.min = 0;     probe.sec = 0;
   probe.day_of_week = 0; probe.day_of_year = 0;

   MqlDateTime last;
   TimeToStruct(StructToTime(probe), last);
   return dim - (int)last.day_of_week;   // day_of_week: 0 = Sunday
}

//--- TRUE when the EU DST period is active for the given UTC instant.
bool IsEuDstInEffect(const datetime utcTime)
{
   MqlDateTime d;
   TimeToStruct(utcTime, d);

   MqlDateTime dstart;
   dstart.year = d.year; dstart.mon = 3;  dstart.day = LastSundayOfMonth(d.year, 3);
   dstart.hour = 1;      dstart.min = 0;  dstart.sec = 0;
   dstart.day_of_week = 0; dstart.day_of_year = 0;

   MqlDateTime dend;
   dend.year = d.year; dend.mon = 10; dend.day = LastSundayOfMonth(d.year, 10);
   dend.hour = 1;      dend.min = 0;  dend.sec = 0;
   dend.day_of_week = 0; dend.day_of_year = 0;

   datetime dstStart = StructToTime(dstart);
   datetime dstEnd   = StructToTime(dend);
   return (utcTime >= dstStart && utcTime < dstEnd);
}

//--- Offset actually applied for a given broker server timestamp.
int EffectiveServerOffsetHours(const datetime serverTime)
{
   int offset = InpBrokerUtcOffsetHours;
   if(InpBrokerDstAuto)
   {
      // Remove the standard offset before testing DST. The +/-1h ambiguity
      // only exists inside the two 01:00 UTC switch hours, which never
      // overlap a 13:00-17:00 UTC entry window.
      datetime approxUtc = serverTime - (datetime)(offset * 3600);
      if(IsEuDstInEffect(approxUtc)) offset += 1;
   }
   return offset;
}

//--- Broker server time -> UTC using the explicit offset above.
datetime ServerTimeToUtc(const datetime serverTime)
{
   return serverTime - (datetime)(EffectiveServerOffsetHours(serverTime) * 3600);
}

//--- Spec A gate: TRUE when a fresh entry may be evaluated / submitted.
//--- closedBarTime is the MQL5 bar open stamp of the last closed bar (#1).
//--- Start hour inclusive, end hour exclusive. Evaluated in UTC.
bool IsUtcEntryWindowOpen(const datetime closedBarTime)
{
   if(!InpUtcGateEnable) return true;

   int startHour = InpUtcWindowStartHour % 24;
   int endHour   = InpUtcWindowEndHour   % 24;
   if(startHour < 0) startHour += 24;
   if(endHour   < 0) endHour   += 24;
   if(startHour == endHour) return true;   // full-day window

   MqlDateTime utc;
   TimeToStruct(ServerTimeToUtc(closedBarTime), utc);
   int h = utc.hour;

   if(startHour < endHour) return (h >= startHour && h < endHour);
   return (h >= startHour || h < endHour); // window crosses midnight
}

//+------------------------------------------------------------------+
//| Helper: Cash-to-Price conversion for given lot volume            |
//+------------------------------------------------------------------+
double CashToPriceDelta(double cashAmount, double lots)
{
   if(cashAmount <= 0.0 || lots <= 0.0) return 0.0;
   double tickSize  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tickValue <= 0.0) tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   if(tickSize <= 0.0 || tickValue <= 0.0) return 0.0;

   double ticks = cashAmount / (lots * tickValue);
   return ticks * tickSize;
}

//+------------------------------------------------------------------+
//| Helper: Normalize lot volume to broker step & bounds             |
//+------------------------------------------------------------------+
double NormalizeVolume(double lots)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double minV = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxV = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);

   if(step <= 0.0) return 0.0;

   int volDigits = (int)MathMax(-MathFloor(MathLog10(step)), 0);
   double normalized = MathFloor((lots / step) + 1e-9) * step;
   if(normalized < minV) return 0.0;
   if(normalized > maxV) normalized = maxV;
   return NormalizeDouble(normalized, volDigits);
}

//+------------------------------------------------------------------+
//| Helper: Check if a new bar opened on target timeframe            |
//+------------------------------------------------------------------+
bool IsNewBar()
{
   datetime t[];
   ArraySetAsSeries(t, true);
   if(CopyTime(_Symbol, InpTimeframe, 0, 1, t) < 1) return false;
   if(t[0] != g_lastBarTime)
   {
      g_lastBarTime = t[0];
      return true;
   }
   return false;
}

//+------------------------------------------------------------------+
//| Helper: Draw or update horizontal pivot line                     |
//+------------------------------------------------------------------+
void UpsertPivotLine(const string name, double price, color clr, ENUM_LINE_STYLE style)
{
   if(price <= 0.0)
   {
      if(ObjectFind(0, name) >= 0) ObjectDelete(0, name);
      return;
   }
   if(ObjectFind(0, name) < 0)
      ObjectCreate(0, name, OBJ_HLINE, 0, 0, price);
   else
      ObjectMove(0, name, 0, 0, price);

   ObjectSetInteger(0, name, OBJPROP_COLOR, clr);
   ObjectSetInteger(0, name, OBJPROP_STYLE, style);
   ObjectSetInteger(0, name, OBJPROP_WIDTH, 1);
   ObjectSetInteger(0, name, OBJPROP_BACK, true);
   ObjectSetInteger(0, name, OBJPROP_SELECTABLE, false);
}

void DrawPivotLevels()
{
   if(!InpDrawPivotLines || MQLInfoInteger(MQL_TESTER)) return;

   UpsertPivotLine(PIV_PREFIX + "PP", g_pivots.pp, clrGold,      STYLE_SOLID);
   UpsertPivotLine(PIV_PREFIX + "R1", g_pivots.r1, clrLimeGreen, STYLE_DASH);
   UpsertPivotLine(PIV_PREFIX + "R2", g_pivots.r2, clrGreen,     STYLE_DOT);
   UpsertPivotLine(PIV_PREFIX + "R3", g_pivots.r3, clrSeaGreen,  STYLE_DOT);
   UpsertPivotLine(PIV_PREFIX + "S1", g_pivots.s1, clrTomato,    STYLE_DASH);
   UpsertPivotLine(PIV_PREFIX + "S2", g_pivots.s2, clrFireBrick, STYLE_DOT);
   UpsertPivotLine(PIV_PREFIX + "S3", g_pivots.s3, clrMaroon,    STYLE_DOT);
   ChartRedraw(0);
}

void DeletePivotLines()
{
   ObjectsDeleteAll(0, PIV_PREFIX);
}

//+------------------------------------------------------------------+
//| Stage 1: Compute Daily Pivots & Dead-Zone Gate Once Per D1 Bar    |
//+------------------------------------------------------------------+
bool UpdateDailyPivotsIfNeeded()
{
   datetime d1Time[];
   MqlRates d1[];
   ArraySetAsSeries(d1Time, true);
   ArraySetAsSeries(d1, true);

   if(CopyTime(_Symbol, PERIOD_D1, 0, 1, d1Time) < 1) return false;
   if(CopyRates(_Symbol, PERIOD_D1, 1, 1, d1) < 1)     return false;

   if(d1Time[0] != g_pivotDayTime)
   {
      g_pivotDayTime = d1Time[0];

      double h = d1[0].high;
      double l = d1[0].low;
      double c = d1[0].close;

      g_pivots.pp = NormalizeDouble((h + l + c) / 3.0, _Digits);
      g_pivots.r1 = NormalizeDouble((2.0 * g_pivots.pp) - l, _Digits);
      g_pivots.s1 = NormalizeDouble((2.0 * g_pivots.pp) - h, _Digits);
      g_pivots.r2 = NormalizeDouble(g_pivots.pp + (h - l), _Digits);
      g_pivots.s2 = NormalizeDouble(g_pivots.pp - (h - l), _Digits);
      g_pivots.r3 = NormalizeDouble(h + 2.0 * (g_pivots.pp - l), _Digits);
      g_pivots.s3 = NormalizeDouble(l - 2.0 * (h - g_pivots.pp), _Digits);

      double d1AtrBuf[];
      ArraySetAsSeries(d1AtrBuf, true);
      g_dailyRangeOk = true;
      if(g_hDailyAtr != INVALID_HANDLE && CopyBuffer(g_hDailyAtr, 0, 1, 1, d1AtrBuf) == 1 && d1AtrBuf[0] > 0.0)
      {
         double prevRange = h - l;
         double minRange  = InpMinDailyRangeAtrMult * d1AtrBuf[0];
         double ratio     = prevRange / d1AtrBuf[0];
         g_dailyRangeOk   = (prevRange >= minRange);

         if(InpLogDailyGate && g_deadZoneLogged != d1Time[0])
         {
            g_deadZoneLogged = d1Time[0];
            PrintFormat("DailyGate [srvHour=%02d]: PrevRange=%.2f, D1_ATR=%.2f, Ratio=%.2f (Min=%.2f, Pass=%s)",
                        GetServerHour(), prevRange, d1AtrBuf[0], ratio, InpMinDailyRangeAtrMult,
                        g_dailyRangeOk ? "YES" : "NO");
         }
      }

      DrawPivotLevels();
   }

   return (g_pivots.pp > 0.0);
}

//+------------------------------------------------------------------+
//| Pivot Bias Gate (Closed Bar 1)                                   |
//+------------------------------------------------------------------+
bool PassesPivotBias(bool isLong, const MqlRates &bar1)
{
   if(!InpRequirePivotBias) return true;
   if(g_pivots.pp <= 0.0)   return false;

   if(isLong)
   {
      bool abovePP  = (bar1.close > g_pivots.pp);
      bool bounceS1 = (g_pivots.s1 > 0.0 && bar1.low <= g_pivots.s1 && bar1.close > g_pivots.s1);
      bool bounceS2 = (g_pivots.s2 > 0.0 && bar1.low <= g_pivots.s2 && bar1.close > g_pivots.s2);
      return (abovePP || bounceS1 || bounceS2);
   }
   else
   {
      bool belowPP  = (bar1.close < g_pivots.pp);
      bool rejectR1 = (g_pivots.r1 > 0.0 && bar1.high >= g_pivots.r1 && bar1.close < g_pivots.r1);
      bool rejectR2 = (g_pivots.r2 > 0.0 && bar1.high >= g_pivots.r2 && bar1.close < g_pivots.r2);
      return (belowPP || rejectR1 || rejectR2);
   }
}

//+------------------------------------------------------------------+
//| Room-to-Move Filter: Check distance to next opposing pivot       |
//+------------------------------------------------------------------+
bool HasRoomToNextPivot(bool isLong, double entryPrice, double slPrice)
{
   double risk = MathAbs(entryPrice - slPrice);
   if(risk <= _Point) return false;

   double lvls[7] = {
      g_pivots.s3, g_pivots.s2, g_pivots.s1,
      g_pivots.pp,
      g_pivots.r1, g_pivots.r2, g_pivots.r3
   };

   double nearestOpposing = 0.0;
   double minDist       = DBL_MAX;

   for(int i = 0; i < 7; i++)
   {
      double lvl = lvls[i];
      if(lvl <= 0.0) continue;

      if(isLong && lvl > entryPrice + (5.0 * _Point))
      {
         double dist = lvl - entryPrice;
         if(dist < minDist)
         {
            minDist = dist;
            nearestOpposing = lvl;
         }
      }
      else if(!isLong && lvl < entryPrice - (5.0 * _Point))
      {
         double dist = entryPrice - lvl;
         if(dist < minDist)
         {
            minDist = dist;
            nearestOpposing = lvl;
         }
      }
   }

   if(nearestOpposing <= 0.0) return true;
   return ((minDist / risk) >= InpMinRoomToPivotRR);
}

//+------------------------------------------------------------------+
//| Rule 1 Filter: Higher-TF Trend EMA                               |
//+------------------------------------------------------------------+
bool Passes1HTrend(bool isLong)
{
   if(!InpRequire1HTrend) return true;
   if(g_hTrendEma == INVALID_HANDLE) return true;

   MqlRates h1[];
   double emaH1[];
   ArraySetAsSeries(h1, true);
   ArraySetAsSeries(emaH1, true);

   if(CopyRates(_Symbol, InpTrendTf, 1, 1, h1) < 1) return false;
   if(CopyBuffer(g_hTrendEma, 0, 1, 1, emaH1) < 1)   return false;

   return isLong ? (h1[0].close > emaH1[0]) : (h1[0].close < emaH1[0]);
}

//+------------------------------------------------------------------+
//| Rule 2 Helper: Pivot Level Interaction                           |
//+------------------------------------------------------------------+
double GetInteractedPivot(double lowPrice, double highPrice, double closePrice, double atrVal)
{
   double tol = (atrVal > 0.0 && InpPivotTolAtrMult > 0.0)
                ? (InpPivotTolAtrMult * atrVal)
                : (InpPivotTolPoints * _Point);

   double lvls[7] = {
      g_pivots.s3, g_pivots.s2, g_pivots.s1,
      g_pivots.pp,
      g_pivots.r1, g_pivots.r2, g_pivots.r3
   };

   for(int i = 0; i < 7; i++)
   {
      double lvl = lvls[i];
      if(lvl <= 0.0) continue;
      if(MathAbs(lowPrice - lvl) <= tol || MathAbs(highPrice - lvl) <= tol ||
         MathAbs(closePrice - lvl) <= tol || (lowPrice <= lvl && highPrice >= lvl))
         return lvl;
   }
   return 0.0;
}

//+------------------------------------------------------------------+
//| Rule 3 Filter: 21/55/100 EMA Alignment & RSI Range               |
//+------------------------------------------------------------------+
bool PassesEmaAlignment(bool isLong, double ema21, double ema55, double ema100)
{
   if(!InpRequireEmaAlign) return true;
   return isLong ? (ema21 > ema55 && ema55 > ema100)
                 : (ema21 < ema55 && ema55 < ema100);
}

bool PassesRsiRange(bool isLong, double rsiVal)
{
   if(!InpRequireRsiRange) return true;
   return isLong ? (rsiVal >= InpRsiMinLong && rsiVal <= InpRsiMaxLong)
                 : (rsiVal >= InpRsiMinShort && rsiVal <= InpRsiMaxShort);
}

//+------------------------------------------------------------------+
//| Helper: Scale-Free Sweep Rejection Candle Check (BTCUSD-safe)    |
//+------------------------------------------------------------------+
bool IsSweepRejectionCandle(bool isLong, const MqlRates &rates[], double sweptLevel, double atrVal)
{
   double open1  = rates[1].open;
   double close1 = rates[1].close;
   double high1  = rates[1].high;
   double low1   = rates[1].low;

   double body = MathAbs(close1 - open1);
   if(body < _Point) body = _Point;

   double maxOppositeDrift = (atrVal > 0.0) ? (0.25 * atrVal) : (100.0 * _Point);

   if(isLong)
   {
      bool sweptAndReclaimed = (low1 < sweptLevel) && (close1 > sweptLevel);
      double lowerWick = MathMin(open1, close1) - low1;
      bool validTail = (lowerWick >= body * InpMinWickToBodyRatio);
      bool nonBearishBody = (close1 >= open1) || ((open1 - close1) <= maxOppositeDrift);
      return (sweptAndReclaimed && validTail && nonBearishBody);
   }
   else
   {
      bool sweptAndReclaimed = (high1 > sweptLevel) && (close1 < sweptLevel);
      double upperWick = high1 - MathMax(open1, close1);
      bool validWick = (upperWick >= body * InpMinWickToBodyRatio);
      bool nonBullishBody = (close1 <= open1) || ((close1 - open1) <= maxOppositeDrift);
      return (sweptAndReclaimed && validWick && nonBullishBody);
   }
}

//+------------------------------------------------------------------+
//| Helper: Select Logical TP from Pivot Ladder or R:R Fallback      |
//+------------------------------------------------------------------+
double ComputeTakeProfit(bool isLong, double entryPrice, double slPrice)
{
   double risk = MathAbs(entryPrice - slPrice);
   if(risk <= _Point) return 0.0;

   double fallbackTP = isLong ? (entryPrice + risk * InpMaxTpRR)
                              : (entryPrice - risk * InpMaxTpRR);

   double candidates[7] = {
      g_pivots.s3, g_pivots.s2, g_pivots.s1,
      g_pivots.pp,
      g_pivots.r1, g_pivots.r2, g_pivots.r3
   };

   double bestTP   = fallbackTP;
   double bestDist = DBL_MAX;

   for(int i = 0; i < 7; i++)
   {
      double lvl = candidates[i];
      if(lvl <= 0.0) continue;

      if(isLong && lvl > entryPrice)
      {
         double reward = lvl - entryPrice;
         if((reward / risk) >= InpMinRR && reward < bestDist)
         {
            bestDist = reward;
            bestTP   = lvl;
         }
      }
      else if(!isLong && lvl < entryPrice)
      {
         double reward = entryPrice - lvl;
         if((reward / risk) >= InpMinRR && reward < bestDist)
         {
            bestDist = reward;
            bestTP   = lvl;
         }
      }
   }

   return NormalizeDouble(bestTP, _Digits);
}

//+------------------------------------------------------------------+
//| Signal Engine 1: Sweep + Rejection Candle at Pivot               |
//+------------------------------------------------------------------+
int CheckSweepConfirmationSignal(bool &outIsLong, double &outSL, double &outTP, double &outLevel)
{
   outIsLong = false;
   outSL     = 0.0;
   outTP     = 0.0;
   outLevel  = 0.0;

   MqlRates rates[];
   double ema21[], ema55[], ema100[], rsi[], atr[];
   ArraySetAsSeries(rates, true);
   ArraySetAsSeries(ema21, true);
   ArraySetAsSeries(ema55, true);
   ArraySetAsSeries(ema100, true);
   ArraySetAsSeries(rsi, true);
   ArraySetAsSeries(atr, true);

   int need = InpSwingLookback + 4;
   if(CopyRates(_Symbol, InpTimeframe, 0, need, rates) < need)  return 0;
   if(CopyBuffer(g_hEmaFast, 0, 0, need, ema21) < need)          return 0;
   if(CopyBuffer(g_hEmaMid,  0, 0, need, ema55) < need)          return 0;
   if(CopyBuffer(g_hEmaSlow, 0, 0, need, ema100) < need)         return 0;
   if(CopyBuffer(g_hRsi,     0, 0, need, rsi) < need)            return 0;
   if(CopyBuffer(g_hAtr,     0, 0, need, atr) < need)            return 0;

   double pivotLevels[7] = {
      g_pivots.s3, g_pivots.s2, g_pivots.s1,
      g_pivots.pp,
      g_pivots.r1, g_pivots.r2, g_pivots.r3
   };

   if(Passes1HTrend(true) && PassesPivotBias(true, rates[1]) &&
      PassesEmaAlignment(true, ema21[1], ema55[1], ema100[1]) && PassesRsiRange(true, rsi[1]))
   {
      for(int i = 0; i < 7; i++)
      {
         double lvl = pivotLevels[i];
         if(lvl <= 0.0) continue;

         if(IsSweepRejectionCandle(true, rates, lvl, atr[1]))
         {
            double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
            double sl  = rates[1].low - (InpSlBufferPoints * _Point);
            if(!HasRoomToNextPivot(true, ask, sl)) continue;

            outIsLong = true;
            outLevel  = lvl;
            outSL     = sl;
            outTP     = ComputeTakeProfit(true, ask, outSL);
            return 1;
         }
      }
   }

   if(Passes1HTrend(false) && PassesPivotBias(false, rates[1]) &&
      PassesEmaAlignment(false, ema21[1], ema55[1], ema100[1]) && PassesRsiRange(false, rsi[1]))
   {
      for(int i = 0; i < 7; i++)
      {
         double lvl = pivotLevels[i];
         if(lvl <= 0.0) continue;

         if(IsSweepRejectionCandle(false, rates, lvl, atr[1]))
         {
            double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
            double sl  = rates[1].high + (InpSlBufferPoints * _Point);
            if(!HasRoomToNextPivot(false, bid, sl)) continue;

            outIsLong = false;
            outLevel  = lvl;
            outSL     = sl;
            outTP     = ComputeTakeProfit(false, bid, outSL);
            return -1;
         }
      }
   }

   return 0;
}

//+------------------------------------------------------------------+
//| Signal Engine 2: Pivot Confluence + EMA + RSI / Divergence       |
//+------------------------------------------------------------------+
int CheckConfluenceSignal(bool &outIsLong, double &outSL, double &outTP, double &outLevel)
{
   outIsLong = false;
   outSL     = 0.0;
   outTP     = 0.0;
   outLevel  = 0.0;

   MqlRates rates[];
   ArraySetAsSeries(rates, true);
   int neededBars = InpSwingLookback + 5;
   if(CopyRates(_Symbol, InpTimeframe, 0, neededBars, rates) < neededBars)
      return 0;

   double ema21[], ema55[], ema100[], rsi[], atr[];
   ArraySetAsSeries(ema21, true);
   ArraySetAsSeries(ema55, true);
   ArraySetAsSeries(ema100, true);
   ArraySetAsSeries(rsi, true);
   ArraySetAsSeries(atr, true);

   if(CopyBuffer(g_hEmaFast, 0, 0, neededBars, ema21)  < neededBars) return 0;
   if(CopyBuffer(g_hEmaMid,  0, 0, neededBars, ema55)  < neededBars) return 0;
   if(CopyBuffer(g_hEmaSlow, 0, 0, neededBars, ema100) < neededBars) return 0;
   if(CopyBuffer(g_hRsi,     0, 0, neededBars, rsi)    < neededBars) return 0;
   if(CopyBuffer(g_hAtr,     0, 0, neededBars, atr)    < neededBars) return 0;

   double atrVal = atr[1];

   if(Passes1HTrend(true) && PassesPivotBias(true, rates[1]) &&
      PassesEmaAlignment(true, ema21[1], ema55[1], ema100[1]) && PassesRsiRange(true, rsi[1]))
   {
      double interactedPivot = GetInteractedPivot(rates[1].low, rates[1].high, rates[1].close, atrVal);
      if(!InpRequirePivot || interactedPivot > 0.0)
      {
         double keyLvl = (interactedPivot > 0.0) ? interactedPivot : rates[1].low;
         bool confirmed = false;

         if(InpRequireRsiDiv)
         {
            bool bullClose = (rates[1].close > rates[1].open) && (rates[1].close >= ema21[1] || rates[1].close > keyLvl);
            if(bullClose)
            {
               for(int k = InpMinSwingBars; k <= InpSwingLookback; k++)
               {
                  bool isSwingLow = (rates[k].low < rates[k - 1].low) && (rates[k].low <= rates[k + 1].low);
                  if(!isSwingLow) continue;

                  double swingDepth = MathMax(rates[k - 1].high, rates[k + 1].high) - rates[k].low;
                  if(atrVal > 0.0 && swingDepth < (InpMinSwingAtrMult * atrVal)) continue;

                  if(rates[1].low < rates[k].low && rsi[1] > rsi[k])
                  {
                     confirmed = true;
                     keyLvl    = rates[k].low;
                     break;
                  }
               }
            }
         }
         else
         {
            bool bullBar = (rates[1].close > rates[1].open);
            double lowerWick = MathMin(rates[1].open, rates[1].close) - rates[1].low;
            double barRange = rates[1].high - rates[1].low;
            bool rejectionWick = (barRange > _Point) && (lowerWick / barRange >= 0.25);
            bool closeAboveLvl = (rates[1].close >= keyLvl);

            if(bullBar && (rejectionWick || closeAboveLvl || rates[1].close >= ema21[1]))
               confirmed = true;
         }

         if(confirmed)
         {
            double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
            double sl  = rates[1].low - (InpSlBufferPoints * _Point);
            if(HasRoomToNextPivot(true, ask, sl))
            {
               outIsLong = true;
               outLevel  = keyLvl;
               outSL     = sl;
               outTP     = ComputeTakeProfit(true, ask, outSL);
               return 1;
            }
         }
      }
   }

   if(Passes1HTrend(false) && PassesPivotBias(false, rates[1]) &&
      PassesEmaAlignment(false, ema21[1], ema55[1], ema100[1]) && PassesRsiRange(false, rsi[1]))
   {
      double interactedPivot = GetInteractedPivot(rates[1].low, rates[1].high, rates[1].close, atrVal);
      if(!InpRequirePivot || interactedPivot > 0.0)
      {
         double keyLvl = (interactedPivot > 0.0) ? interactedPivot : rates[1].high;
         bool confirmed = false;

         if(InpRequireRsiDiv)
         {
            bool bearClose = (rates[1].close < rates[1].open) && (rates[1].close <= ema21[1] || rates[1].close < keyLvl);
            if(bearClose)
            {
               for(int k = InpMinSwingBars; k <= InpSwingLookback; k++)
               {
                  bool isSwingHigh = (rates[k].high > rates[k - 1].high) && (rates[k].high >= rates[k + 1].high);
                  if(!isSwingHigh) continue;

                  double swingHeight = rates[k].high - MathMin(rates[k - 1].low, rates[k + 1].low);
                  if(atrVal > 0.0 && swingHeight < (InpMinSwingAtrMult * atrVal)) continue;

                  if(rates[1].high > rates[k].high && rsi[1] < rsi[k])
                  {
                     confirmed = true;
                     keyLvl    = rates[k].high;
                     break;
                  }
               }
            }
         }
         else
         {
            bool bearBar = (rates[1].close < rates[1].open);
            double upperWick = rates[1].high - MathMax(rates[1].open, rates[1].close);
            double barRange = rates[1].high - rates[1].low;
            bool rejectionWick = (barRange > _Point) && (upperWick / barRange >= 0.25);
            bool closeBelowLvl = (rates[1].close <= keyLvl);

            if(bearBar && (rejectionWick || closeBelowLvl || rates[1].close <= ema21[1]))
               confirmed = true;
         }

         if(confirmed)
         {
            double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
            double sl  = rates[1].high + (InpSlBufferPoints * _Point);
            if(HasRoomToNextPivot(false, bid, sl))
            {
               outIsLong = false;
               outLevel  = keyLvl;
               outSL     = sl;
               outTP     = ComputeTakeProfit(false, bid, outSL);
               return -1;
            }
         }
      }
   }

   return 0;
}

//+------------------------------------------------------------------+
//| Risk Gate: Broker stops, Spread-to-SL cap, Margin & Lot sizing   |
//+------------------------------------------------------------------+
bool EvaluateRiskAndSize(bool isLong, double entryPrice, double slPrice, double &outLots, bool &outRetryable)
{
   outLots = 0.0;
   outRetryable = false;

   double slDist = MathAbs(entryPrice - slPrice);
   if(slDist <= _Point)
   {
      PrintFormat("Rejected [srvHour=%02d, retryable=no]: Invalid SL distance.", GetServerHour());
      return false;
   }

   long stopsLevel  = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   long freezeLevel = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL);
   double minAllowedDist = MathMax((stopsLevel > 0 ? stopsLevel * _Point : _Point),
                                   (freezeLevel > 0 ? freezeLevel * _Point : _Point));

   if(slDist < minAllowedDist)
   {
      PrintFormat("Rejected [srvHour=%02d, retryable=no]: SL distance (%.5f) < min broker stop distance (%.5f).",
                  GetServerHour(), slDist, minAllowedDist);
      return false;
   }

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double spread = MathMax(ask - bid, 0.0);

   double spreadPctOfSL = (spread / slDist) * 100.0;
   if(spreadPctOfSL > InpMaxSpreadToSL)
   {
      outRetryable = true;
      PrintFormat("Rejected [srvHour=%02d, retryable=yes]: Spread %.5f is %.1f%% of SL (Max: %.1f%%).",
                  GetServerHour(), spread, spreadPctOfSL, InpMaxSpreadToSL);
      return false;
   }

   double tickSize  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tickValue <= 0.0) tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);

   if(tickSize <= 0.0 || tickValue <= 0.0 || equity <= 0.0)
   {
      outRetryable = true;
      PrintFormat("Rejected [srvHour=%02d, retryable=yes]: Account/symbol metrics unavailable.", GetServerHour());
      return false;
   }

   double riskMoney = equity * (InpRiskPct / 100.0);
   double slTicks   = slDist / tickSize;
   double rawLots   = riskMoney / (slTicks * tickValue);
   outLots          = NormalizeVolume(rawLots);

   if(outLots <= 0.0)
   {
      PrintFormat("Rejected [srvHour=%02d, retryable=no]: Calculated volume (%.4f) below broker minimum.",
                  GetServerHour(), rawLots);
      return false;
   }

   if(InpCheckMargin)
   {
      ENUM_ORDER_TYPE orderType = isLong ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
      double marginRequired = 0.0;
      if(OrderCalcMargin(orderType, _Symbol, outLots, entryPrice, marginRequired))
      {
         double freeMargin = AccountInfoDouble(ACCOUNT_MARGIN_FREE);
         if(marginRequired > freeMargin)
         {
            outRetryable = true;
            PrintFormat("Rejected [srvHour=%02d, retryable=yes]: Insufficient margin. Req: %.2f, Free: %.2f %s",
                        GetServerHour(), marginRequired, freeMargin, AccountInfoString(ACCOUNT_CURRENCY));
            return false;
         }
      }
   }

   return true;
}

//+------------------------------------------------------------------+
//| Position & Order Checks                                          |
//+------------------------------------------------------------------+
bool IsManagedMagic(ulong magic)
{
   if(magic == InpMagicAuto) return true;
   if(InpManageManualTrades && magic == InpMagicManual) return true;
   if(InpManageMagicZero && magic == 0) return true;
   return false;
}

bool HasOpenPosition(ulong targetMagic)
{
   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol &&
         (ulong)PositionGetInteger(POSITION_MAGIC) == targetMagic)
         return true;
   }
   return false;
}

bool HasOpenPositionOrOrder(ulong targetMagic)
{
   if(HasOpenPosition(targetMagic)) return true;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong ticket = OrderGetTicket(i);
      if(ticket == 0) continue;
      if(OrderGetString(ORDER_SYMBOL) == _Symbol &&
         (ulong)OrderGetInteger(ORDER_MAGIC) == targetMagic)
         return true;
   }
   return false;
}

//+------------------------------------------------------------------+
//| Persistent GlobalVariable Metadata Helpers                       |
//+------------------------------------------------------------------+
string BuildGvPrefix(ulong ticket)
{
   long login = (long)AccountInfoInteger(ACCOUNT_LOGIN);
   return StringFormat("BE1R_%I64d_%s_%I64u_", login, _Symbol, ticket);
}

void SaveMetaToGV(const TTradeMeta &m)
{
   string pfx = BuildGvPrefix(m.ticket);
   GlobalVariableSet(pfx + "R", m.initialRisk);
   GlobalVariableSet(pfx + "P", m.partialDone ? 1.0 : 0.0);
   GlobalVariableSet(pfx + "B", m.beDone      ? 1.0 : 0.0);
}

bool LoadMetaFromGV(ulong ticket, double &outRisk, bool &outPartial, bool &outBe)
{
   string pfx = BuildGvPrefix(ticket);
   string kR = pfx + "R";
   string kP = pfx + "P";
   string kB = pfx + "B";
   if(!GlobalVariableCheck(kR)) return false;

   outRisk    = GlobalVariableGet(kR);
   outPartial = GlobalVariableCheck(kP) ? (GlobalVariableGet(kP) > 0.5) : false;
   outBe      = GlobalVariableCheck(kB) ? (GlobalVariableGet(kB) > 0.5) : false;
   return true;
}

void RemoveMetaGV(ulong ticket)
{
   string pfx = BuildGvPrefix(ticket);
   GlobalVariableDel(pfx + "R");
   GlobalVariableDel(pfx + "P");
   GlobalVariableDel(pfx + "B");
}

int FindMetaIndex(ulong ticket)
{
   for(int i = 0; i < ArraySize(g_meta); i++)
      if(g_meta[i].ticket == ticket) return i;
   return -1;
}

int EnsurePositionMeta(ulong ticket, ulong magic, double entry, double sl, double lots)
{
   int idx = FindMetaIndex(ticket);
   if(idx >= 0) return idx;

   double gvRisk = 0.0;
   bool gvPart = false, gvBe = false;
   bool hasGV = LoadMetaFromGV(ticket, gvRisk, gvPart, gvBe);

   double initRisk = 0.0;
   if(hasGV && gvRisk > _Point)
      initRisk = gvRisk;
   else if(sl > 0.0)
      initRisk = MathAbs(entry - sl);
   else
   {
      double delta = CashToPriceDelta(InpFallbackRiskCash, lots);
      initRisk = (delta > _Point) ? delta : (100.0 * _Point);
   }

   int n = ArraySize(g_meta);
   ArrayResize(g_meta, n + 1);
   g_meta[n].ticket      = ticket;
   g_meta[n].magic       = magic;
   g_meta[n].entryPrice  = entry;
   g_meta[n].initialSL   = sl;
   g_meta[n].initialRisk = initRisk;
   g_meta[n].partialDone = hasGV ? gvPart : false;
   g_meta[n].beDone      = hasGV ? gvBe   : false;

   SaveMetaToGV(g_meta[n]);
   return n;
}

void CleanupClosedMeta()
{
   for(int i = ArraySize(g_meta) - 1; i >= 0; i--)
   {
      if(!PositionSelectByTicket(g_meta[i].ticket))
      {
         RemoveMetaGV(g_meta[i].ticket);
         int last = ArraySize(g_meta) - 1;
         if(i < last) g_meta[i] = g_meta[last];
         ArrayResize(g_meta, last);
      }
   }
}

//+------------------------------------------------------------------+
//| Execution: Market or Limit Order                                 |
//+------------------------------------------------------------------+
bool ExecuteScalpOrder(bool isLong, double slPrice, double tpPrice, double keyLevel,
                       const string commentTag, ulong magicNumber, bool &outRetryable)
{
   outRetryable = false;
   if(!ResearchContextAllowed() || magicNumber!=20261266) return false;
   if(!WeekdaySubmissionAllowed(TimeCurrent())) return false;
   if(HasOpenPositionOrOrder(magicNumber)) return false;
   MqlTick candidateTick={};
   // One atomic snapshot for candidate geometry and incremental spread gate.
   if(!SymbolInfoTick(_Symbol,candidateTick) ||
      !MathIsValidNumber(candidateTick.ask) || !MathIsValidNumber(candidateTick.bid) ||
      candidateTick.bid<=0 || candidateTick.ask<candidateTick.bid) return false;
   double ask=candidateTick.ask;
   double bid=candidateTick.bid;

   trade.SetExpertMagicNumber(magicNumber);
   trade.SetDeviationInPoints(InpSlippagePoints);

   uint filling = (uint)SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   if((filling & SYMBOL_FILLING_FOK) != 0)
      trade.SetTypeFilling(ORDER_FILLING_FOK);
   else if((filling & SYMBOL_FILLING_IOC) != 0)
      trade.SetTypeFilling(ORDER_FILLING_IOC);
   else
      trade.SetTypeFilling(ORDER_FILLING_RETURN);

   if(InpExecutionMode == EXEC_MARKET_ORDERS)
   {
      double entryPrice = isLong ? ask : bid;
      double lots = 0.0;
      if(!ResearchFilterAllows(candidateTick,entryPrice,NormalizeDouble(slPrice,_Digits),outRetryable)) return false;
      if(!EvaluateRiskAndSize(isLong, entryPrice, slPrice, lots, outRetryable))
         return false;

      slPrice = NormalizeDouble(slPrice, _Digits);
      tpPrice = NormalizeDouble(tpPrice, _Digits);

      bool ok = isLong ? trade.Buy(lots, _Symbol, entryPrice, slPrice, tpPrice, commentTag)
                       : trade.Sell(lots, _Symbol, entryPrice, slPrice, tpPrice, commentTag);

      if(!ok || (trade.ResultRetcode() != TRADE_RETCODE_DONE && trade.ResultRetcode() != TRADE_RETCODE_PLACED))
      {
         uint rc = trade.ResultRetcode();
         outRetryable = (rc == TRADE_RETCODE_REQUOTE || rc == TRADE_RETCODE_PRICE_CHANGED ||
                         rc == TRADE_RETCODE_TIMEOUT || rc == TRADE_RETCODE_TOO_MANY_REQUESTS);
         PrintFormat("Order failed [srvHour=%02d, retryable=%s]. Retcode=%u (%s)",
                     GetServerHour(), outRetryable ? "yes" : "no", rc, trade.ResultRetcodeDescription());
         return false;
      }

      for(int i = PositionsTotal() - 1; i >= 0; i--)
      {
         ulong ticket = PositionGetTicket(i);
         if(ticket == 0) continue;
         if(PositionGetString(POSITION_SYMBOL) == _Symbol &&
            (ulong)PositionGetInteger(POSITION_MAGIC) == magicNumber)
         {
            EnsurePositionMeta(ticket, magicNumber,
                               PositionGetDouble(POSITION_PRICE_OPEN),
                               slPrice,
                               PositionGetDouble(POSITION_VOLUME));
            break;
         }
      }
      return true;
   }

   if(InpExecutionMode == EXEC_LIMIT_ORDERS)
   {
      if(isLong)
      {
         double candidateEntry = (keyLevel > 0.0 && keyLevel < ask)
                                 ? keyLevel
                                 : (ask - (MathAbs(ask - slPrice) * InpLimitRetracePct));
         double limitPrice = NormalizeDouble(candidateEntry, _Digits);
         if(limitPrice >= ask)
            limitPrice = NormalizeDouble(ask - (20 * _Point), _Digits);
         if(limitPrice <= slPrice)
            return false;

         double lots = 0.0;
         if(!ResearchFilterAllows(candidateTick,limitPrice,NormalizeDouble(slPrice,_Digits),outRetryable)) return false;
      if(!EvaluateRiskAndSize(true, limitPrice, slPrice, lots, outRetryable))
            return false;

         double calcTP = ComputeTakeProfit(true, limitPrice, slPrice);
         slPrice = NormalizeDouble(slPrice, _Digits);
         calcTP  = NormalizeDouble(calcTP, _Digits);

         if(trade.BuyLimit(lots, limitPrice, _Symbol, slPrice, calcTP, ORDER_TIME_GTC, 0, commentTag))
            return true;

         uint rc = trade.ResultRetcode();
         outRetryable = (rc == TRADE_RETCODE_REQUOTE || rc == TRADE_RETCODE_PRICE_CHANGED ||
                         rc == TRADE_RETCODE_TIMEOUT || rc == TRADE_RETCODE_TOO_MANY_REQUESTS);
      }
      else
      {
         double candidateEntry = (keyLevel > 0.0 && keyLevel > bid)
                                 ? keyLevel
                                 : (bid + (MathAbs(slPrice - bid) * InpLimitRetracePct));
         double limitPrice = NormalizeDouble(candidateEntry, _Digits);
         if(limitPrice <= bid)
            limitPrice = NormalizeDouble(bid + (20 * _Point), _Digits);
         if(limitPrice >= slPrice)
            return false;

         double lots = 0.0;
         if(!ResearchFilterAllows(candidateTick,limitPrice,NormalizeDouble(slPrice,_Digits),outRetryable)) return false;
      if(!EvaluateRiskAndSize(false, limitPrice, slPrice, lots, outRetryable))
            return false;

         double calcTP = ComputeTakeProfit(false, limitPrice, slPrice);
         slPrice = NormalizeDouble(slPrice, _Digits);
         calcTP  = NormalizeDouble(calcTP, _Digits);

         if(trade.SellLimit(lots, limitPrice, _Symbol, slPrice, calcTP, ORDER_TIME_GTC, 0, commentTag))
            return true;

         uint rc = trade.ResultRetcode();
         outRetryable = (rc == TRADE_RETCODE_REQUOTE || rc == TRADE_RETCODE_PRICE_CHANGED ||
                         rc == TRADE_RETCODE_TIMEOUT || rc == TRADE_RETCODE_TOO_MANY_REQUESTS);
      }
   }

   return false;
}

//+------------------------------------------------------------------+
//| Auto-Cancel Unfilled Limit Orders If Price Runs Away X R         |
//+------------------------------------------------------------------+
void ManagePendingLimits()
{
   for(int i = OrdersTotal() - 1; i >= 0; i--)
   {
      ulong ticket = OrderGetTicket(i);
      if(ticket == 0 || !OrderSelect(ticket)) continue;
      if(OrderGetString(ORDER_SYMBOL) != _Symbol) continue;

      ulong m = (ulong)OrderGetInteger(ORDER_MAGIC);
      if(m != InpMagicAuto && m != InpMagicManual) continue;

      long   type  = OrderGetInteger(ORDER_TYPE);
      double entry = OrderGetDouble(ORDER_PRICE_OPEN);
      double sl    = OrderGetDouble(ORDER_SL);
      if(sl <= 0.0) continue;

      double oneR = MathAbs(entry - sl);
      if(oneR <= _Point) continue;

      if(type == ORDER_TYPE_BUY_LIMIT)
      {
         double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
         if(ask >= entry + (oneR * InpCancelLimitAtRR))
         {
            trade.SetExpertMagicNumber(m);
            trade.OrderDelete(ticket);
         }
      }
      else if(type == ORDER_TYPE_SELL_LIMIT)
      {
         double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
         if(bid <= entry - (oneR * InpCancelLimitAtRR))
         {
            trade.SetExpertMagicNumber(m);
            trade.OrderDelete(ticket);
         }
      }
   }
}

//+------------------------------------------------------------------+
//| Stage 5: Trade Management — BE1R_Partial2R + Gated Trail         |
//+------------------------------------------------------------------+
void ManageOpenPositions()
{
   CleanupClosedMeta();

   long stopsLevel  = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   long freezeLevel = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL);
   double minBrokerDist = MathMax((stopsLevel > 0 ? stopsLevel * _Point : _Point),
                                  (freezeLevel > 0 ? freezeLevel * _Point : _Point));

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);

   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;

      ulong posMagic = (ulong)PositionGetInteger(POSITION_MAGIC);
      if(!IsManagedMagic(posMagic)) continue;

      double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
      double curSL     = PositionGetDouble(POSITION_SL);
      double curTP     = PositionGetDouble(POSITION_TP);
      double curVol    = PositionGetDouble(POSITION_VOLUME);
      double profitNow = PositionGetDouble(POSITION_PROFIT);
      long   posType   = PositionGetInteger(POSITION_TYPE);
      bool   isLong    = (posType == POSITION_TYPE_BUY);
      double execPrice = isLong ? bid : ask;

      // 1. Initial protection: if no SL exists, apply SL targeting $5 cash risk
      if(curSL <= 0.0)
      {
         double initDelta = CashToPriceDelta(InpFallbackRiskCash, curVol);
         if(initDelta <= 0.0) initDelta = minBrokerDist;

         double initSL = isLong ? NormalizeDouble(execPrice - initDelta, _Digits)
                                : NormalizeDouble(execPrice + initDelta, _Digits);

         bool validInitSL = isLong ? ((execPrice - initSL) >= minBrokerDist && initSL < openPrice)
                                   : ((initSL - execPrice) >= minBrokerDist && initSL > openPrice);
         if(validInitSL)
         {
            trade.SetExpertMagicNumber(posMagic);
            if(ResearchPositionModify(ticket, initSL, curTP))
               curSL = initSL;
         }
      }

      int idx = EnsurePositionMeta(ticket, posMagic, openPrice, curSL, curVol);
      double riskDist = (g_meta[idx].initialRisk > _Point)
                        ? g_meta[idx].initialRisk
                        : MathAbs(openPrice - curSL);
      if(riskDist <= _Point) continue;

      double moveFav = isLong ? (execPrice - openPrice) : (openPrice - execPrice);

      // 2. At +1R: move SL toward entry plus $1.50 profit buffer
      if(!g_meta[idx].beDone && moveFav >= (riskDist * InpBeTriggerRR))
      {
         double beBufferDelta = CashToPriceDelta(InpBeBufferCash, curVol);
         double targetBE = isLong ? NormalizeDouble(openPrice + beBufferDelta, _Digits)
                                  : NormalizeDouble(openPrice - beBufferDelta, _Digits);

         bool improvesSL = isLong ? (targetBE > curSL + _Point)
                                  : (curSL == 0.0 || targetBE < curSL - _Point);
         bool brokerSafe = isLong ? ((execPrice - targetBE) >= minBrokerDist)
                                  : ((targetBE - execPrice) >= minBrokerDist);

         if(improvesSL && brokerSafe)
         {
            trade.SetExpertMagicNumber(posMagic);
            if(ResearchPositionModify(ticket, targetBE, curTP))
            {
               curSL = targetBE;
               g_meta[idx].beDone = true;
               SaveMetaToGV(g_meta[idx]);
            }
         }
         else if(!improvesSL)
         {
            g_meta[idx].beDone = true;
            SaveMetaToGV(g_meta[idx]);
         }
      }

      // 3. Partial close at milestone (default +1R, 50% volume)
      if(!g_meta[idx].partialDone && moveFav >= (riskDist * InpPartialTriggerRR))
      {
         double closeVol = NormalizeVolume(curVol * (InpPartialClosePct / 100.0));
         double remVol   = NormalizeVolume(curVol - closeVol);
         double minLot   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);

         if(closeVol >= minLot && remVol >= minLot)
         {
            trade.SetExpertMagicNumber(posMagic);
            if(trade.PositionClosePartial(ticket, closeVol))
            {
               g_meta[idx].partialDone = true;
               SaveMetaToGV(g_meta[idx]);
               if(PositionSelectByTicket(ticket))
               {
                  curVol    = PositionGetDouble(POSITION_VOLUME);
                  curSL     = PositionGetDouble(POSITION_SL);
                  profitNow = PositionGetDouble(POSITION_PROFIT);
               }
            }
         }
         else
         {
            g_meta[idx].partialDone = true;
            SaveMetaToGV(g_meta[idx]);
         }
      }

      // 4. Optional runner trailing (gated by InpEnableRunnerTrail, BE & partial done)
      if(InpEnableRunnerTrail && g_meta[idx].beDone && g_meta[idx].partialDone && profitNow >= InpTrailStartCash)
      {
         double gapDelta  = CashToPriceDelta(InpTrailGapCash, curVol);
         double stepDelta = CashToPriceDelta(InpTrailStepCash, curVol);
         if(gapDelta > 0.0)
         {
            double minStepPrice = MathMax(stepDelta, _Point);
            if(isLong)
            {
               double candSL = NormalizeDouble(execPrice - gapDelta, _Digits);
               bool ratchetOk = (candSL >= curSL + minStepPrice);
               bool brokerOk  = ((execPrice - candSL) >= minBrokerDist);
               if(ratchetOk && brokerOk)
               {
                  trade.SetExpertMagicNumber(posMagic);
                  if(ResearchPositionModify(ticket, candSL, curTP))
                     curSL = candSL;
               }
            }
            else
            {
               double candSL = NormalizeDouble(execPrice + gapDelta, _Digits);
               bool ratchetOk = (curSL == 0.0 || candSL <= curSL - minStepPrice);
               bool brokerOk  = ((candSL - execPrice) >= minBrokerDist);
               if(ratchetOk && brokerOk)
               {
                  trade.SetExpertMagicNumber(posMagic);
                  if(ResearchPositionModify(ticket, candSL, curTP))
                     curSL = candSL;
               }
            }
         }
      }
   }
}

//+------------------------------------------------------------------+
//| Manual Chart Buttons                                             |
//+------------------------------------------------------------------+
void CreatePanelButtons()
{
   int x = 16, y = 28, w = 96, h = 24, gap = 6;

   ObjectCreate(0, BTN_AUTO, OBJ_BUTTON, 0, 0, 0);
   ObjectSetInteger(0, BTN_AUTO, OBJPROP_XDISTANCE, x);
   ObjectSetInteger(0, BTN_AUTO, OBJPROP_YDISTANCE, y);
   ObjectSetInteger(0, BTN_AUTO, OBJPROP_XSIZE, w);
   ObjectSetInteger(0, BTN_AUTO, OBJPROP_YSIZE, h);
   ObjectSetInteger(0, BTN_AUTO, OBJPROP_CORNER, CORNER_LEFT_UPPER);
   ObjectSetString(0,  BTN_AUTO, OBJPROP_TEXT, g_autoEnabled ? "AUTO: ON" : "AUTO: OFF");
   ObjectSetInteger(0, BTN_AUTO, OBJPROP_BGCOLOR, g_autoEnabled ? clrDarkGreen : clrDimGray);
   ObjectSetInteger(0, BTN_AUTO, OBJPROP_COLOR, clrWhite);
   ObjectSetInteger(0, BTN_AUTO, OBJPROP_STATE, g_autoEnabled);

   ObjectCreate(0, BTN_BUY, OBJ_BUTTON, 0, 0, 0);
   ObjectSetInteger(0, BTN_BUY, OBJPROP_XDISTANCE, x + w + gap);
   ObjectSetInteger(0, BTN_BUY, OBJPROP_YDISTANCE, y);
   ObjectSetInteger(0, BTN_BUY, OBJPROP_XSIZE, w);
   ObjectSetInteger(0, BTN_BUY, OBJPROP_YSIZE, h);
   ObjectSetInteger(0, BTN_BUY, OBJPROP_CORNER, CORNER_LEFT_UPPER);
   ObjectSetString(0,  BTN_BUY, OBJPROP_TEXT, "MANUAL BUY");
   ObjectSetInteger(0, BTN_BUY, OBJPROP_BGCOLOR, clrDodgerBlue);
   ObjectSetInteger(0, BTN_BUY, OBJPROP_COLOR, clrWhite);

   ObjectCreate(0, BTN_SELL, OBJ_BUTTON, 0, 0, 0);
   ObjectSetInteger(0, BTN_SELL, OBJPROP_XDISTANCE, x + (w + gap) * 2);
   ObjectSetInteger(0, BTN_SELL, OBJPROP_YDISTANCE, y);
   ObjectSetInteger(0, BTN_SELL, OBJPROP_XSIZE, w);
   ObjectSetInteger(0, BTN_SELL, OBJPROP_YSIZE, h);
   ObjectSetInteger(0, BTN_SELL, OBJPROP_CORNER, CORNER_LEFT_UPPER);
   ObjectSetString(0,  BTN_SELL, OBJPROP_TEXT, "MANUAL SELL");
   ObjectSetInteger(0, BTN_SELL, OBJPROP_BGCOLOR, clrCrimson);
   ObjectSetInteger(0, BTN_SELL, OBJPROP_COLOR, clrWhite);

   ChartRedraw(0);
}

void TriggerManualScalp(bool isLong)
{
   UpdateDailyPivotsIfNeeded();

   MqlRates rates[];
   ArraySetAsSeries(rates, true);
   if(CopyRates(_Symbol, InpTimeframe, 1, InpSwingLookback, rates) < InpSwingLookback)
      return;

   double extPrice = isLong ? rates[0].low : rates[0].high;
   for(int i = 0; i < InpSwingLookback; i++)
   {
      if(isLong && rates[i].low < extPrice)   extPrice = rates[i].low;
      if(!isLong && rates[i].high > extPrice) extPrice = rates[i].high;
   }

   double sl    = isLong ? (extPrice - InpSlBufferPoints * _Point)
                         : (extPrice + InpSlBufferPoints * _Point);
   double entry = isLong ? SymbolInfoDouble(_Symbol, SYMBOL_ASK)
                         : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double tp    = ComputeTakeProfit(isLong, entry, sl);

   bool dummyRetry = false;
   ExecuteScalpOrder(isLong, sl, tp, extPrice, "MAN_PIVOT_RSI", InpMagicManual, dummyRetry);
}

//+------------------------------------------------------------------+
//| Spec A research: log the deterministic gate mapping at OnInit     |
//+------------------------------------------------------------------+
void LogUtcGateMapping()
{
   datetime nowSrv = TimeCurrent();
   int      offNow = EffectiveServerOffsetHours(nowSrv);
   datetime nowUtc = ServerTimeToUtc(nowSrv);

   PrintFormat("SpecA v1.432 UTC gate: enable=%s, window=%02d:00-%02d:00 UTC (start incl, end excl), evaluated on closed-bar stamp (MQL5 bar open time).",
               InpUtcGateEnable ? "ON" : "OFF",
               InpUtcWindowStartHour % 24, InpUtcWindowEndHour % 24);
   PrintFormat("SpecA v1.432 mapping: broker_std_offset_h=%d, DST_auto=%s, effective_offset_now_h=%d, server_now=%s, utc_now=%s.",
               InpBrokerUtcOffsetHours,
               InpBrokerDstAuto ? "ON" : "OFF",
               offNow,
               TimeToString(nowSrv, TIME_DATE|TIME_MINUTES),
               TimeToString(nowUtc, TIME_DATE|TIME_MINUTES));
   PrintFormat("SpecA v1.432 DST rule: EU last-Sunday-of-March 01:00 UTC -> +1h, last-Sunday-of-October 01:00 UTC -> back to standard.");
}

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
{
   if(!ResearchContextAllowed() || InpTimeframe!=PERIOD_M5 || !InpAutoEntry ||
      InpUseVolSpreadFilter)
      return INIT_PARAMETERS_INCORRECT;
   if(!WeekdayBoundarySelfTest()) { Print("WEEKDAY_SELFTEST FAIL"); return INIT_FAILED; }
   Print("WEEKDAY_SELFTEST PASS cases=4");
   if(!P148VsSelfTest()) { Print("VOLSPREAD_SELFTEST FAIL"); return INIT_FAILED; }
   Print("VOLSPREAD_SELFTEST PASS cases=11");
   int mask=0;
   if(P148VsClassify(1,1,0,InpMinAtrPrice,InpMinRangeToAtr,
      InpMaxRangeToAtr,InpMaxSpreadToSlPct,mask)==VS_ERROR)
      return INIT_PARAMETERS_INCORRECT;
   g_autoEnabled = InpAutoEntry;

   g_hTrendEma = iMA(_Symbol, InpTrendTf,   InpTrendEmaLen, 0, MODE_EMA, PRICE_CLOSE);
   g_hEmaFast  = iMA(_Symbol, InpTimeframe, InpEmaFast,     0, MODE_EMA, PRICE_CLOSE);
   g_hEmaMid   = iMA(_Symbol, InpTimeframe, InpEmaMid,      0, MODE_EMA, PRICE_CLOSE);
   g_hEmaSlow  = iMA(_Symbol, InpTimeframe, InpEmaSlow,     0, MODE_EMA, PRICE_CLOSE);
   g_hRsi      = iRSI(_Symbol, InpTimeframe, InpRsiPeriod,   PRICE_CLOSE);
   g_hAtr      = iATR(_Symbol, InpTimeframe, InpAtrPeriod);
   g_hDailyAtr = iATR(_Symbol, PERIOD_D1,    InpAtrPeriod);

   if(g_hTrendEma == INVALID_HANDLE || g_hEmaFast == INVALID_HANDLE ||
      g_hEmaMid == INVALID_HANDLE   || g_hEmaSlow == INVALID_HANDLE ||
      g_hRsi == INVALID_HANDLE      || g_hAtr == INVALID_HANDLE     ||
      g_hDailyAtr == INVALID_HANDLE)
   {
      Print("Failed to initialize indicator handles.");
      return INIT_FAILED;
   }

   datetime t[];
   ArraySetAsSeries(t, true);
   if(CopyTime(_Symbol, InpTimeframe, 0, 1, t) > 0)
      g_lastBarTime = t[0];

   UpdateDailyPivotsIfNeeded();

   if(!MQLInfoInteger(MQL_TESTER))
      CreatePanelButtons();

   if(InpLogUtcGate)
      LogUtcGateMapping();

   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   if(!MQLInfoInteger(MQL_TESTER)) return;
   PrintFormat("WEEKDAY_SERVER_V1 enabled=%s blocked_observed_bars=%I64d timezone=BROKER_SERVER pending_policy=KEEP_MANAGING_AND_ALLOW_FILL",
      InpWeekdaysOnlyServer ? "true" : "false",g_weekday_blocked_bars);
   P148VsPrintAndRelease();
   PrintFormat("VOLSPREAD_MODIFY attempts=%I64d ctrade_true=%I64d server_execution=NOT_RECONCILED",
               g_vs_modify_attempts,g_vs_modify_requests_accepted);
   if(g_hTrendEma != INVALID_HANDLE) IndicatorRelease(g_hTrendEma);
   if(g_hEmaFast  != INVALID_HANDLE) IndicatorRelease(g_hEmaFast);
   if(g_hEmaMid   != INVALID_HANDLE) IndicatorRelease(g_hEmaMid);
   if(g_hEmaSlow  != INVALID_HANDLE) IndicatorRelease(g_hEmaSlow);
   if(g_hRsi      != INVALID_HANDLE) IndicatorRelease(g_hRsi);
   if(g_hAtr      != INVALID_HANDLE) IndicatorRelease(g_hAtr);
   if(g_hDailyAtr != INVALID_HANDLE) IndicatorRelease(g_hDailyAtr);

   ObjectDelete(0, BTN_AUTO);
   ObjectDelete(0, BTN_BUY);
   ObjectDelete(0, BTN_SELL);
   DeletePivotLines();
   ChartRedraw(0);

   if(InpLogUtcGate && g_utcBlockedBars >= 0)
      PrintFormat("SpecA v1.432 UTC gate summary: blocked_new_entry_bars=%d", g_utcBlockedBars);
}

//+------------------------------------------------------------------+
//| Expert chart event function                                      |
//+------------------------------------------------------------------+
void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
{
   if(!ResearchContextAllowed()) return;
   if(id != CHARTEVENT_OBJECT_CLICK) return;

   if(sparam == BTN_AUTO)
   {
      g_autoEnabled = !g_autoEnabled;
      ObjectSetInteger(0, BTN_AUTO, OBJPROP_STATE, g_autoEnabled);
      ObjectSetString(0,  BTN_AUTO, OBJPROP_TEXT, g_autoEnabled ? "AUTO: ON" : "AUTO: OFF");
      ObjectSetInteger(0, BTN_AUTO, OBJPROP_BGCOLOR, g_autoEnabled ? clrDarkGreen : clrDimGray);
      ChartRedraw(0);
   }
   else if(sparam == BTN_BUY)
   {
      ObjectSetInteger(0, BTN_BUY, OBJPROP_STATE, false);
      ChartRedraw(0);
      TriggerManualScalp(true);
   }
   else if(sparam == BTN_SELL)
   {
      ObjectSetInteger(0, BTN_SELL, OBJPROP_STATE, false);
      ChartRedraw(0);
      TriggerManualScalp(false);
   }
}

//+------------------------------------------------------------------+
//| Expert tick function                                             |
//+------------------------------------------------------------------+
void OnTick()
{
   if(!ResearchContextAllowed()) return;
   ManagePendingLimits();
   ManageOpenPositions();
   ProcessAutoEntry();
}

void ProcessAutoEntry()
{
   if(!WeekdaySubmissionAllowed(TimeCurrent()))
   {
      datetime bar=iTime(_Symbol,InpTimeframe,0);
      if(bar>0 && bar!=g_weekday_last_blocked_bar)
      {
         g_weekday_last_blocked_bar=bar;
         g_weekday_blocked_bars++;
      }
      return;
   }

   if(!g_autoEnabled || HasOpenPositionOrOrder(InpMagicAuto))
      return;

   datetime bar1Time[];
   ArraySetAsSeries(bar1Time, true);
   if(CopyTime(_Symbol, InpTimeframe, 1, 1, bar1Time) < 1)
      return;

   datetime curBar1 = bar1Time[0];
   if(curBar1 != g_attemptBarTime)
   {
      g_attemptBarTime = curBar1;
      g_barRetriesUsed = 0;
   }

   if(g_barRetriesUsed > InpMaxSignalRetries)
      return;

   if(!UpdateDailyPivotsIfNeeded() || !g_dailyRangeOk)
      return;

   //--- Spec A research (v1.432): UTC entry-window gate ------------------
   //--- Blocks fresh signal evaluation and new order submission only.
   //--- ManagePendingLimits() and ManageOpenPositions() already ran above,
   //--- so pending limits, partial exits and the cash runner trail keep
   //--- operating normally outside the window.
   if(!IsUtcEntryWindowOpen(curBar1))
   {
      if(curBar1 != g_utcLastBlockedBar)
      {
         g_utcLastBlockedBar = curBar1;
         g_utcBlockedBars++;
      }
      return;
   }

   bool   isLong = false;
   double sl = 0.0, tp = 0.0, keyLevel = 0.0;
   int    sig = 0;
   string tag = "";

   if(InpSignalEngine == ENGINE_SWEEP_REJECT || InpSignalEngine == ENGINE_BOTH)
   {
      sig = CheckSweepConfirmationSignal(isLong, sl, tp, keyLevel);
      if(sig != 0) tag = "AUTO_SWEEP_PIVOT";
   }

   if(sig == 0 && (InpSignalEngine == ENGINE_CONFLUENCE || InpSignalEngine == ENGINE_BOTH))
   {
      sig = CheckConfluenceSignal(isLong, sl, tp, keyLevel);
      if(sig != 0) tag = "AUTO_CONF_PIVOT";
   }

   if(sig != 0)
   {
      bool retryable = false;
      bool placed = ExecuteScalpOrder(isLong, sl, tp, keyLevel, tag, InpMagicAuto, retryable);
      if(placed)
      {
         g_barRetriesUsed = InpMaxSignalRetries + 1; // Consumed for this signal bar
      }
      else if(retryable)
      {
         g_barRetriesUsed++;
      }
      else
      {
         g_barRetriesUsed = InpMaxSignalRetries + 1; // Non-retryable rejection; do not re-attempt bar
      }
   }
}
//+------------------------------------------------------------------+
