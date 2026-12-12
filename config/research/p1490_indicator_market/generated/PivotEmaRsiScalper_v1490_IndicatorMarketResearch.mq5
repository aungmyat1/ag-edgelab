//+------------------------------------------------------------------+
//|                                          PivotEmaRsiScalper.mq5  |
//|        Pivot + 3 EMA (21/55/100) + RSI Scalper (Video Rules)     |
//|      Rule 1: Always go with 1HR trend                            |
//|      Rule 2: Wait for Pivot                                      |
//|      Rule 3: EMA must be aligned & RSI must agree in range       |
//|      Rule 4: Close half at 1:1 R:R + Breakeven + Runner Trail    |
//|      v1.41: Enforced slide checklist as a single entry gate:     |
//|              1H trend -> Pivot -> EMA stack -> RSI range         |
//|      v1.42: Phase 2 optimization hooks (all defaults preserve    |
//|              v1.41 behaviour): decoupled BE trigger, exit toggles,|
//|              ATR SL floor, ATR BE buffer, long/short switches.   |
//|      v1.44: Hardening pass from the v1.40/v1.42 audit:           |
//|              1) signal bar (g_lastDivTime) is consumed only after |
//|                 the broker accepts the entry, with optional       |
//|                 bounded intra-bar retries (InpRetryFailedSignals, |
//|                 OFF by default - see note at the input);          |
//|              2) ATR trailing decoupled from the 1R partial close |
//|                 via InpTrailStartRR;                              |
//|              3) cost/BE spread stabilised - entry-time spread is  |
//|                 snapshotted per trade and optionally capped       |
//|                 (InpMaxSpreadPointsCost) so tick spikes cannot    |
//|                 block protective SL moves;                        |
//|              4) partial-close volume validated against broker     |
//|                 VOLUME_MIN/STEP with a min-lot floor;             |
//|              5) TP/entry reference unified for market & limit     |
//|                 modes via ResolveEntryReference();                |
//|              6) PERIOD_CURRENT resolved once into g_execTf plus a |
//|                 trend-vs-execution timeframe sanity warning;      |
//|              7) optional Rule 1-3 gate on manual button trades    |
//|                 (InpGateManualTrades) and delete retcode logging. |
//|      v1.45: Rule 3 RSI band re-validated against the source rule  |
//|              ("RSI must agree in range"): longs may enter only    |
//|              while RSI <= 70 and shorts only while RSI >= 30, so  |
//|              the shared pullback band is [30,70] in both          |
//|              directions (was [35,65]). Rule 1 (1H trend) and      |
//|              Rule 2 (pivot interaction) were re-audited and left  |
//|              unchanged - both are already enforced in the entry   |
//|              path (sweep branch and confluence branch).           |
//|      v1.46: (a) Rule 1 gains an optional H1 3-EMA (21/55/100)     |
//|              stack confirmation (InpTrendUse3Ema). OFF by default |
//|              on the evidence below; the legacy single-EMA check   |
//|              is used unless it is enabled.                        |
//|              on the trend timeframe; the legacy single-EMA check  |
//|              remains when disabled.                               |
//|              (b) Trade management gains a selectable engine:      |
//|              InpManageMode = MGMT_ADVANCED (default, validated)   |
//|              or MGMT_SIMPLE_1R - a literal port of the supplied    |
//|              1R snippet (SL -> entry +/- fee buffer + 50% partial |
//|              in one step, step-floored with min-lot guards).      |
//|      v1.48: Ports the daily dead-zone gate validated on         |
//|              v1.43 Candidate: when the prior D1 range is below  |
//|              InpMinDailyRangeAtrMult x D1 ATR, new automated    |
//|              entries are paused for that D1 day (open trades are |
//|              still managed). Also drops legacy #property strict  |
//|              and the unused PositionInfo include.                |
//+------------------------------------------------------------------+
#property copyright "Professional Scalping Workflow"
#property link      "https://www.mql5.com"
#property version   "1.490"

#include <Trade\Trade.mqh>

CTrade        trade;

//--- Execution Mode Enum
enum ENUM_EXECUTION_MODE
{
   EXEC_MARKET_ORDERS = 0, // Instant Market Execution (Rejection Bar Close)
   EXEC_LIMIT_ORDERS  = 1  // Systematic Limit Orders (Pullback to Level/Retest)
};

//--- Trade-management engine
enum ENUM_MGMT_MODE
{
   MGMT_ADVANCED  = 0, // Advanced: 1R partial + cost-buffered BE + ATR trail (validated default)
   MGMT_SIMPLE_1R = 1  // Simple: 1R partial + flat fee-buffer BE (port of supplied snippet)
};

//--- Input Parameters: Strategy & Confluence
input group "=== Strategy & Confluence (Video Rules) ==="
input ENUM_TIMEFRAMES InpTimeframe             = PERIOD_M5; // Execution timeframe
input bool            InpAutoEntry             = true;           // Enable automated signal entries
input ENUM_TIMEFRAMES InpTrendTf               = PERIOD_H1;      // Rule 1: 1HR Trend Timeframe
input int             InpTrendEmaLen           = 50;             // Rule 1: 1HR Trend EMA period
// NOTE (evidence): the H1 3-EMA stack confirmation is OFF by default. BTCUSD M5, full year, M1-OHLC,
// RSI band [30,70], both directions: ON -> 166 trades, net -207.72, PF 0.9410 (advanced mgmt) and
// +0.97 (simple mgmt); OFF -> 262 trades, net +212.32. The stack filter removes too many valid
// trend-continuation entries on this feed. Enable only after re-validating on your symbol/timeframe.
input bool            InpTrendUse3Ema          = false;          // Rule 1: confirm H1 trend with 3-EMA stack (21/55/100 on InpTrendTf)
input bool            InpRequire1HTrend        = true;           // Rule 1: Always go with 1HR trend
input bool            InpRequirePivot          = true;           // Rule 2: Wait for Pivot level interaction
input bool            InpRequireEmaAlign       = true;           // Rule 3: 21/55/100 EMAs must be aligned in trade direction
input bool            InpRequireRsiRange       = true;           // Rule 3: RSI must agree in valid range
input double          InpRsiMinLong            = 30.0;           // Rule 3: RSI lower bound for longs (rule band floor)
input double          InpRsiMaxLong            = 70.0;           // Rule 3: RSI upper bound for longs (not over 70)
input double          InpRsiMinShort           = 30.0;           // Rule 3: RSI lower bound for shorts (not under 30)
input double          InpRsiMaxShort           = 70.0;           // Rule 3: RSI upper bound for shorts (rule band ceiling)
input bool            InpRequireRsiDiv         = false;          // Optional: Require RSI swing divergence
input int             InpEmaFast               = 21;             // Fast EMA period
input int             InpEmaMid                = 55;             // Medium EMA period
input int             InpEmaSlow               = 100;            // Slow EMA period
input int             InpRsiPeriod             = 14;             // RSI period
input int             InpSwingLookback         = 14;             // Bars back to search for swing pivot
input int             InpMinSwingBars          = 3;              // Minimum bar separation between swing point and signal bar
input double          InpMinSwingAtrMult       = 0.5;            // Min swing prominence in ATR (Filters micro-noise)
input double          InpPivotTolPoints        = 150.0;          // Fallback static pivot tolerance in points
input double          InpPivotTolAtrMult       = 0.5;            // Max distance to pivot zone in ATR multiples
input double          InpSlBufferPoints        = 30.0;           // Extra buffer (points) beyond swing wick
input double          InpMinRR                 = 1.5;            // Minimum initial R:R to next pivot/target
input double          InpMinWickToBodyRatio    = 2.0;            // Min rejection wick-to-body ratio for Pin/Tailed bar

//--- Input Parameters: Execution & Systematic Limit Orders
input group "=== Execution & Limit Orders ==="
input ENUM_EXECUTION_MODE InpExecutionMode     = EXEC_LIMIT_ORDERS; // Order Execution Mode (Market vs Limit)
input double          InpCancelLimitAtRR       = 1.0;              // Auto-cancel unfilled limit if price moves X R away
input double          InpLimitRetracePct       = 0.50;             // Limit placement retrace into signal bar/level (0.50 = 50% retrace)

//--- Input Parameters: Risk & Capital Protection
input group "=== Risk & Capital Protection ==="
input double          InpRiskPct               = 0.50;           // Fractional equity risk per trade (%) [0.5% default]
input double          InpMaxSpreadToSL         = 15.0;           // Max spread as % of initial SL distance
input bool            InpCheckMargin           = true;           // Pre-trade margin requirement check
input ulong           InpMagicAuto             = 20261266;       // Magic number for automated trades
input ulong           InpMagicManual           = 20261207;       // Magic number for chart button manual trades
input bool            InpManageManualTrades    = true;           // Manage manual button trades with partial/BE/Trail
input int             InpSlippagePoints        = 10;             // Max slippage in points

//--- Input Parameters: Trade Management & Scaling
input group "=== Trade Management & Scaling (Rule 4: Close half at 1:1) ==="
input double          InpPartialTriggerRR      = 1.0;            // Rule 4: R:R milestone to trigger partial close (1.0 = 1R)
input double          InpPartialClosePct       = 50.0;           // Rule 4: % of volume closed at partial milestone (50% close)
input bool            InpEnsureNetProfit       = true;           // Add spread & costs to milestone for 0.5R NET profit
input double          InpBeBufferPoints        = 500.0;          // Breakeven buffer (points) beyond spread (500 pts = $5.00 on BTCUSD)
input int             InpAtrPeriod             = 14;             // ATR period for trailing stop
input double          InpTrailAtrMult          = 2.0;            // ATR multiplier for trailing remaining runner
input double          InpTrailStepPoints       = 30.0;           // Min SL improvement (points) to update trailing stop
input double          InpMaxTpRR               = 3.5;            // Fallback TP multiple if no pivot target fits
input bool            InpUsePartial            = true;           // Rule 4: Enable partial (half) close milestone
input bool            InpUseBreakeven          = true;           // Rule 4: Enable breakeven SL move
input bool            InpUseTrail              = true;           // Rule 4: Enable ATR trailing stop on runner
input double          InpBeTriggerRR           = 1.0;            // R:R milestone to trigger breakeven (independent of partial)
input double          InpBeBufferAtrMult       = 0.0;            // Breakeven buffer in ATR multiples (0 = use point buffer)
input double          InpMinSlAtrMult          = 0.0;            // Min initial SL distance in ATR multiples (0 = no floor)
input ENUM_MGMT_MODE  InpManageMode            = MGMT_ADVANCED;  // Trade-management engine (Advanced vs Simple 1R)

input group "=== Directional Filters (Phase 2 optimization) ==="
input bool            InpTradeLongs            = true;           // Allow long (buy) entries
input bool            InpTradeShorts           = true;           // Allow short (sell) entries

input group "=== EXP5 Research: H1 EMA50 Slope + RSI Dead-Zone ==="
input bool            InpExp5Enable             = false;          // Master toggle: closed-bar H1 EMA50 slope + H1 RSI dead-zone
input int             InpExp5EmaLen             = 50;             // H1 EMA period for the slope test
input int             InpExp5SlopeBars          = 1;              // Closed H1 bars used for the slope comparison
input int             InpExp5RsiPeriod          = 14;             // H1 RSI period
input double          InpExp5RsiDeadZone        = 5.0;            // Block entries while |H1 RSI-50| below this width

//--- EXP5 research state (file scope, additive) ------------------------
int  g_hExp5Ema    = INVALID_HANDLE;
int  g_hExp5Rsi    = INVALID_HANDLE;
long g_exp5Blocks  = 0;

//--- Input Parameters: v1.44 Execution Hardening & Stabilization
input group "=== Execution Hardening (v1.44 audit fixes) ==="
// NOTE: Intra-bar retry is OFF by default. Evidence (BTCUSD M5, full year, M1-OHLC):
//   retry ON  -> 269 trades, net -731.60, PF 0.8722, DD 12.04%
//   retry OFF -> 205 trades, net -161.78, PF 0.9623, DD  8.55%  (= v1.42 baseline)
// Retrying re-admits setups the spread-to-SL gate rejected, which this data punishes.
// Enable only after re-validating on your symbol/timeframe.
input bool            InpRetryFailedSignals    = false;          // Retry a failed auto-entry within the same signal bar
input int             InpMaxSignalTries        = 3;              // Max entry attempts per signal bar (1 = no retry)
input int             InpSignalRetryDelayMs    = 2000;           // Min delay (ms) between intra-bar retry attempts
input double          InpTrailStartRR          = 1.0;            // R:R to start ATR trailing (0 = at breakeven trigger)
input double          InpMaxSpreadPointsCost   = 0.0;            // Cap spread (points) inside cost buffers (0 = no cap)
input bool            InpGateManualTrades      = false;          // Apply Rule 1-3 confluence gate to manual button trades
input double          InpMinDailyRangeAtrMult   = 0.60;           // v1.48: Prev D1 range must be >= this x D1 ATR (dead-zone gate; 0 = disabled)
input bool            InpLogDailyGate           = false;          // v1.48: Log dead-zone pauses once per D1 day

//--- Global Handles & State
int      g_hTrendEma    = INVALID_HANDLE;
int      g_hTrendEmaFast = INVALID_HANDLE;   // v1.46: Rule 1 H1 3-EMA stack
int      g_hTrendEmaMid  = INVALID_HANDLE;   // v1.46: Rule 1 H1 3-EMA stack
int      g_hTrendEmaSlow = INVALID_HANDLE;   // v1.46: Rule 1 H1 3-EMA stack
int      g_hEmaFast     = INVALID_HANDLE;
int      g_hEmaMid      = INVALID_HANDLE;
int      g_hEmaSlow     = INVALID_HANDLE;
int      g_hRsi         = INVALID_HANDLE;
int      g_hAtr         = INVALID_HANDLE;
int      g_hAtrD1       = INVALID_HANDLE;   // v1.48: D1 ATR handle for dead-zone gate
bool     g_dailyRangeOk = true;             // v1.48: prior-D1 range gate state
datetime g_gateCachedD1 = 0;                // v1.48: D1 time the gate was last evaluated
datetime g_deadZoneLogged = 0;              // v1.48: D1 time already logged
datetime g_lastBarTime  = 0;
datetime g_lastDivTime  = 0;
bool     g_autoEnabled  = false;

//--- v1.44: PERIOD_CURRENT resolved once at OnInit so all timeframes resolve explicitly.
ENUM_TIMEFRAMES g_execTf = PERIOD_CURRENT;

//--- v1.44 deferred-entry state. A detected signal is held here and only marked
//--- consumed (g_lastDivTime) once the broker accepts the order/position, with
//--- bounded intra-bar retries so a transient spread/margin rejection can recover.
bool     g_pendActive    = false;
bool     g_pendIsLong    = false;
double   g_pendSL        = 0.0;
double   g_pendTP        = 0.0;
double   g_pendLevel     = 0.0;
datetime g_pendBarTime   = 0;      // closed signal bar time (used for g_lastDivTime)
string   g_pendTag       = "";
int      g_pendTries     = 0;
ulong    g_pendLastTryMs = 0;

struct TPivots
{
   double pp;
   double r1;
   double r2;
   double s1;
   double s2;
};

struct TTradeMeta
{
   ulong  ticket;
   ulong  magic;
   double entryPrice;
   double initialSL;
   double initialRisk;   // |entryPrice - initialSL|
   double initialLots;
   double entrySpread;   // v1.44: spread snapshot at fill for stable cost buffers
   bool   partialDone;
   bool   beDone;
};

TTradeMeta g_meta[];

//--- UI Object Names
#define BTN_AUTO   "Scalper_Btn_Auto"
#define BTN_BUY    "Scalper_Btn_Buy"
#define BTN_SELL   "Scalper_Btn_Sell"

//+------------------------------------------------------------------+
//| Helper: Normalize lot volume to broker step & bounds             |
//+------------------------------------------------------------------+
#include "P1489_AttemptTrace.mqh"

double NormalizeVolume(double lots)
{
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double minV = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double maxV = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);

   if(step <= 0.0) return 0.0;

   int volDigits = 0;
   if(step > 0.0)
   {
      volDigits = (int)MathMax(-MathFloor(MathLog10(step)), 0);
   }

   double normalized = MathFloor(lots / step) * step;
   if(normalized < minV) return 0.0;
   if(normalized > maxV) normalized = maxV;
   return NormalizeDouble(normalized, volDigits);
}

//+------------------------------------------------------------------+
//| Helper: Current forming bar open time on the execution timeframe |
//+------------------------------------------------------------------+
datetime GetCurrentBarTime()
{
   datetime t[];
   ArraySetAsSeries(t, true);
   if(CopyTime(_Symbol, g_execTf, 0, 1, t) < 1) return 0;
   return t[0];
}

//+------------------------------------------------------------------+
//| Helper: Check if a new bar opened on target timeframe            |
//+------------------------------------------------------------------+
bool IsNewBar()
{
   datetime t = GetCurrentBarTime();
   if(t == 0) return false;
   if(t != g_lastBarTime)
   {
      g_lastBarTime = t;
      return true;
   }
   return false;
}

//+------------------------------------------------------------------+
//| Helper: Compute prior completed D1 Pivot Points                  |
//+------------------------------------------------------------------+
TPivots ComputeDailyPivots()
{
   TPivots p;
   ZeroMemory(p);

   MqlRates d1[];
   ArraySetAsSeries(d1, true);
   if(CopyRates(_Symbol, PERIOD_D1, 1, 1, d1) < 1) return p;

   double h = d1[0].high;
   double l = d1[0].low;
   double c = d1[0].close;

   p.pp = NormalizeDouble((h + l + c) / 3.0, _Digits);
   p.r1 = NormalizeDouble((2.0 * p.pp) - l, _Digits);
   p.s1 = NormalizeDouble((2.0 * p.pp) - h, _Digits);
   p.r2 = NormalizeDouble(p.pp + (h - l), _Digits);
   p.s2 = NormalizeDouble(p.pp - (h - l), _Digits);
   return p;
}

//+------------------------------------------------------------------+
//| v1.48: Daily dead-zone gate. Pauses NEW automated entries when   |
//| the prior completed D1 range is below N x D1 ATR (low-range chop,|
//| poor R:R setups). Open trades keep being managed. Evaluated once |
//| per D1 day and cached. Fails open when ATR is not ready.         |
//+------------------------------------------------------------------+
bool UpdateDailyGate()
{
   if(InpMinDailyRangeAtrMult <= 0.0)
   {
      g_dailyRangeOk = true;
      return true;
   }

   MqlRates d1[];
   ArraySetAsSeries(d1, true);
   if(CopyRates(_Symbol, PERIOD_D1, 1, 1, d1) < 1) return true;
   datetime d1Time = d1[0].time;

   if(d1Time == g_gateCachedD1) return g_dailyRangeOk;   // once per D1 day
   g_gateCachedD1 = d1Time;

   double prevRange = d1[0].high - d1[0].low;
   double atrD1 = 0.0;
   double buf[];
   if(g_hAtrD1 != INVALID_HANDLE && CopyBuffer(g_hAtrD1, 0, 1, 1, buf) == 1)
      atrD1 = buf[0];
   if(atrD1 <= 0.0)
   {
      g_dailyRangeOk = true;   // ATR not ready - fail open
      return true;
   }

   double minRange = InpMinDailyRangeAtrMult * atrD1;
   g_dailyRangeOk  = (prevRange >= minRange);

   if(!g_dailyRangeOk && InpLogDailyGate && g_deadZoneLogged != d1Time)
   {
      g_deadZoneLogged = d1Time;
      PrintFormat("Dead-zone active: Prev D1 range (%.2f) < %.2fx D1 ATR (%.2f). Pausing new entries for this D1 day.",
                  prevRange, InpMinDailyRangeAtrMult, minRange);
   }
   return g_dailyRangeOk;
}

//+------------------------------------------------------------------+
//+------------------------------------------------------------------+
//| EXP5 research: closed-bar H1 EMA slope + H1 RSI dead-zone filter |
//| Adds a directional-momentum requirement on the trend timeframe.  |
//| Fails closed when the handles are not ready. Evaluated on closed |
//| bars only (shift 1 = last completed bar), so it cannot repaint.  |
//+------------------------------------------------------------------+
bool PassesH1SlopeRsi(bool isLong)
{
   if(!InpExp5Enable) return true;
   if(g_hExp5Ema == INVALID_HANDLE || g_hExp5Rsi == INVALID_HANDLE) return false;

   double emaNow[], emaPrev[], rsiH1[];
   ArraySetAsSeries(emaNow, true);
   ArraySetAsSeries(emaPrev, true);
   ArraySetAsSeries(rsiH1, true);
   int slopeShift = 1 + MathMax(1, InpExp5SlopeBars);
   if(CopyBuffer(g_hExp5Ema, 0, 1, 1, emaNow) < 1) return false;
   if(CopyBuffer(g_hExp5Ema, 0, slopeShift, 1, emaPrev) < 1) return false;
   if(CopyBuffer(g_hExp5Rsi, 0, 1, 1, rsiH1) < 1) return false;

   //--- dead zone: no directional momentum inside the band around 50
   if(MathAbs(rsiH1[0] - 50.0) < InpExp5RsiDeadZone)
   {
      g_exp5Blocks++;
      return false;
   }

   bool slopeOk = isLong ? (emaNow[0] > emaPrev[0]) : (emaNow[0] < emaPrev[0]);
   if(!slopeOk) g_exp5Blocks++;
   return slopeOk;
}

//| Rule 1 Filter: Always go with 1HR trend                          |
//+------------------------------------------------------------------+
bool Passes1HTrend(bool isLong)
{
   if(!InpRequire1HTrend) return true;

   //--- v1.46 Rule 1 (alt): confirm the H1 trend with the 3-EMA stack (fast/mid/slow)
   //--- read on the trend timeframe. Replaces the single-EMA check when enabled.
   if(InpTrendUse3Ema)
   {
      if(g_hTrendEmaFast == INVALID_HANDLE || g_hTrendEmaMid == INVALID_HANDLE ||
         g_hTrendEmaSlow == INVALID_HANDLE)
         return false; // Rule 1 fail-closed: cannot verify trend

      double f[], m[], s[];
      ArraySetAsSeries(f, true);
      ArraySetAsSeries(m, true);
      ArraySetAsSeries(s, true);
      if(CopyBuffer(g_hTrendEmaFast, 0, 1, 1, f) < 1) return false;
      if(CopyBuffer(g_hTrendEmaMid,  0, 1, 1, m) < 1) return false;
      if(CopyBuffer(g_hTrendEmaSlow, 0, 1, 1, s) < 1) return false;

      return isLong ? (f[0] > m[0] && m[0] > s[0])
                    : (f[0] < m[0] && m[0] < s[0]);
   }

   //--- v1.41 Rule 1 (legacy): H1 close vs EMA(InpTrendEmaLen)
   if(g_hTrendEma == INVALID_HANDLE) return false; // Rule 1 fail-closed: cannot verify trend

   MqlRates h1[];
   double emaH1[];
   ArraySetAsSeries(h1, true);
   ArraySetAsSeries(emaH1, true);

   if(CopyRates(_Symbol, InpTrendTf, 1, 1, h1) < 1) return false;
   if(CopyBuffer(g_hTrendEma, 0, 1, 1, emaH1) < 1)   return false;

   return isLong ? (h1[0].close > emaH1[0]) : (h1[0].close < emaH1[0]);
}

//+------------------------------------------------------------------+
//| Rule 2 Filter: Wait for Pivot level interaction                  |
//+------------------------------------------------------------------+
bool PassesPivotGate(double price, const TPivots &piv, double atrVal = 0.0)
{
   if(!InpRequirePivot) return true;
   double tol = (atrVal > 0.0 && InpPivotTolAtrMult > 0.0)
                ? (InpPivotTolAtrMult * atrVal)
                : (InpPivotTolPoints * _Point);

   double lvls[5] = { piv.pp, piv.r1, piv.r2, piv.s1, piv.s2 };
   for(int i = 0; i < 5; i++)
   {
      if(lvls[i] > 0.0 && MathAbs(price - lvls[i]) <= tol)
         return true;
   }
   return false;
}

double GetInteractedPivot(double lowPrice, double highPrice, double closePrice, const TPivots &piv, double atrVal = 0.0)
{
   double tol = (atrVal > 0.0 && InpPivotTolAtrMult > 0.0)
                ? (InpPivotTolAtrMult * atrVal)
                : (InpPivotTolPoints * _Point);

   double lvls[5] = { piv.s2, piv.s1, piv.pp, piv.r1, piv.r2 };
   for(int i = 0; i < 5; i++)
   {
      double lvl = lvls[i];
      if(lvl <= 0.0) continue;
      if(MathAbs(lowPrice - lvl) <= tol || MathAbs(highPrice - lvl) <= tol || MathAbs(closePrice - lvl) <= tol ||
         (lowPrice <= lvl && highPrice >= lvl))
         return lvl;
   }
   return 0.0;
}

//+------------------------------------------------------------------+
//| Rule 3 Filter: EMA must be aligned & RSI must agree in range     |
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
//| Video Rule Checklist (single audit-able entry gate)              |
//|   Rule 1: Always go with 1HR trend                               |
//|   Rule 2: Wait for Pivot (price must interact with a pivot level) |
//|   Rule 3: EMA 21/55/100 aligned AND RSI inside allowed range      |
//| Returns true only when every enabled gate passes, and reports the |
//| interacted pivot level through outKeyLevel.                       |
//+------------------------------------------------------------------+
bool PassesVideoRuleChecklist(bool isLong,
                              double ema21, double ema55, double ema100,
                              double rsiVal,
                              double barLow, double barHigh, double barClose,
                              const TPivots &piv, double atrVal,
                              double &outKeyLevel)
{
   outKeyLevel = 0.0;

   //--- Directional switch (Phase 2 optimization)
   if(isLong  && !InpTradeLongs)  return false;
   if(!isLong && !InpTradeShorts) return false;

   //--- Rule 1: Always go with 1HR trend
   if(!Passes1HTrend(isLong)) return false;

   //--- EXP5 research: closed-bar H1 slope + H1 RSI dead-zone (off by default)
   if(!PassesH1SlopeRsi(isLong)) return false;

   //--- Rule 2: Wait for Pivot - price must reach/interact with a valid pivot level
   if(InpRequirePivot)
   {
      if(!PassesPivotGate(barClose, piv, atrVal)) return false;
      outKeyLevel = GetInteractedPivot(barLow, barHigh, barClose, piv, atrVal);
      if(outKeyLevel <= 0.0) outKeyLevel = barClose;
   }
   else
   {
      outKeyLevel = isLong ? barLow : barHigh;
   }

   //--- Rule 3a: EMA 21/55/100 must be strictly aligned in the trade direction
   if(!PassesEmaAlignment(isLong, ema21, ema55, ema100)) return false;

   //--- Rule 3b: RSI must agree inside the configured range
   if(!PassesRsiRange(isLong, rsiVal)) return false;

   return true;
}

//+------------------------------------------------------------------+
//| Helper: Check if candle is a sweep rejection pin/tailed bar      |
//+------------------------------------------------------------------+


//+------------------------------------------------------------------+
//| Helper: Select logical TP above/below entry using pivots/R:R     |
//+------------------------------------------------------------------+
double ComputeTakeProfit(bool isLong, double entryPrice, double slPrice, const TPivots &piv)
{
   double risk = MathAbs(entryPrice - slPrice);
   if(risk <= _Point) return 0.0;

   double fallbackTP = isLong ? (entryPrice + risk * InpMaxTpRR)
                              : (entryPrice - risk * InpMaxTpRR);

   double candidates[5] = { piv.s2, piv.s1, piv.pp, piv.r1, piv.r2 };
   double bestTP   = fallbackTP;
   double bestDist = DBL_MAX;

   for(int i = 0; i < 5; i++)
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
//| Helper: Resolve the entry reference price for a signal           |
//|   Market mode: current ask/bid. Limit mode: the interacted pivot  |
//|   level (or a fractional retrace of the SL distance).            |
//|   Shared by signal-time TP estimation and the limit executor so   |
//|   the two never disagree about the intended entry.                |
//+------------------------------------------------------------------+


//+------------------------------------------------------------------+
//| Helper: Widen SL to an ATR-based minimum distance floor          |
//|   InpMinSlAtrMult = 0 disables the floor (v1.41 behaviour).      |
//+------------------------------------------------------------------+
double ApplySlAtrFloor(bool isLong, double entryPrice, double slPrice, double atrVal)
{
   if(InpMinSlAtrMult <= 0.0 || atrVal <= 0.0) return slPrice;

   double minDist = InpMinSlAtrMult * atrVal;
   if(isLong)
   {
      if(entryPrice - slPrice < minDist)
         slPrice = entryPrice - minDist;
   }
   else
   {
      if(slPrice - entryPrice < minDist)
         slPrice = entryPrice + minDist;
   }
   return NormalizeDouble(slPrice, _Digits);
}

//+------------------------------------------------------------------+
//| Signal Detection: Sweep + Rejection Candle Confirmation          |
//+------------------------------------------------------------------+


//+------------------------------------------------------------------+
//| Signal Detection: Confluence of 1H Trend, Pivots, EMAs & RSI     |
//+------------------------------------------------------------------+
int CheckConfluenceSignal(bool &outIsLong, double &outSL, double &outTP, double &outLevel, datetime &outSignalBarTime)
{
   outIsLong        = false;
   outSL            = 0.0;
   outTP            = 0.0;
   outLevel         = 0.0;
   outSignalBarTime = 0;

   MqlRates rates[];
   ArraySetAsSeries(rates, true);
   int neededBars = InpSwingLookback + 5;
   if(CopyRates(_Symbol, g_execTf, 0, neededBars, rates) < neededBars)
      return 0;

   if(rates[1].time == g_lastDivTime) return 0;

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
   TPivots piv = ComputeDailyPivots();

   //--- Rule 1-3 Gate (Bullish): 1H trend -> Pivot -> EMA stack -> RSI range
   double bullKeyLvl = 0.0;
   if(PassesVideoRuleChecklist(true, ema21[1], ema55[1], ema100[1], rsi[1],
                               rates[1].low, rates[1].high, rates[1].close, piv, atrVal, bullKeyLvl))
   {
      double keyLvl = (bullKeyLvl > 0.0) ? bullKeyLvl : rates[1].low;
      bool confirmed = false;

      if(InpRequireRsiDiv)
      {
         // Optional RSI Divergence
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
                  break;
               }
            }
         }
      }
      else
      {
         // Rule 2/3 confirmation: pivot-anchored rejection bar (no EMA substitution)
         bool bullBar = (rates[1].close > rates[1].open);
         double lowerWick = MathMin(rates[1].open, rates[1].close) - rates[1].low;
         double barRange = rates[1].high - rates[1].low;
         bool rejectionWick = (barRange > _Point) && (lowerWick / barRange >= 0.25);
         bool closeAboveLvl = (rates[1].close >= keyLvl);

         if(bullBar && (rejectionWick || closeAboveLvl))
            confirmed = true;
      }

      if(confirmed)
      {
         outIsLong        = true;
         outLevel         = keyLvl;
         outSL            = rates[1].low - (InpSlBufferPoints * _Point);
         outTP            = ComputeTakeProfit(true, ResolveEntryReference(true, keyLvl, outSL), outSL, piv);
         outSignalBarTime = rates[1].time;
         return 1;
      }
   }

   //--- Rule 1-3 Gate (Bearish): 1H trend -> Pivot -> EMA stack -> RSI range
   double bearKeyLvl = 0.0;
   if(PassesVideoRuleChecklist(false, ema21[1], ema55[1], ema100[1], rsi[1],
                               rates[1].low, rates[1].high, rates[1].close, piv, atrVal, bearKeyLvl))
   {
      double keyLvl = (bearKeyLvl > 0.0) ? bearKeyLvl : rates[1].high;
      bool confirmed = false;

      if(InpRequireRsiDiv)
      {
         // Optional RSI Divergence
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
                  break;
               }
            }
         }
      }
      else
      {
         // Rule 2/3 confirmation: pivot-anchored rejection bar (no EMA substitution)
         bool bearBar = (rates[1].close < rates[1].open);
         double upperWick = rates[1].high - MathMax(rates[1].open, rates[1].close);
         double barRange = rates[1].high - rates[1].low;
         bool rejectionWick = (barRange > _Point) && (upperWick / barRange >= 0.25);
         bool closeBelowLvl = (rates[1].close <= keyLvl);

         if(bearBar && (rejectionWick || closeBelowLvl))
            confirmed = true;
      }

      if(confirmed)
      {
         outIsLong        = false;
         outLevel         = keyLvl;
         outSL            = rates[1].high + (InpSlBufferPoints * _Point);
         outTP            = ComputeTakeProfit(false, ResolveEntryReference(false, keyLvl, outSL), outSL, piv);
         outSignalBarTime = rates[1].time;
         return -1;
      }
   }

   return 0;
}

//+------------------------------------------------------------------+
//| Risk Gate: Spread-to-SL cap, Broker levels, Margin & Lot sizing  |
//+------------------------------------------------------------------+
bool EvaluateRiskAndSize(bool isLong, double entryPrice, double slPrice, double &outLots)
{
   outLots = 0.0;
   double slDist = MathAbs(entryPrice - slPrice);
   ObsRiskEntry(entryPrice,slPrice);
   if(slDist <= _Point)
   {
      Print("Rejected: Invalid SL distance.");
      return ObsReject("INVALID_STOP_DISTANCE");
   }

   // 1. Broker minimum stop level check
   long stopsLevel  = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   long freezeLevel = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL);
   double minAllowedDist = MathMax((stopsLevel > 0 ? stopsLevel * _Point : _Point),
                                   (freezeLevel > 0 ? freezeLevel * _Point : _Point));
   ObsBrokerMinimum(minAllowedDist);

   if(slDist < minAllowedDist)
   {
      PrintFormat("Rejected: SL distance (%.5f) tighter than broker minimum allowed distance (%.5f).",
                  slDist, minAllowedDist);
      return ObsReject("BROKER_MIN_STOP_DISTANCE");
   }

   // 2. Spread-to-Stop-Loss gate
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double spread = ask - bid;
   if(spread < 0.0) spread = 0.0;

   double spreadPctOfSL = (spread / slDist) * 100.0;
   ObsRiskQuote(ask,bid,spreadPctOfSL,minAllowedDist);
   if(spreadPctOfSL > InpMaxSpreadToSL)
   {
      PrintFormat("Rejected by Spread-to-SL gate: Spread %.5f is %.1f%% of SL (Max: %.1f%%).",
                  spread, spreadPctOfSL, InpMaxSpreadToSL);
      return ObsReject("SPREAD_TO_STOP");
   }

   // 3. Fractional equity lot calculation
   double tickSize  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   double tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS);
   if(tickValue <= 0.0) tickValue = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);

   if(tickSize <= 0.0 || tickValue <= 0.0 || equity <= 0.0)
   {
      Print("Rejected: Account/symbol metrics unavailable for risk calculation.");
      return ObsReject("RISK_METRICS_UNAVAILABLE");
   }

   double riskMoney = equity * (InpRiskPct / 100.0);
   double slTicks   = slDist / tickSize;
   double rawLots   = riskMoney / (slTicks * tickValue);
   outLots          = NormalizeVolume(rawLots);
   // Floor to two broker volume steps so a legal exact 50/50 split is possible.
   outLots=UpgradeSplitLots(outLots,SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),
                           SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN));
   ObsLots(rawLots,outLots);

   if(outLots <= 0.0)
   {
      PrintFormat("Rejected: Calculated lot size (%.4f) below broker minimum.", rawLots);
      return ObsReject("VOLUME_ZERO_AFTER_SPLIT");
   }

   // 4. Pre-trade Margin Availability Check
   if(InpCheckMargin)
   {
      ENUM_ORDER_TYPE orderType = isLong ? ORDER_TYPE_BUY : ORDER_TYPE_SELL;
      double marginRequired = 0.0;
      if(ObsOrderCalcMargin(orderType, _Symbol, outLots, entryPrice, marginRequired))
      {
         double freeMargin = AccountInfoDouble(ACCOUNT_MARGIN_FREE);
         ObsFreeMargin(freeMargin);
         if(marginRequired > freeMargin)
         {
            PrintFormat("Rejected: Insufficient margin. Required: %.2f, Free: %.2f %s",
                        marginRequired, freeMargin, AccountInfoString(ACCOUNT_CURRENCY));
            return ObsReject("INSUFFICIENT_MARGIN");
         }
      }
   }

   ObsRiskPass();
   return true;
}

//+------------------------------------------------------------------+
//| Helper: Check if EA already has an open position or pending order|
//+------------------------------------------------------------------+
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
//| Metadata Registry: Track initial SL/risk/volume per ticket       |
//+------------------------------------------------------------------+
int FindMetaIndex(ulong ticket)
{
   for(int i = 0; i < ArraySize(g_meta); i++)
      if(g_meta[i].ticket == ticket) return i;
   return -1;
}

void RegisterPositionMeta(ulong ticket, ulong magic, double entry, double sl, double lots)
{
   if(FindMetaIndex(ticket) >= 0) return;

   //--- v1.44: snapshot spread at registration so later cost/BE buffers use a stable
   //--- value instead of a possibly-spiking live spread.
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double sp  = ask - bid;
   if(sp < 0.0) sp = 0.0;

   int n = ArraySize(g_meta);
   ArrayResize(g_meta, n + 1);
   g_meta[n].ticket      = ticket;
   g_meta[n].magic       = magic;
   g_meta[n].entryPrice  = entry;
   g_meta[n].initialSL   = sl;
   g_meta[n].initialRisk = MathAbs(entry - sl);
   g_meta[n].initialLots = lots;
   g_meta[n].entrySpread = sp;
   g_meta[n].partialDone = false;
   g_meta[n].beDone      = false;
}

void CleanupClosedMeta()
{
   for(int i = ArraySize(g_meta) - 1; i >= 0; i--)
   {
      if(!PositionSelectByTicket(g_meta[i].ticket))
      {
         int last = ArraySize(g_meta) - 1;
         if(i < last) g_meta[i] = g_meta[last];
         ArrayResize(g_meta, last);
      }
   }
}

//+------------------------------------------------------------------+
//| Execution: Place Market or Limit Order after Risk & Spread checks|
//+------------------------------------------------------------------+
bool ExecuteScalpOrderCore(bool isLong, double slPrice, double tpPrice, double keyLevel, const string commentTag, ulong magicNumber)
{
   if(!UpgradeResearchContext() || magicNumber!=20261266) return ObsReject("RESEARCH_CONTEXT_OR_MAGIC");
   g_upg_attempts++;
   MqlTick quote={};
   if(!ObsReadQuote(_Symbol,quote)) return ObsReject("QUOTE_READ_FAILED");
   if(quote.bid<=0 || quote.ask<quote.bid) return ObsReject("INVALID_QUOTE");
   if(HasOpenPositionOrOrder(magicNumber)) return ObsReject("EXISTING_POSITION_OR_ORDER");

   double atrFill = 0.0;
   double atrFillBuf[];
   ArraySetAsSeries(atrFillBuf, true);
   if(CopyBuffer(g_hAtr, 0, 1, 1, atrFillBuf) == 1)
      atrFill = atrFillBuf[0];

   double ask = quote.ask;
   double bid = quote.bid;

   trade.SetExpertMagicNumber(magicNumber);
   trade.SetDeviationInPoints(InpSlippagePoints);

   uint filling = (uint)SymbolInfoInteger(_Symbol, SYMBOL_FILLING_MODE);
   if((filling & SYMBOL_FILLING_FOK) != 0)
      trade.SetTypeFilling(ORDER_FILLING_FOK);
   else if((filling & SYMBOL_FILLING_IOC) != 0)
      trade.SetTypeFilling(ORDER_FILLING_IOC);
   else
      trade.SetTypeFilling(ORDER_FILLING_RETURN);

   //--- Mode A: Instant Market Execution
   if(InpExecutionMode == EXEC_MARKET_ORDERS)
   {
      double entryPrice = isLong ? ask : bid;
      ObsGeometry(entryPrice,slPrice);
      if(isLong ? slPrice>=entryPrice : slPrice<=entryPrice)
         return ObsReject(isLong ? "BUY_STOP_NOT_BELOW_ENTRY" : "SELL_STOP_NOT_ABOVE_ENTRY");
      // Recompute structural TP from the current requested market entry, not pivot price.
      tpPrice=ComputeTakeProfit(isLong,entryPrice,slPrice,ComputeDailyPivots());

      //--- Phase 2: optional ATR minimum-SL floor widens SL before sizing/TP
      double slBefore = slPrice;
      slPrice = ApplySlAtrFloor(isLong, entryPrice, slPrice, atrFill);
      if(slPrice != slBefore)
      {
         TPivots pivMkt = ComputeDailyPivots();
         tpPrice = ComputeTakeProfit(isLong, entryPrice, slPrice, pivMkt);
      }

      double lots = 0.0;
      if(!EvaluateRiskAndSize(isLong, entryPrice, slPrice, lots))
         return ObsPropagateFailure();

      slPrice = NormalizeDouble(slPrice, _Digits);
      tpPrice = NormalizeDouble(tpPrice, _Digits);

      bool ok = isLong ? trade.Buy(lots, _Symbol, entryPrice, slPrice, tpPrice, commentTag)
                       : trade.Sell(lots, _Symbol, entryPrice, slPrice, tpPrice, commentTag);

      ObsTradeResult(ok,entryPrice,slPrice,tpPrice,lots);
      if(!ok || (trade.ResultRetcode() != TRADE_RETCODE_DONE && trade.ResultRetcode() != TRADE_RETCODE_PLACED))
      {
         PrintFormat("Order failed. Retcode=%d (%s)", trade.ResultRetcode(), trade.ResultRetcodeDescription());
         return ObsReject("MARKET_REQUEST_NOT_DONE_OR_PLACED");
      }

      for(int i = PositionsTotal() - 1; i >= 0; i--)
      {
         ulong ticket = PositionGetTicket(i);
         if(ticket == 0) continue;
         if(PositionGetString(POSITION_SYMBOL) == _Symbol &&
            (ulong)PositionGetInteger(POSITION_MAGIC) == magicNumber)
         {
            double actualOpen = PositionGetDouble(POSITION_PRICE_OPEN);
            double actualVol  = PositionGetDouble(POSITION_VOLUME);
            RegisterPositionMeta(ticket, magicNumber, actualOpen, slPrice, actualVol);
            break;
         }
      }
      return true;
   }

   //--- Mode B: Systematic Limit Orders
   if(InpExecutionMode == EXEC_LIMIT_ORDERS)
   {
      TPivots piv = ComputeDailyPivots();

      if(isLong)
      {
         //--- v1.44: entry reference shared with the signal stage (ResolveEntryReference)
         double limitPrice = NormalizeDouble(ResolveEntryReference(true, keyLevel, slPrice), _Digits);

         slPrice = ApplySlAtrFloor(true, limitPrice, slPrice, atrFill);
         ObsGeometry(limitPrice,slPrice);

         if(limitPrice <= slPrice)
            return ObsReject("BUY_STOP_NOT_BELOW_ENTRY");

         double lots = 0.0;
         if(!EvaluateRiskAndSize(true, limitPrice, slPrice, lots))
            return ObsPropagateFailure();

         double calcTP = ComputeTakeProfit(true, limitPrice, slPrice, piv);
         slPrice = NormalizeDouble(slPrice, _Digits);
         calcTP  = NormalizeDouble(calcTP, _Digits);

         if(ObsBuyLimit(lots, limitPrice, _Symbol, slPrice, calcTP, ORDER_TIME_GTC, 0, commentTag))
         {
            PrintFormat("SUCCESS: Systematic Buy Limit placed @ %.2f | Lots: %.2f | SL: %.2f | TP: %.2f",
                        limitPrice, lots, slPrice, calcTP);
            return true;
         }
         else
         {
            PrintFormat("FAILED: Buy Limit placement rejected. Retcode=%d", trade.ResultRetcode());
            return ObsReject("BUY_LIMIT_REQUEST_FALSE");
         }
      }
      else
      {
         //--- v1.44: entry reference shared with the signal stage (ResolveEntryReference)
         double limitPrice = NormalizeDouble(ResolveEntryReference(false, keyLevel, slPrice), _Digits);

         slPrice = ApplySlAtrFloor(false, limitPrice, slPrice, atrFill);
         ObsGeometry(limitPrice,slPrice);

         if(limitPrice >= slPrice)
            return ObsReject("SELL_STOP_NOT_ABOVE_ENTRY");

         double lots = 0.0;
         if(!EvaluateRiskAndSize(false, limitPrice, slPrice, lots))
            return ObsPropagateFailure();

         double calcTP = ComputeTakeProfit(false, limitPrice, slPrice, piv);
         slPrice = NormalizeDouble(slPrice, _Digits);
         calcTP  = NormalizeDouble(calcTP, _Digits);

         if(ObsSellLimit(lots, limitPrice, _Symbol, slPrice, calcTP, ORDER_TIME_GTC, 0, commentTag))
         {
            PrintFormat("SUCCESS: Systematic Sell Limit placed @ %.2f | Lots: %.2f | SL: %.2f | TP: %.2f",
                        limitPrice, lots, slPrice, calcTP);
            return true;
         }
         else
         {
            PrintFormat("FAILED: Sell Limit placement rejected. Retcode=%d", trade.ResultRetcode());
            return ObsReject("SELL_LIMIT_REQUEST_FALSE");
         }
      }
   }

   return ObsReject("UNSUPPORTED_EXECUTION_MODE");
}

bool ExecuteScalpOrder(bool isLong,double slPrice,double tpPrice,double keyLevel,
                       const string commentTag,ulong magicNumber)
{
   ObsAttemptBegin(isLong,keyLevel,slPrice,tpPrice);
   bool returned=ExecuteScalpOrderCore(isLong,slPrice,tpPrice,keyLevel,commentTag,magicNumber);
   ObsAttemptEnd(returned,g_pendTries);
   return returned;
}

//+------------------------------------------------------------------+
//| Auto-Cancel Unfilled Limit Orders If Price Reaches X R Away      |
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
      double oneR  = MathAbs(entry - sl);
      if(oneR <= _Point) continue;

      // Cancel Buy Limit if market runs away upwards >= 1.0R without filling
      if(type == ORDER_TYPE_BUY_LIMIT)
      {
         double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
         if(ask >= entry + (oneR * InpCancelLimitAtRR))
         {
            trade.SetExpertMagicNumber(m);
            if(trade.OrderDelete(ticket))
               PrintFormat("Auto-cancelled unfilled BuyLimit #%I64u: Target %.1fR reached at %.2f without fill.",
                           ticket, InpCancelLimitAtRR, ask);
            else
               PrintFormat("Auto-cancel of BuyLimit #%I64u failed. Retcode=%d (%s)",
                           ticket, trade.ResultRetcode(), trade.ResultRetcodeDescription());
         }
      }
      // Cancel Sell Limit if market runs away downwards >= 1.0R without filling
      else if(type == ORDER_TYPE_SELL_LIMIT)
      {
         double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
         if(bid <= entry - (oneR * InpCancelLimitAtRR))
         {
            trade.SetExpertMagicNumber(m);
            if(trade.OrderDelete(ticket))
               PrintFormat("Auto-cancelled unfilled SellLimit #%I64u: Target %.1fR reached at %.2f without fill.",
                           ticket, InpCancelLimitAtRR, bid);
            else
               PrintFormat("Auto-cancel of SellLimit #%I64u failed. Retcode=%d (%s)",
                           ticket, trade.ResultRetcode(), trade.ResultRetcodeDescription());
         }
      }
   }
}

//+------------------------------------------------------------------+
//| Trade Management: Rule 4 - Close half at 1:1 R:R + BE + Trail    |
//+------------------------------------------------------------------+
void ManageOpenPositions()
{
   //--- v1.46: optional simple 1R engine (port of the supplied snippet).
   if(InpManageMode == MGMT_SIMPLE_1R)
   {
      ManageOpenPositionsSimple();
      return;
   }

   CleanupClosedMeta();

   double atrBuf[];
   ArraySetAsSeries(atrBuf, true);
   double atrVal = 0.0;
   if(CopyBuffer(g_hAtr, 0, 1, 1, atrBuf) == 1)
      atrVal = atrBuf[0];

   long stopsLevel  = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   long freezeLevel = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_FREEZE_LEVEL);
   double minBrokerDist = MathMax((stopsLevel > 0 ? stopsLevel * _Point : _Point),
                                  (freezeLevel > 0 ? freezeLevel * _Point : _Point));

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double spread = ask - bid;
   if(spread < 0.0) spread = 0.0;

   //--- Phase 2: optional ATR-scaled breakeven buffer (0 = point buffer, v1.41 behaviour)
   double beBuf = (InpBeBufferAtrMult > 0.0 && atrVal > 0.0)
                  ? (InpBeBufferAtrMult * atrVal)
                  : (InpBeBufferPoints * _Point);

   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;

      ulong posMagic = (ulong)PositionGetInteger(POSITION_MAGIC);
      bool isTargetMagic = (posMagic == InpMagicAuto) || (InpManageManualTrades && posMagic == InpMagicManual);
      if(!isTargetMagic) continue;

      double openPrice = PositionGetDouble(POSITION_PRICE_OPEN);
      double curSL     = PositionGetDouble(POSITION_SL);
      double curTP     = PositionGetDouble(POSITION_TP);
      double curVol    = PositionGetDouble(POSITION_VOLUME);
      long   posType   = PositionGetInteger(POSITION_TYPE);
      bool   isLong    = (posType == POSITION_TYPE_BUY);

      int idx = FindMetaIndex(ticket);
      if(idx < 0)
      {
         //--- No-SL fallback guard: without a valid SL we cannot derive risk geometry
         if(curSL <= 0.0)
         {
            PrintFormat("Position #%I64u has no SL; skipping management until SL is set.", ticket);
            continue;
         }
         RegisterPositionMeta(ticket, posMagic, openPrice, curSL, curVol);
         idx = FindMetaIndex(ticket);
      }

      double riskDist = (idx >= 0 && g_meta[idx].initialRisk > _Point)
                        ? g_meta[idx].initialRisk
                        : MathAbs(openPrice - curSL);
      if(riskDist <= _Point) continue;

      double curPrice = isLong ? bid : ask;

      //--- v1.44: stabilise the cost buffer with the entry-time spread snapshot
      //--- (optionally capped) so a one-tick spread spike cannot delay BE/trail.
      double entrySpread = (idx >= 0 && g_meta[idx].entrySpread > 0.0) ? g_meta[idx].entrySpread : spread;
      double costSpread  = entrySpread;
      if(InpMaxSpreadPointsCost > 0.0)
         costSpread = MathMin(costSpread, InpMaxSpreadPointsCost * _Point);

      double minSafeDist = MathMax(minBrokerDist, costSpread + beBuf);

      double costBuffer  = costSpread + beBuf;
      double costOffset  = InpEnsureNetProfit ? costBuffer : 0.0;
      double triggerDist = (riskDist * InpPartialTriggerRR) + costOffset;

      double reachedMilestone = isLong ? (curPrice >= openPrice + triggerDist)
                                       : (curPrice <= openPrice - triggerDist);

      double beTriggerDist    = (riskDist * InpBeTriggerRR) + costOffset;
      double reachedBeTrigger = isLong ? (curPrice >= openPrice + beTriggerDist)
                                       : (curPrice <= openPrice - beTriggerDist);

      //--- v1.44: trailing has its own start threshold, decoupled from the 1R partial.
      double trailStartRR     = (InpTrailStartRR > 0.0) ? InpTrailStartRR : InpBeTriggerRR;
      double trailTriggerDist = (riskDist * trailStartRR) + costOffset;
      double reachedTrailStart = isLong ? (curPrice >= openPrice + trailTriggerDist)
                                        : (curPrice <= openPrice - trailTriggerDist);

      //--- Rule 4: At 1:1 R:R milestone, close 50% (half) volume
      if(InpUsePartial && reachedMilestone && (idx < 0 || !g_meta[idx].partialDone))
      {
         double minLot   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
         double closeVol = NormalizeVolume(curVol * (InpPartialClosePct / 100.0));

         //--- v1.44: floor the partial to the broker minimum lot when the position is
         //--- large enough to split, so a 50% split never silently skips on small lots.
         if(closeVol < minLot && curVol >= 2.0 * minLot)
            closeVol = minLot;
         double remVol = NormalizeVolume(curVol - closeVol);

         if(closeVol >= minLot && remVol >= minLot)
         {
            trade.SetExpertMagicNumber(posMagic);
            if(trade.PositionClosePartial(ticket, closeVol) &&
               (trade.ResultRetcode()==TRADE_RETCODE_DONE || trade.ResultRetcode()==TRADE_RETCODE_DONE_PARTIAL))
            {
               if(idx >= 0) { g_meta[idx].partialDone = true; g_upg_partial_requests_done++; }
               PrintFormat("Position #%I64u: Partial closed %.2f lots (%.0f%%) at 1:1 R:R milestone.",
                           ticket, closeVol, InpPartialClosePct);

               if(PositionSelectByTicket(ticket))
               {
                  curVol = PositionGetDouble(POSITION_VOLUME);
                  curSL  = PositionGetDouble(POSITION_SL);
               }
            }
            else
            {
               PrintFormat("Position #%I64u: Partial close failed. Retcode=%d (%s)",
                           ticket, trade.ResultRetcode(), trade.ResultRetcodeDescription());
            }
         }
         else if(idx >= 0)
         {
            g_meta[idx].partialDone = true;
            PrintFormat("Position #%I64u: Partial skipped - closable %.2f / remaining %.2f below min lot %.2f.",
                        ticket, closeVol, remVol, minLot);
         }
      }

      //--- Rule 4: Move SL to Cost-Buffered Breakeven
      if(InpUseBreakeven && reachedBeTrigger && (idx < 0 || !g_meta[idx].beDone))
      {
         double newBE = isLong ? NormalizeDouble(openPrice + costBuffer, _Digits)
                               : NormalizeDouble(openPrice - costBuffer, _Digits);

         bool needBeUpdate = isLong ? (curSL < newBE - _Point)
                                    : (curSL == 0.0 || curSL > newBE + _Point);

         bool validDistance = isLong ? (curPrice - newBE >= minBrokerDist)
                                     : (newBE - curPrice >= minBrokerDist);

         if(needBeUpdate && validDistance)
         {
            trade.SetExpertMagicNumber(posMagic);
            if(trade.PositionModify(ticket, newBE, curTP) && trade.ResultRetcode()==TRADE_RETCODE_DONE)
            {
               if(idx >= 0) g_meta[idx].beDone = true;
               curSL = newBE; g_cntBeMod++;
               PrintFormat("Position #%I64u: SL moved to Breakeven+Costs (%.5f).", ticket, newBE);
            }
         }
      }

      //--- Trail remaining runner using ATR trailing stop (start decoupled from partial)
      if(InpUseTrail && reachedTrailStart && atrVal > 0.0 && idx>=0 &&
         g_meta[idx].partialDone && g_meta[idx].beDone &&
         MathAbs(curVol-g_meta[idx].initialLots*0.5)<=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP)*1e-6)
      {
         double trailDist = atrVal * InpTrailAtrMult;
         double minStep   = InpTrailStepPoints * _Point;

         if(isLong)
         {
            double candidateSL = NormalizeDouble(curPrice - trailDist, _Digits);
            if(candidateSL >= curSL + minStep && (curPrice - candidateSL) >= minSafeDist)
            {
               trade.SetExpertMagicNumber(posMagic);
               if(trade.PositionModify(ticket, candidateSL, curTP) && trade.ResultRetcode()==TRADE_RETCODE_DONE)
               {
                  curSL = candidateSL; g_cntTrailMod++;
               }
            }
         }
         else
         {
            double candidateSL = NormalizeDouble(curPrice + trailDist, _Digits);
            if((curSL == 0.0 || candidateSL <= curSL - minStep) && (candidateSL - curPrice) >= minSafeDist)
            {
               trade.SetExpertMagicNumber(posMagic);
               if(trade.PositionModify(ticket, candidateSL, curTP) && trade.ResultRetcode()==TRADE_RETCODE_DONE)
               {
                  curSL = candidateSL; g_cntTrailMod++;
               }
            }
         }
      }
   }
}

//+------------------------------------------------------------------+
//| Trade Management: Simple 1R partial + flat fee-buffer BE         |
//|   Port of the supplied snippet. At TriggerR the SL is moved to   |
//|   entry +/- fee buffer AND PartialClosePct of the volume is       |
//|   closed, using step-floored volume with a min-lot guard.        |
//|   Fires once per position (tracked via the metadata registry).   |
//+------------------------------------------------------------------+
void ManageOpenPositionsSimple()
{
   CleanupClosedMeta();

   double point      = _Point;
   double step       = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double minVol     = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   long   stopsLevel = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   double minDist    = (stopsLevel > 0 ? stopsLevel * point : point);

   for(int i = PositionsTotal() - 1; i >= 0; i--)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0) continue;
      if(!PositionSelectByTicket(ticket)) continue;
      if(PositionGetString(POSITION_SYMBOL) != _Symbol) continue;

      ulong posMagic = (ulong)PositionGetInteger(POSITION_MAGIC);
      bool isTargetMagic = (posMagic == InpMagicAuto) || (InpManageManualTrades && posMagic == InpMagicManual);
      if(!isTargetMagic) continue;

      long   type  = PositionGetInteger(POSITION_TYPE);
      double entry = PositionGetDouble(POSITION_PRICE_OPEN);
      double sl    = PositionGetDouble(POSITION_SL);
      double tp    = PositionGetDouble(POSITION_TP);
      double vol   = PositionGetDouble(POSITION_VOLUME);

      if(sl == 0.0) continue; // Skip trades without initial SL

      int idx = FindMetaIndex(ticket);
      if(idx < 0)
      {
         RegisterPositionMeta(ticket, posMagic, entry, sl, vol);
         idx = FindMetaIndex(ticket);
      }

      bool   isLong    = (type == POSITION_TYPE_BUY);
      double curPrice  = isLong ? SymbolInfoDouble(_Symbol, SYMBOL_BID)
                                : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      double oneR      = isLong ? (entry - sl) : (sl - entry);
      if(oneR <= 0.0) continue;

      bool reached = isLong ? (curPrice >= entry + (oneR * InpPartialTriggerRR))
                            : (curPrice <= entry - (oneR * InpPartialTriggerRR));
      if(!reached) continue;

      //--- Move SL to entry +/- fee buffer (once)
      if(idx < 0 || !g_meta[idx].beDone)
      {
         double newSL = isLong ? NormalizeDouble(entry + (InpBeBufferPoints * point), _Digits)
                               : NormalizeDouble(entry - (InpBeBufferPoints * point), _Digits);
         bool improves  = isLong ? (sl == 0.0 || sl < newSL - point) : (sl == 0.0 || sl > newSL + point);
         bool farEnough = isLong ? (curPrice - newSL >= minDist) : (newSL - curPrice >= minDist);

         if(improves && farEnough)
         {
            trade.SetExpertMagicNumber(posMagic);
            if(trade.PositionModify(ticket, newSL, tp))
            {
               if(idx >= 0) g_meta[idx].beDone = true;
               g_cntBeMod++;
               PrintFormat("[Simple] #%I64u SL -> fee-buffer breakeven %.5f.", ticket, newSL);
            }
            else
               PrintFormat("[Simple] #%I64u SL modify failed. Retcode=%d (%s).",
                           ticket, trade.ResultRetcode(), trade.ResultRetcodeDescription());
         }
      }

      //--- Close PartialClosePct of the volume (once), step-floored, min-lot guarded
      if(idx < 0 || !g_meta[idx].partialDone)
      {
         double closeVol = NormalizeDouble(MathFloor((vol * (InpPartialClosePct / 100.0)) / step) * step, 2);
         double remVol   = NormalizeDouble(vol - closeVol, 2);

         if(closeVol >= minVol && remVol >= minVol)
         {
            trade.SetExpertMagicNumber(posMagic);
            if(trade.PositionClosePartial(ticket, closeVol) &&
               (trade.ResultRetcode()==TRADE_RETCODE_DONE || trade.ResultRetcode()==TRADE_RETCODE_DONE_PARTIAL))
            {
               if(idx >= 0) g_meta[idx].partialDone = true;
               PrintFormat("[Simple] #%I64u partial closed %.2f lots (%.0f%%).",
                           ticket, closeVol, InpPartialClosePct);
            }
            else
               PrintFormat("[Simple] #%I64u partial close failed. Retcode=%d (%s).",
                           ticket, trade.ResultRetcode(), trade.ResultRetcodeDescription());
         }
         else if(idx >= 0)
         {
            g_meta[idx].partialDone = true; // position too small to split; do not retry
            PrintFormat("[Simple] #%I64u partial skipped - closable %.2f / remaining %.2f below min lot %.2f.",
                        ticket, closeVol, remVol, minVol);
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
   MqlRates rates[];
   ArraySetAsSeries(rates, true);
   if(CopyRates(_Symbol, g_execTf, 1, InpSwingLookback, rates) < InpSwingLookback)
   {
      Print("Failed to copy rates for manual trade trigger.");
      return;
   }

   //--- v1.44 (optional): enforce the Rule 1-3 confluence gate on manual entries.
   //--- Off by default so the buttons can still be used for discretionary overrides.
   if(InpGateManualTrades)
   {
      double ema21[], ema55[], ema100[], rsi[];
      ArraySetAsSeries(ema21, true);
      ArraySetAsSeries(ema55, true);
      ArraySetAsSeries(ema100, true);
      ArraySetAsSeries(rsi, true);

      if(CopyBuffer(g_hEmaFast, 0, 1, 1, ema21)  < 1 ||
         CopyBuffer(g_hEmaMid,  0, 1, 1, ema55)  < 1 ||
         CopyBuffer(g_hEmaSlow, 0, 1, 1, ema100) < 1 ||
         CopyBuffer(g_hRsi,     0, 1, 1, rsi)    < 1)
      {
         Print("Manual trade blocked: indicator data unavailable for confluence gate.");
         return;
      }

      if(!Passes1HTrend(isLong) ||
         !PassesEmaAlignment(isLong, ema21[0], ema55[0], ema100[0]) ||
         !PassesRsiRange(isLong, rsi[0]))
      {
         PrintFormat("Manual %s blocked by Rule 1-3 confluence gate.", isLong ? "BUY" : "SELL");
         return;
      }
   }

   double extPrice = isLong ? rates[0].low : rates[0].high;
   for(int i = 0; i < InpSwingLookback; i++)
   {
      if(isLong)
      {
         if(rates[i].low < extPrice) extPrice = rates[i].low;
      }
      else
      {
         if(rates[i].high > extPrice) extPrice = rates[i].high;
      }
   }

   TPivots piv = ComputeDailyPivots();
   double sl = isLong ? (extPrice - InpSlBufferPoints * _Point)
                      : (extPrice + InpSlBufferPoints * _Point);
   double entry = isLong ? SymbolInfoDouble(_Symbol, SYMBOL_ASK)
                         : SymbolInfoDouble(_Symbol, SYMBOL_BID);
   double tp = ComputeTakeProfit(isLong, entry, sl, piv);

   ExecuteScalpOrder(isLong, sl, tp, extPrice, "MAN_PIVOT_RSI", InpMagicManual);
}

//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
// v1.488 research-only rules. No live execution or manual-entry route.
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
   MqlTick tick={};
   if(!SymbolInfoTick(_Symbol,tick) || tick.bid<=0 || tick.ask<tick.bid) return 0;
   return NormalizeDouble(isLong ? tick.ask : tick.bid,_Digits);
}

bool RecoveryCross(bool buy,double previous,double closed)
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

int OnInit()
{
   if(!UpgradeResearchContext() || InpTimeframe!=PERIOD_M5 || !InpAutoEntry ||
      InpExecutionMode!=EXEC_MARKET_ORDERS || !InpRequireRsiDiv ||
      !InpRequirePivot || !InpRequireEmaAlign || !InpRequireRsiRange ||
      !InpRequire1HTrend || InpExp5Enable || !InpUsePartial ||
      !InpUseBreakeven || !InpUseTrail || InpManageMode!=MGMT_ADVANCED ||
      InpPartialClosePct!=50.0 || InpPartialTriggerRR!=1.0 ||
      InpBeTriggerRR!=1.0 || InpTrailStartRR!=1.0 || InpEnsureNetProfit ||
      InpMinSlAtrMult!=0.0 || InpManageManualTrades ||
      AccountInfoInteger(ACCOUNT_MARGIN_MODE)!=ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
      return INIT_PARAMETERS_INCORRECT;
   if(InpRetryFailedSignals || InpMaxSignalTries!=1 || InpTrendTf!=PERIOD_H1 ||
      InpTrendEmaLen!=50 || InpTrendUse3Ema || InpEmaFast!=21 || InpEmaMid!=55 ||
      InpEmaSlow!=100 || InpRsiPeriod!=14 || InpRiskPct!=0.5 ||
      InpMaxSpreadToSL!=12.0 || InpAtrPeriod!=14 || InpTrailAtrMult!=2.0)
      return INIT_PARAMETERS_INCORRECT;
   if(!IndicatorRuleSelfTest() || !UpgradeSplitSelfTest()) return INIT_FAILED;
   Print("INDICATOR_MARKET_1.490 SELFTEST PASS cases=5 route=DIVERGENCE session=BROKER_ALL_HOURS");
   g_autoEnabled = InpAutoEntry;

   //--- v1.44: resolve PERIOD_CURRENT explicitly so every timeframe reference is concrete.
   g_execTf = (InpTimeframe == PERIOD_CURRENT) ? (ENUM_TIMEFRAMES)_Period : InpTimeframe;

   //--- Rule 1 expects the trend timeframe to be same/higher than the execution timeframe.
   if(PeriodSeconds(InpTrendTf) < PeriodSeconds(g_execTf))
      PrintFormat("WARNING: InpTrendTf (%s) is lower than the execution timeframe (%s). "
                  "Rule 1 expects the trend filter to be the same or higher timeframe.",
                  EnumToString(InpTrendTf), EnumToString(g_execTf));

   g_hTrendEma = iMA(_Symbol, InpTrendTf,   InpTrendEmaLen, 0, MODE_EMA, PRICE_CLOSE);
   //--- v1.46 Rule 1 (alt): H1 3-EMA stack on the trend timeframe
   g_hTrendEmaFast = iMA(_Symbol, InpTrendTf, InpEmaFast, 0, MODE_EMA, PRICE_CLOSE);
   g_hTrendEmaMid  = iMA(_Symbol, InpTrendTf, InpEmaMid,  0, MODE_EMA, PRICE_CLOSE);
   g_hTrendEmaSlow = iMA(_Symbol, InpTrendTf, InpEmaSlow, 0, MODE_EMA, PRICE_CLOSE);
   g_hEmaFast  = iMA(_Symbol, g_execTf, InpEmaFast,     0, MODE_EMA, PRICE_CLOSE);
   g_hEmaMid   = iMA(_Symbol, g_execTf, InpEmaMid,      0, MODE_EMA, PRICE_CLOSE);
   g_hEmaSlow  = iMA(_Symbol, g_execTf, InpEmaSlow,     0, MODE_EMA, PRICE_CLOSE);
   g_hRsi      = iRSI(_Symbol, g_execTf, InpRsiPeriod,   PRICE_CLOSE);
   g_hAtr      = iATR(_Symbol, g_execTf, InpAtrPeriod);
   g_hAtrD1    = iATR(_Symbol, PERIOD_D1, InpAtrPeriod);   // v1.48: dead-zone gate

   //--- EXP5 research: H1 slope / RSI handles, created only when the toggle is on
   if(InpExp5Enable)
   {
      g_hExp5Ema = iMA(_Symbol, InpTrendTf, InpExp5EmaLen, 0, MODE_EMA, PRICE_CLOSE);
      g_hExp5Rsi = iRSI(_Symbol, InpTrendTf, InpExp5RsiPeriod, PRICE_CLOSE);
      if(g_hExp5Ema == INVALID_HANDLE || g_hExp5Rsi == INVALID_HANDLE)
      {
         Print("EXP5: failed to create H1 slope/RSI handles.");
         return INIT_FAILED;
      }
      PrintFormat("EXP5 v1.483 filter ON: %s EMA%d slope over %d closed bar(s) + RSI%d dead-zone %.1f-%.1f",
                  EnumToString(InpTrendTf), InpExp5EmaLen, InpExp5SlopeBars, InpExp5RsiPeriod,
                  50.0 - InpExp5RsiDeadZone, 50.0 + InpExp5RsiDeadZone);
   }

   if(g_hTrendEma == INVALID_HANDLE || g_hTrendEmaFast == INVALID_HANDLE ||
      g_hTrendEmaMid == INVALID_HANDLE || g_hTrendEmaSlow == INVALID_HANDLE ||
      g_hEmaFast == INVALID_HANDLE  || g_hEmaMid == INVALID_HANDLE ||
      g_hEmaSlow == INVALID_HANDLE  || g_hRsi == INVALID_HANDLE ||
      g_hAtr == INVALID_HANDLE ||
      g_hAtrD1 == INVALID_HANDLE)
   {
      Print("Failed to initialize indicator handles.");
      return INIT_FAILED;
   }

   datetime t[];
   ArraySetAsSeries(t, true);
   if(CopyTime(_Symbol, g_execTf, 0, 1, t) > 0)
      g_lastBarTime = t[0];

   if(!MQLInfoInteger(MQL_TESTER))
      CreatePanelButtons();

   return INIT_SUCCEEDED;
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
//--- SpecB EXP5 v1.483 measurement-only counters (no behavioural effect) --------
long g_cntTrailMod = 0;   // successful ATR runner-trail SL modifications
long g_cntBeMod    = 0;   // successful breakeven SL modifications
long g_cntSltpReq  = 0;   // TRADE_ACTION_SLTP requests seen by OnTradeTransaction

void OnDeinit(const int reason)
{
   if(!MQLInfoInteger(MQL_TESTER)) return;
   ObsFinish(g_upg_signals,g_upg_attempts);
   PrintFormat("PIVOT_ONLY_V1 signals=%I64d submission_attempts=%I64d partial_requests_done=%I64d physical_release=NOT_PROVEN_IN_TESTER",
      g_upg_signals,g_upg_attempts,g_upg_partial_requests_done);
   PrintFormat("SpecB EXP5 v1.483 modify audit: trail_mod=%I64d be_mod=%I64d sltp_requests=%I64d",
               g_cntTrailMod, g_cntBeMod, g_cntSltpReq);
   if(g_hTrendEma != INVALID_HANDLE) IndicatorRelease(g_hTrendEma);
   if(g_hTrendEmaFast != INVALID_HANDLE) IndicatorRelease(g_hTrendEmaFast);
   if(g_hTrendEmaMid  != INVALID_HANDLE) IndicatorRelease(g_hTrendEmaMid);
   if(g_hTrendEmaSlow != INVALID_HANDLE) IndicatorRelease(g_hTrendEmaSlow);
   if(g_hEmaFast  != INVALID_HANDLE) IndicatorRelease(g_hEmaFast);
   if(g_hEmaMid   != INVALID_HANDLE) IndicatorRelease(g_hEmaMid);
   if(g_hEmaSlow  != INVALID_HANDLE) IndicatorRelease(g_hEmaSlow);
   if(g_hRsi      != INVALID_HANDLE) IndicatorRelease(g_hRsi);
   if(g_hAtr      != INVALID_HANDLE) IndicatorRelease(g_hAtr);
   if(g_hAtrD1    != INVALID_HANDLE) IndicatorRelease(g_hAtrD1);
   if(g_hExp5Ema != INVALID_HANDLE) IndicatorRelease(g_hExp5Ema);
   if(g_hExp5Rsi != INVALID_HANDLE) IndicatorRelease(g_hExp5Rsi);
   PrintFormat("EXP5 v1.483 filter summary: blocked_by_H1_slope_or_deadzone=%I64d", g_exp5Blocks);

   ObjectDelete(0, BTN_AUTO);
   ObjectDelete(0, BTN_BUY);
   ObjectDelete(0, BTN_SELL);
   ChartRedraw(0);
}

//+------------------------------------------------------------------+
//| Expert chart event function                                      |
//+------------------------------------------------------------------+


//+------------------------------------------------------------------+
//| Auto-Entry: detect on new bar, execute with deferred commit      |
//|   v1.44: g_lastDivTime is only set once the broker accepts the    |
//|   order/position. A rejected entry (spread, margin, retcode) is   |
//|   retried a bounded number of times within the same signal bar.   |
//+------------------------------------------------------------------+
void ProcessAutoEntry()
{
   if(!UpgradeResearchContext()) return;
   if(!g_autoEnabled) return;
   // Advance bar clock even while occupied: never enter late after a mid-bar exit.
   bool firstTickOfBar=IsNewBar();

   //--- v1.48: daily dead-zone gate (blocks fresh detection only; open trades still managed)
   bool gateOk = UpdateDailyGate();

   //--- Nothing to do while a position or order already exists for the auto magic.
   if(HasOpenPositionOrOrder(InpMagicAuto))
   {
      if(g_pendActive)
      {
         ObsSignalEnd("EXISTING_POSITION_OR_ORDER");
         g_lastDivTime = g_pendBarTime;   // the live order consumed this signal bar
         g_pendActive  = false;
      }
      return;
   }

   //--- Drop a pending signal once its forming bar has closed without a fill.
   datetime curForm = GetCurrentBarTime();
   if(g_pendActive && (curForm == 0 || curForm != g_lastBarTime))
   {
      ObsSignalEnd("SIGNAL_BAR_EXPIRED");
      g_pendActive = false;
   }

   //--- Fresh detection, once per new bar.
   if(!g_pendActive && gateOk && firstTickOfBar)
   {
      bool     isLong = false;
      double   sl = 0.0, tp = 0.0, lvl = 0.0;
      datetime sigBar = 0;

      int sig = CheckConfluenceSignal(isLong, sl, tp, lvl, sigBar);
      string tag = "P1490_DIV_MARKET";

      if(sig != 0)
      {
         g_upg_signals++;
         ObsSignalStart(g_upg_signals,sigBar,isLong,lvl,sl,tp);
         PrintFormat("PIVOT_ONLY_SIGNAL bar=%s side=%s pivot=%.8f sl=%.8f tp=%.8f",
            TimeToString(sigBar),isLong ? "BUY" : "SELL",lvl,sl,tp);
         g_pendActive    = true;
         g_pendIsLong    = isLong;
         g_pendSL        = sl;
         g_pendTP        = tp;
         g_pendLevel     = lvl;
         g_pendBarTime   = sigBar;
         g_pendTag       = tag;
         g_pendTries     = 0;
         g_pendLastTryMs = 0;
      }
   }

   if(!g_pendActive) return;

   //--- Throttle retries so a transient rejection cannot spam attempts/logs.
   //--- In the tester use modelled time (wall clock runs too fast to throttle).
   ulong nowMs = MQLInfoInteger(MQL_TESTER) ? ((ulong)TimeCurrent() * 1000) : (ulong)GetTickCount();
   if(g_pendTries > 0 && InpSignalRetryDelayMs > 0 &&
      (nowMs - g_pendLastTryMs) < (ulong)InpSignalRetryDelayMs)
      return;

   g_pendTries++;
   g_pendLastTryMs = nowMs;

   bool accepted = ExecuteScalpOrder(g_pendIsLong, g_pendSL, g_pendTP, g_pendLevel, g_pendTag, InpMagicAuto);
   if(accepted || HasOpenPositionOrOrder(InpMagicAuto))
   {
      ObsSignalEnd(accepted ? "RETURN_TRUE" : "EXISTING_ORDER_OR_POSITION");
      g_lastDivTime = g_pendBarTime;   // consume the signal bar only after success
      g_pendActive  = false;
      return;
   }

   int maxTries = MathMax(1, InpMaxSignalTries);
   if(!InpRetryFailedSignals || g_pendTries >= maxTries)
   {
      ObsSignalEnd("RETRIES_CONSUMED");
      //--- Fail-closed: mark the bar consumed so we stop retrying this signal.
      g_lastDivTime = g_pendBarTime;
      g_pendActive  = false;
   }
}

//+------------------------------------------------------------------+
//| Expert tick function                                             |
//+------------------------------------------------------------------+
void OnTick()
{
   if(!UpgradeResearchContext()) return;
   // 1. Manage pending limit orders (Auto-Cancel)
   ManagePendingLimits();

   // 2. Manage open positions (Rule 4: 1:1 R:R 50% partial + BE buffer + ATR trail)
   ManageOpenPositions();

   // 3. Automated signal detection + deferred-commit execution
   ProcessAutoEntry();
}
//+------------------------------------------------------------------+

//+------------------------------------------------------------------+
//| Measurement hook: count SL/TP order-modify requests.              |
//| Purely observational; it never changes any trade decision.        |
//+------------------------------------------------------------------+
void OnTradeTransaction(const MqlTradeTransaction &trans,
                        const MqlTradeRequest    &request,
                        const MqlTradeResult     &result)
{
   if(trans.type == TRADE_TRANSACTION_REQUEST && request.action == TRADE_ACTION_SLTP)
      g_cntSltpReq++;
}
