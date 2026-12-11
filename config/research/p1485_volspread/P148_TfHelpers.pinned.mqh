//+------------------------------------------------------------------+
//|                                              P148_TfHelpers.mqh  |
//|  Timeframe-explicit, closed-bar-only research helpers (M15/M5).  |
//|                                                                  |
//|  Contract                                                        |
//|  --------                                                        |
//|  * Every filter reads COMPLETED bars only. shift < 1 is rejected  |
//|    (fail-closed): the forming bar is never used for a signal.     |
//|  * Indicator handles are cached per (symbol, tf, parameters) and  |
//|    released by TfHelperReleaseAll() from OnDeinit. No handle is   |
//|    created on a per-tick basis.                                   |
//|  * atr <= 0, point <= 0, INVALID_HANDLE and short CopyRates /     |
//|    CopyBuffer results all fail closed (function returns false).   |
//|  * A filter that runs correctly but REJECTS returns true with     |
//|    pass_out = false, so a caller can separate "no data" from      |
//|    "decided no". A false return means "could not evaluate".       |
//|                                                                  |
//|  Consumer: Experts\Research_Releases\P148_SpecA\v1_484\           |
//|            P148_TfGateFixture_v1484.mq5                           |
//+------------------------------------------------------------------+
#ifndef __P148_TFHELPERS_MQH__
#define __P148_TFHELPERS_MQH__

#define P148_TFHELP_CACHE_MAX   8     // concurrent (symbol,tf,params) cache slots
#define P148_TFHELP_SLOTS       3     // counter buckets: 0=PERIOD_M15, 1=PERIOD_M5, 2=other

//+------------------------------------------------------------------+
//| Counter buckets (per timeframe)                                   |
//+------------------------------------------------------------------+
long g_tf_eval[P148_TFHELP_SLOTS];           // gate evaluations started
long g_tf_metric_ok[P148_TFHELP_SLOTS];      // GetCandleMetricsTf succeeded
long g_tf_skip_shift[P148_TFHELP_SLOTS];     // rejected: shift < 1 or bad parameter
long g_tf_invalid_point[P148_TFHELP_SLOTS];  // rejected: point <= 0
long g_tf_invalid_handle[P148_TFHELP_SLOTS]; // rejected: handle could not be created
long g_tf_copy_failed[P148_TFHELP_SLOTS];    // rejected: CopyRates / CopyBuffer too short
long g_tf_low_atr[P148_TFHELP_SLOTS];        // rejected: atr <= 0 or atr < min_atr_price
long g_tf_low_range[P148_TFHELP_SLOTS];      // rejected: range < min_range_to_atr * atr
long g_tf_high_range[P148_TFHELP_SLOTS];     // rejected: range > max_range_to_atr * atr
long g_tf_vol_pass[P148_TFHELP_SLOTS];       // volatility filter passed
long g_tf_trend_up[P148_TFHELP_SLOTS];       // fast > mid > slow
long g_tf_trend_down[P148_TFHELP_SLOTS];     // fast < mid < slow
long g_tf_trend_flat[P148_TFHELP_SLOTS];     // no stack order
long g_tf_rsi_ok[P148_TFHELP_SLOTS];         // rsi inside [rsi_min, rsi_max]
long g_tf_lookahead[P148_TFHELP_SLOTS];      // bar consumed was NOT closed at read time
long g_tf_bar_backwards[P148_TFHELP_SLOTS];  // consumed bar older than the previous read
long g_tf_last_bar_time[P148_TFHELP_SLOTS];  // server time of the last consumed bar

//+------------------------------------------------------------------+
//| Map a timeframe to its counter bucket                             |
//+------------------------------------------------------------------+
int TfHelperSlot(const ENUM_TIMEFRAMES tf)
{
   if(tf == PERIOD_M15) return 0;
   if(tf == PERIOD_M5)  return 1;
   return 2;
}

//+------------------------------------------------------------------+
//| Human readable bucket label                                       |
//+------------------------------------------------------------------+
string TfHelperSlotName(const int slot)
{
   if(slot == 0) return "PERIOD_M15";
   if(slot == 1) return "PERIOD_M5";
   return "OTHER";
}

//+------------------------------------------------------------------+
//| Reset every counter                                               |
//+------------------------------------------------------------------+
void TfHelperCountersReset(void)
{
   for(int i = 0; i < P148_TFHELP_SLOTS; i++)
   {
      g_tf_eval[i]           = 0;
      g_tf_metric_ok[i]      = 0;
      g_tf_skip_shift[i]     = 0;
      g_tf_invalid_point[i]  = 0;
      g_tf_invalid_handle[i] = 0;
      g_tf_copy_failed[i]    = 0;
      g_tf_low_atr[i]        = 0;
      g_tf_low_range[i]      = 0;
      g_tf_high_range[i]     = 0;
      g_tf_vol_pass[i]       = 0;
      g_tf_trend_up[i]       = 0;
      g_tf_trend_down[i]     = 0;
      g_tf_trend_flat[i]     = 0;
      g_tf_rsi_ok[i]         = 0;
      g_tf_lookahead[i]      = 0;
      g_tf_bar_backwards[i]  = 0;
      g_tf_last_bar_time[i]  = 0;
   }
}

//+------------------------------------------------------------------+
//| Count one gate evaluation for a timeframe                         |
//+------------------------------------------------------------------+
void TfHelperNoteEval(const ENUM_TIMEFRAMES tf)
{
   g_tf_eval[TfHelperSlot(tf)]++;
}

//+------------------------------------------------------------------+
//| Print one summary line per non-empty bucket                       |
//+------------------------------------------------------------------+
void TfHelperCountersPrint(const string tag)
{
   for(int i = 0; i < P148_TFHELP_SLOTS; i++)
   {
      if(g_tf_eval[i] == 0 && g_tf_metric_ok[i] == 0) continue;

      PrintFormat("%s tf=%s eval=%I64d metric_ok=%I64d vol_pass=%I64d low_atr=%I64d low_range=%I64d high_range=%I64d trend_up=%I64d trend_down=%I64d trend_flat=%I64d rsi_ok=%I64d invalid_handle=%I64d copy_failed=%I64d skip_shift=%I64d invalid_point=%I64d lookahead=%I64d bar_backwards=%I64d last_bar=%s",
                  tag, TfHelperSlotName(i),
                  g_tf_eval[i], g_tf_metric_ok[i], g_tf_vol_pass[i],
                  g_tf_low_atr[i], g_tf_low_range[i], g_tf_high_range[i],
                  g_tf_trend_up[i], g_tf_trend_down[i], g_tf_trend_flat[i], g_tf_rsi_ok[i],
                  g_tf_invalid_handle[i], g_tf_copy_failed[i], g_tf_skip_shift[i],
                  g_tf_invalid_point[i], g_tf_lookahead[i], g_tf_bar_backwards[i],
                  TimeToString((datetime)g_tf_last_bar_time[i], TIME_DATE|TIME_MINUTES));
   }
}

//+------------------------------------------------------------------+
//| Handle cache: EMA stack + RSI                                     |
//+------------------------------------------------------------------+
struct STfEmaRsiCache
{
   bool            used;
   string          symbol;
   ENUM_TIMEFRAMES tf;
   int             ema_fast;
   int             ema_mid;
   int             ema_slow;
   int             rsi_period;
   int             h_ema_fast;
   int             h_ema_mid;
   int             h_ema_slow;
   int             h_rsi;
};

//+------------------------------------------------------------------+
//| Handle cache: ATR                                                 |
//+------------------------------------------------------------------+
struct STfAtrCache
{
   bool            used;
   string          symbol;
   ENUM_TIMEFRAMES tf;
   int             atr_period;
   int             h_atr;
};

STfEmaRsiCache g_ema_rsi_cache[P148_TFHELP_CACHE_MAX];
STfAtrCache    g_atr_cache[P148_TFHELP_CACHE_MAX];

int g_tf_handles_alive = 0;   // handles created and not yet released

//+------------------------------------------------------------------+
//| Resolve (creating once) the EMA stack + RSI handle set            |
//| Returns the cache index, or -1 when handles cannot be created.    |
//+------------------------------------------------------------------+
int TfHelperEmaRsiCacheGet(const string symbol, const ENUM_TIMEFRAMES tf,
                           const int ema_fast, const int ema_mid, const int ema_slow,
                           const int rsi_period)
{
   if(symbol == "" || ema_fast < 1 || ema_mid < 1 || ema_slow < 1 || rsi_period < 1)
      return -1;

   int free_slot = -1;
   for(int i = 0; i < P148_TFHELP_CACHE_MAX; i++)
   {
      if(!g_ema_rsi_cache[i].used) { if(free_slot < 0) free_slot = i; continue; }
      if(g_ema_rsi_cache[i].symbol == symbol      &&
         g_ema_rsi_cache[i].tf       == tf        &&
         g_ema_rsi_cache[i].ema_fast == ema_fast  &&
         g_ema_rsi_cache[i].ema_mid  == ema_mid   &&
         g_ema_rsi_cache[i].ema_slow == ema_slow  &&
         g_ema_rsi_cache[i].rsi_period == rsi_period)
         return i;
   }
   if(free_slot < 0) return -1;   // cache exhausted: fail closed

   STfEmaRsiCache e;
   e.used       = false;
   e.symbol     = symbol;
   e.tf         = tf;
   e.ema_fast   = ema_fast;
   e.ema_mid    = ema_mid;
   e.ema_slow   = ema_slow;
   e.rsi_period = rsi_period;

   e.h_ema_fast = iMA(symbol, tf, ema_fast, 0, MODE_EMA, PRICE_CLOSE);
   e.h_ema_mid  = iMA(symbol, tf, ema_mid,  0, MODE_EMA, PRICE_CLOSE);
   e.h_ema_slow = iMA(symbol, tf, ema_slow, 0, MODE_EMA, PRICE_CLOSE);
   e.h_rsi      = iRSI(symbol, tf, rsi_period, PRICE_CLOSE);

   if(e.h_ema_fast == INVALID_HANDLE || e.h_ema_mid == INVALID_HANDLE ||
      e.h_ema_slow == INVALID_HANDLE || e.h_rsi      == INVALID_HANDLE)
   {
      if(e.h_ema_fast != INVALID_HANDLE) { IndicatorRelease(e.h_ema_fast); g_tf_handles_alive--; }
      if(e.h_ema_mid  != INVALID_HANDLE) { IndicatorRelease(e.h_ema_mid);  g_tf_handles_alive--; }
      if(e.h_ema_slow != INVALID_HANDLE) { IndicatorRelease(e.h_ema_slow); g_tf_handles_alive--; }
      if(e.h_rsi      != INVALID_HANDLE) { IndicatorRelease(e.h_rsi);      g_tf_handles_alive--; }
      return -1;
   }

   g_tf_handles_alive += 4;
   g_ema_rsi_cache[free_slot] = e;
   g_ema_rsi_cache[free_slot].used = true;
   return free_slot;
}

//+------------------------------------------------------------------+
//| Resolve (creating once) the ATR handle                            |
//| Returns the cache index, or -1 when the handle cannot be created. |
//+------------------------------------------------------------------+
int TfHelperAtrCacheGet(const string symbol, const ENUM_TIMEFRAMES tf, const int atr_period)
{
   if(symbol == "" || atr_period < 1) return -1;

   int free_slot = -1;
   for(int i = 0; i < P148_TFHELP_CACHE_MAX; i++)
   {
      if(!g_atr_cache[i].used) { if(free_slot < 0) free_slot = i; continue; }
      if(g_atr_cache[i].symbol == symbol && g_atr_cache[i].tf == tf &&
         g_atr_cache[i].atr_period == atr_period)
         return i;
   }
   if(free_slot < 0) return -1;   // cache exhausted: fail closed

   int h = iATR(symbol, tf, atr_period);
   if(h == INVALID_HANDLE) return -1;

   g_atr_cache[free_slot].used       = true;
   g_atr_cache[free_slot].symbol     = symbol;
   g_atr_cache[free_slot].tf         = tf;
   g_atr_cache[free_slot].atr_period = atr_period;
   g_atr_cache[free_slot].h_atr      = h;
   g_tf_handles_alive++;
   return free_slot;
}

//+------------------------------------------------------------------+
//| Release every cached handle. Call from OnDeinit.                  |
//| Returns the number of handles released.                           |
//+------------------------------------------------------------------+
int TfHelperReleaseAll(void)
{
   int released = 0;
   for(int i = 0; i < P148_TFHELP_CACHE_MAX; i++)
   {
      if(g_ema_rsi_cache[i].used)
      {
         if(g_ema_rsi_cache[i].h_ema_fast != INVALID_HANDLE) { IndicatorRelease(g_ema_rsi_cache[i].h_ema_fast); released++; }
         if(g_ema_rsi_cache[i].h_ema_mid  != INVALID_HANDLE) { IndicatorRelease(g_ema_rsi_cache[i].h_ema_mid);  released++; }
         if(g_ema_rsi_cache[i].h_ema_slow != INVALID_HANDLE) { IndicatorRelease(g_ema_rsi_cache[i].h_ema_slow); released++; }
         if(g_ema_rsi_cache[i].h_rsi      != INVALID_HANDLE) { IndicatorRelease(g_ema_rsi_cache[i].h_rsi);      released++; }
         g_ema_rsi_cache[i].h_ema_fast = INVALID_HANDLE;
         g_ema_rsi_cache[i].h_ema_mid  = INVALID_HANDLE;
         g_ema_rsi_cache[i].h_ema_slow = INVALID_HANDLE;
         g_ema_rsi_cache[i].h_rsi      = INVALID_HANDLE;
         g_ema_rsi_cache[i].used       = false;
      }
      if(g_atr_cache[i].used)
      {
         if(g_atr_cache[i].h_atr != INVALID_HANDLE) { IndicatorRelease(g_atr_cache[i].h_atr); released++; }
         g_atr_cache[i].h_atr = INVALID_HANDLE;
         g_atr_cache[i].used  = false;
      }
   }
   g_tf_handles_alive -= released;
   if(g_tf_handles_alive < 0) g_tf_handles_alive = 0;
   return released;
}

//+------------------------------------------------------------------+
//| Handles currently held open by this module                        |
//+------------------------------------------------------------------+
int TfHelperHandlesAlive(void)
{
   return g_tf_handles_alive;
}

//+------------------------------------------------------------------+
//| Point size for a symbol with an explicit fail-closed contract     |
//+------------------------------------------------------------------+
bool TfHelperPoint(const string symbol, double &point_out)
{
   point_out = 0.0;
   double p = SymbolInfoDouble(symbol, SYMBOL_POINT);
   if(p <= 0.0) p = _Point;          // fallback only when the symbol query is unavailable
   if(p <= 0.0) return false;
   point_out = p;
   return true;
}

//+------------------------------------------------------------------+
//| 1) Candle metrics on a closed bar                                 |
//|                                                                  |
//|    body_price = close - open        at bar `shift`                |
//|    range_price= high - low          at bar `shift`                |
//|    c2c_price  = close(shift) - close(shift+1)                     |
//|                                                                  |
//|    shift must be >= 1: the forming bar is never measured.         |
//+------------------------------------------------------------------+
bool GetCandleMetricsTf(const string symbol, const ENUM_TIMEFRAMES tf, const int shift,
                        double &body_price,  double &range_price, double &c2c_price,
                        double &body_pts,    double &range_pts,   double &c2c_pts)
{
   body_price  = 0.0;
   range_price = 0.0;
   c2c_price   = 0.0;
   body_pts    = 0.0;
   range_pts   = 0.0;
   c2c_pts     = 0.0;

   const int slot = TfHelperSlot(tf);

   //--- closed-bar discipline
   if(symbol == "" || shift < 1)
   {
      g_tf_skip_shift[slot]++;
      return false;
   }

   double point = 0.0;
   if(!TfHelperPoint(symbol, point))
   {
      g_tf_invalid_point[slot]++;
      return false;
   }

   MqlRates rates[];
   ArraySetAsSeries(rates, true);
   if(CopyRates(symbol, tf, shift, 2, rates) < 2)
   {
      g_tf_copy_failed[slot]++;
      return false;
   }

   //--- parity guard: the consumed bar must already be complete at read time
   //    (bar close time = bar open time + timeframe length)
   const long bar_close_time = (long)rates[0].time + (long)PeriodSeconds(tf);
   if(bar_close_time > (long)TimeCurrent())
      g_tf_lookahead[slot]++;

   //--- parity guard: consumed bars must move forward, never backwards
   if(g_tf_last_bar_time[slot] > 0 && (long)rates[0].time < g_tf_last_bar_time[slot])
      g_tf_bar_backwards[slot]++;
   g_tf_last_bar_time[slot] = (long)rates[0].time;

   body_price  = rates[0].close - rates[0].open;
   range_price = rates[0].high  - rates[0].low;
   c2c_price   = rates[0].close - rates[1].close;

   body_pts    = body_price  / point;
   range_pts   = range_price / point;
   c2c_pts     = c2c_price   / point;

   g_tf_metric_ok[slot]++;
   return true;
}

//+------------------------------------------------------------------+
//| 2) Volatility filter on a closed bar                              |
//|                                                                  |
//|    Rejects when  atr <= 0                                         |
//|              or  atr <  min_atr_price                             |
//|              or  range < min_range_to_atr * atr                   |
//|              or  range > max_range_to_atr * atr                   |
//|                                                                  |
//|    Rejection reasons are counted separately (low ATR vs low range |
//|    vs spike range) so chop and spike bars are distinguishable.     |
//|    A threshold of 0 disables that leg.                            |
//+------------------------------------------------------------------+
bool EvalVolatilityFilterTf(const string symbol, const ENUM_TIMEFRAMES tf, const int atr_period,
                            const int shift, const double min_atr_price,
                            const double min_range_to_atr, const double max_range_to_atr,
                            bool &pass_out, double &atr_out, double &range_out)
{
   pass_out  = false;
   atr_out   = 0.0;
   range_out = 0.0;

   const int slot = TfHelperSlot(tf);

   if(symbol == "" || shift < 1 || atr_period < 1)
   {
      g_tf_skip_shift[slot]++;
      return false;
   }

   //--- range (and the copy/point failure counters) come from the shared metric reader
   double body_price, range_price, c2c_price, body_pts, range_pts, c2c_pts;
   if(!GetCandleMetricsTf(symbol, tf, shift, body_price, range_price, c2c_price,
                          body_pts, range_pts, c2c_pts))
      return false;

   range_out = range_price;

   const int cache = TfHelperAtrCacheGet(symbol, tf, atr_period);
   if(cache < 0)
   {
      g_tf_invalid_handle[slot]++;
      return false;
   }

   double atr_buf[];
   ArraySetAsSeries(atr_buf, true);
   if(CopyBuffer(g_atr_cache[cache].h_atr, 0, shift, 1, atr_buf) < 1)
   {
      g_tf_copy_failed[slot]++;
      return false;
   }

   atr_out = atr_buf[0];
   if(atr_out <= 0.0 || !MathIsValidNumber(atr_out))
   {
      g_tf_low_atr[slot]++;
      return true;                 // evaluated, verdict = reject
   }

   if(min_atr_price > 0.0 && atr_out < min_atr_price)
   {
      g_tf_low_atr[slot]++;
      return true;
   }

   if(min_range_to_atr > 0.0 && range_out < min_range_to_atr * atr_out)
   {
      g_tf_low_range[slot]++;
      return true;
   }

   if(max_range_to_atr > 0.0 && range_out > max_range_to_atr * atr_out)
   {
      g_tf_high_range[slot]++;
      return true;
   }

   pass_out = true;
   g_tf_vol_pass[slot]++;
   return true;
}

//+------------------------------------------------------------------+
//| 3) EMA stack direction + RSI range on a closed bar                |
//|                                                                  |
//|    trend_dir_out = +1  fast > mid > slow                          |
//|                   = -1  fast < mid < slow                         |
//|                   =  0  no strict stack order                     |
//|    rsi_ok_out    = rsi inside [rsi_min, rsi_max]                  |
//|                                                                  |
//|    Returns false (fail-closed) if a handle is invalid or a buffer  |
//|    copy returns fewer values than required.                        |
//+------------------------------------------------------------------+
bool EvalEmaRsiTrendTf(const string symbol, const ENUM_TIMEFRAMES tf,
                       const int ema_fast, const int ema_mid, const int ema_slow,
                       const int rsi_period, const double rsi_min, const double rsi_max,
                       const int shift, int &trend_dir_out, bool &rsi_ok_out)
{
   trend_dir_out = 0;
   rsi_ok_out    = false;

   const int slot = TfHelperSlot(tf);

   if(symbol == "" || shift < 1)
   {
      g_tf_skip_shift[slot]++;
      return false;
   }
   if(ema_fast < 1 || ema_mid < 1 || ema_slow < 1 || rsi_period < 1)
   {
      g_tf_skip_shift[slot]++;
      return false;
   }

   const int cache = TfHelperEmaRsiCacheGet(symbol, tf, ema_fast, ema_mid, ema_slow, rsi_period);
   if(cache < 0)
   {
      g_tf_invalid_handle[slot]++;
      return false;
   }

   double fast[], mid[], slow[], rsi[];
   ArraySetAsSeries(fast, true);
   ArraySetAsSeries(mid,  true);
   ArraySetAsSeries(slow, true);
   ArraySetAsSeries(rsi,  true);

   if(CopyBuffer(g_ema_rsi_cache[cache].h_ema_fast, 0, shift, 1, fast) < 1) { g_tf_copy_failed[slot]++; return false; }
   if(CopyBuffer(g_ema_rsi_cache[cache].h_ema_mid,  0, shift, 1, mid)  < 1) { g_tf_copy_failed[slot]++; return false; }
   if(CopyBuffer(g_ema_rsi_cache[cache].h_ema_slow, 0, shift, 1, slow) < 1) { g_tf_copy_failed[slot]++; return false; }
   if(CopyBuffer(g_ema_rsi_cache[cache].h_rsi,      0, shift, 1, rsi)  < 1) { g_tf_copy_failed[slot]++; return false; }

   const double ef = fast[0];
   const double em = mid[0];
   const double es = slow[0];
   const double rv = rsi[0];

   if(!MathIsValidNumber(ef) || !MathIsValidNumber(em) || !MathIsValidNumber(es) || !MathIsValidNumber(rv))
   {
      g_tf_copy_failed[slot]++;
      return false;
   }

   if(ef > em && em > es)      { trend_dir_out =  1; g_tf_trend_up[slot]++; }
   else if(ef < em && em < es) { trend_dir_out = -1; g_tf_trend_down[slot]++; }
   else                        { trend_dir_out =  0; g_tf_trend_flat[slot]++; }

   rsi_ok_out = (rv >= rsi_min && rv <= rsi_max);
   if(rsi_ok_out) g_tf_rsi_ok[slot]++;

   return true;
}

#endif // __P148_TFHELPERS_MQH__
//+------------------------------------------------------------------+