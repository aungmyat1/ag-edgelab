// Derived engineering child; original owner submission preserved separately.
//+------------------------------------------------------------------+
//|                                     SD_8EMA_Diag_TesterOnly.mq5  |
//|        Tester-Only Diagnostic: Supply/Demand + 8 EMA (Closed M5) |
//+------------------------------------------------------------------+
#property copyright "Local Research"
#property version   "1.01"
#property strict

#include <Trade/Trade.mqh>

input group "=== Tester Guard & Execution ==="
input bool            InpDryRun              = true;      // Dry-run diagnostic mode (log plans only)
input ulong           InpMagicNumber          = 1144991;   // EA Magic Number
input ENUM_TIMEFRAMES InpTimeframe          = PERIOD_M5; // Fixed M5 diagnostic timeframe
input double          InpRiskPercent          = 0.25;      // Risk per trade (% of equity)
input double          InpMaxSpreadPctOfSl     = 15.0;      // Max spread as % of SL distance
input double          InpRewardToRisk         = 2.0;       // Take Profit R-multiple (2R)

input group "=== Zone & Confirmation Rules ==="
input int             InpEmaPeriod          = 8;         // Fast EMA period (EMA8)
input int             InpLookbackBars       = 60;        // Max closed bars searched for zone impulse
input int             InpBaseMaxBars        = 4;         // 1..4 closed bars in base
input double          InpImpulseMinMult     = 1.8;       // Impulse body vs base average body
input bool            InpRequireWickFilter  = true;      // Require rejection wick filter
input double          InpMinWickRatio       = 0.35;      // 35% minimum wick-to-range ratio
input double          InpSlBufferPoints     = 5.0;       // Buffer points beyond zone boundary

CTrade   g_trade;
int      g_ema_handle      = INVALID_HANDLE;
datetime g_last_bar_time   = 0;

// Diagnostic counters for the run
ulong    g_cnt_bars_eval     = 0;
ulong    g_cnt_zones_found   = 0;
ulong    g_cnt_post_overlap  = 0;
ulong    g_cnt_ema_cross     = 0;
ulong    g_cnt_wick_pass     = 0;
ulong    g_cnt_spread_rej    = 0;
ulong    g_cnt_lot_rej       = 0;
ulong    g_cnt_plans_logged  = 0;
ulong    g_cnt_orders_sent   = 0;

//+------------------------------------------------------------------+
//| Check whether a bar has actual price overlap with [z_low, z_high]|
//+------------------------------------------------------------------+
bool HasZoneOverlap(const MqlRates &bar, const double z_low, const double z_high)
{
   return (bar.low <= z_high && bar.high >= z_low);
}

//+------------------------------------------------------------------+
//| Find latest Demand (1) or Supply (-1) zone from closed bars.     |
//| `rates` is series-indexed starting at shift 1 (index 0 = shift 1)|
//| `out_imp_idx` returns index of impulse bar in `rates`.           |
//+------------------------------------------------------------------+
int FindLatestZone(const MqlRates &rates[], const int count,
                   double &z_low, double &z_high, int &out_imp_idx)
{
   out_imp_idx = -1;
   if(count < 10)
      return 0;

   // Start at index 2 so at least one closed bar (index 1, and index 0)
   // exists chronologically AFTER the impulse bar (`i`).
   int limit = MathMin(InpLookbackBars, count - InpBaseMaxBars - 2);
   for(int i = 2; i < limit; i++)
   {
      double imp_body = MathAbs(rates[i].close - rates[i].open);
      if(imp_body <= 0.0)
         continue;

      for(int b = 1; b <= InpBaseMaxBars; b++)
      {
         double base_high = rates[i + 1].high;
         double base_low  = rates[i + 1].low;
         double avg_body  = 0.0;

         for(int k = 1; k <= b; k++)
         {
            base_high = MathMax(base_high, rates[i + k].high);
            base_low  = MathMin(base_low, rates[i + k].low);
            avg_body += MathAbs(rates[i + k].close - rates[i + k].open);
         }
         avg_body /= (double)b;
         if(avg_body <= 0.0)
            continue;

         // Bullish impulse breaking above base -> Demand zone
         if(rates[i].close > rates[i].open &&
            rates[i].close > base_high &&
            imp_body >= avg_body * InpImpulseMinMult)
         {
            z_low = base_low;
            z_high = base_high;
            out_imp_idx = i;
            return 1;
         }

         // Bearish impulse breaking below base -> Supply zone
         if(rates[i].close < rates[i].open &&
            rates[i].close < base_low &&
            imp_body >= avg_body * InpImpulseMinMult)
         {
            z_low = base_low;
            z_high = base_high;
            out_imp_idx = i;
            return -1;
         }
      }
   }

   return 0;
}

//+------------------------------------------------------------------+
//| Compute lot size using OrderCalcProfit; reject if below min lot. |
//+------------------------------------------------------------------+
bool ComputeOrderCalcLots(const ENUM_ORDER_TYPE order_type,
                            const double entry_price,
                            const double sl_price,
                            double &out_lots)
{
   out_lots = 0.0;
   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   double risk_money = equity * (InpRiskPercent / 100.0);
   if(!MathIsValidNumber(equity) || !MathIsValidNumber(risk_money) || equity <= 0.0 || risk_money <= 0.0)
      return false;

   double profit_at_sl = 0.0;
   if(!OrderCalcProfit(order_type, _Symbol, 1.0, entry_price, sl_price, profit_at_sl))
      return false;

   if(!MathIsValidNumber(profit_at_sl) || profit_at_sl >= 0.0)
      return false;
   double loss_per_lot = -profit_at_sl;
   if(loss_per_lot <= 0.0)
      return false;

   double raw_lots = risk_money / loss_per_lot;
   double min_lot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double max_lot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double step_lot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(!MathIsValidNumber(min_lot) || !MathIsValidNumber(max_lot) || !MathIsValidNumber(step_lot) || min_lot <= 0.0 || step_lot <= 0.0 || max_lot < min_lot)
      return false;

   double stepped = MathFloor(raw_lots / step_lot) * step_lot;
   stepped = NormalizeDouble(stepped, 8);

   // Strict rejection when below minimum volume (no clamping up)
   if(stepped < min_lot - 1e-12)
      return false;

   if(max_lot > 0.0 && stepped > max_lot)
      stepped = MathFloor(max_lot / step_lot) * step_lot;

   out_lots = NormalizeDouble(stepped, 8);
   if(!MathIsValidNumber(out_lots) || out_lots < min_lot || out_lots > max_lot ||
      out_lots * loss_per_lot > risk_money + 1e-8)
      return false;
   double margin = 0.0;
   if(!OrderCalcMargin(order_type,_Symbol,out_lots,entry_price,margin) ||
      !MathIsValidNumber(margin) || margin < 0.0 || margin > AccountInfoDouble(ACCOUNT_MARGIN_FREE))
      return false;
   return true;
}

//+------------------------------------------------------------------+
//| Tester-only gate                                                 |
//+------------------------------------------------------------------+
int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) || MQLInfoInteger(MQL_FORWARD))
   {
      Print("[DIAG_GATE] Rejected: SD_8EMA_Diag_TesterOnly is restricted to single-pass Strategy Tester.");
      return INIT_FAILED;
   }

   if(InpTimeframe != PERIOD_M5 || _Period != PERIOD_M5 ||
      InpEmaPeriod != 8 || InpLookbackBars != 60 || InpBaseMaxBars != 4 ||
      InpImpulseMinMult != 1.8 || !InpRequireWickFilter || InpMinWickRatio != 0.35 ||
      InpSlBufferPoints != 5.0 || InpRiskPercent != 0.25 ||
      InpMaxSpreadPctOfSl != 15.0 || InpRewardToRisk != 2.0)
   {
      Print("[DIAG_GATE] Rejected: Strategy is locked to PERIOD_M5.");
      return INIT_PARAMETERS_INCORRECT;
   }

   g_trade.SetExpertMagicNumber(InpMagicNumber);
   if(!g_trade.SetTypeFillingBySymbol(_Symbol)) return INIT_FAILED;
   g_ema_handle = iMA(_Symbol, InpTimeframe, InpEmaPeriod, 0, MODE_EMA, PRICE_CLOSE);
   if(g_ema_handle == INVALID_HANDLE)
      return INIT_FAILED;

   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   if(g_ema_handle != INVALID_HANDLE)
      IndicatorRelease(g_ema_handle);

   PrintFormat("[DIAG_SUMMARY] bars=%I64u zones=%I64u post_overlap=%I64u ema_cross=%I64u wick_pass=%I64u spread_rej=%I64u lot_rej=%I64u plans=%I64u orders=%I64u",
               g_cnt_bars_eval, g_cnt_zones_found, g_cnt_post_overlap, g_cnt_ema_cross,
               g_cnt_wick_pass, g_cnt_spread_rej, g_cnt_lot_rej, g_cnt_plans_logged, g_cnt_orders_sent);
}

void OnTick()
{
   if(!MQLInfoInteger(MQL_TESTER) || MQLInfoInteger(MQL_OPTIMIZATION) || MQLInfoInteger(MQL_FORWARD))
      return;

   datetime bar0_time = iTime(_Symbol, InpTimeframe, 0);
   if(bar0_time == 0 || bar0_time == g_last_bar_time)
      return;
   g_last_bar_time = bar0_time;
   g_cnt_bars_eval++;

   int need_bars = MathMax(InpLookbackBars + InpBaseMaxBars + 4, 16);
   MqlRates bars[];
   ArraySetAsSeries(bars, true);
   int copied = CopyRates(_Symbol, InpTimeframe, 1, need_bars, bars);
   if(copied != need_bars)
      return;

   double ema[];
   ArraySetAsSeries(ema, true);
   if(CopyBuffer(g_ema_handle, 0, 1, 2, ema) < 2)
      return;

   double z_low = 0.0, z_high = 0.0;
   int imp_idx = -1;
   int zone_dir = FindLatestZone(bars, copied, z_low, z_high, imp_idx);
   if(zone_dir == 0 || imp_idx <= 0)
      return;

   g_cnt_zones_found++;

   // Touch must occur strictly AFTER the impulse candle (indices 0 .. imp_idx - 1).
   // Never count bars at or beyond `imp_idx` as post-impulse touches.
   bool touched_post_impulse = false;
   for(int k = 0; k < imp_idx; k++)
   {
      if(HasZoneOverlap(bars[k], z_low, z_high))
      {
         touched_post_impulse = true;
         break;
      }
   }
   if(!touched_post_impulse)
      return;

   // Require actual overlap on the latest closed signal bar (bars[0]) as well
   if(!HasZoneOverlap(bars[0], z_low, z_high))
      return;

   g_cnt_post_overlap++;

   // bars[0] = latest closed bar (shift 1); bars[1] = prior closed bar (shift 2)
   double bar_range = bars[0].high - bars[0].low;
   if(bar_range <= 0.0)
      return;

   double point      = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   MqlTick quote = {};
   if(!SymbolInfoTick(_Symbol,quote) || !MathIsValidNumber(quote.ask) ||
      !MathIsValidNumber(quote.bid) || quote.bid <= 0.0 || quote.ask < quote.bid ||
      !MathIsValidNumber(point) || point <= 0.0) return;
   double ask = quote.ask, bid = quote.bid;
   double spread_pts = (ask - bid) / point;

   if(zone_dir == 1)
   {
      // Closed-bar 8 EMA cross upward
      bool ema_cross_up = (bars[1].close <= ema[1] && bars[0].close > ema[0]);
      if(!ema_cross_up)
         return;
      g_cnt_ema_cross++;

      // 35% lower rejection wick filter
      double lower_wick = MathMin(bars[0].open, bars[0].close) - bars[0].low;
      if(InpRequireWickFilter && (lower_wick / bar_range) < InpMinWickRatio)
         return;
      g_cnt_wick_pass++;

      double tick = SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
      if(!MathIsValidNumber(tick) || tick <= 0.0) return;
      double sl_price = NormalizeDouble(MathFloor((z_low-InpSlBufferPoints*point)/tick)*tick,_Digits);
      double sl_dist  = ask - sl_price;
      double sl_pts   = sl_dist / point;
      if(sl_pts <= 0.0)
         return;

      if((spread_pts / sl_pts) * 100.0 > InpMaxSpreadPctOfSl)
      {
         g_cnt_spread_rej++;
         return;
      }

      double lots = 0.0;
      if(!ComputeOrderCalcLots(ORDER_TYPE_BUY, ask, sl_price, lots))
      {
         g_cnt_lot_rej++;
         return;
      }

      double tp_price = NormalizeDouble(MathRound((ask+sl_dist*InpRewardToRisk)/tick)*tick,_Digits);
      double stop_level = SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*point;
      if(bid-sl_price < stop_level || tp_price-bid < stop_level) return;
      if(InpDryRun)
      {
         g_cnt_plans_logged++;
         PrintFormat("[DIAG_PLAN][BUY] %s lots=%.8f entry=%.5f sl=%.5f tp=%.5f (2R) spread=%.1f%% of SL",
                     _Symbol, lots, ask, sl_price, tp_price, (spread_pts / sl_pts) * 100.0);
      }
      else if(g_trade.Buy(lots, _Symbol, ask, sl_price, tp_price, "SD8EMA_DIAG_L"))
      {
         uint retcode = g_trade.ResultRetcode();
         if(retcode == TRADE_RETCODE_DONE || retcode == TRADE_RETCODE_DONE_PARTIAL)
            g_cnt_orders_sent++;
         PrintFormat("[TESTER_RESULT] retcode=%u deal=%I64u order=%I64u",retcode,g_trade.ResultDeal(),g_trade.ResultOrder());
      }
   }
   else if(zone_dir == -1)
   {
      // Closed-bar 8 EMA cross downward
      bool ema_cross_dn = (bars[1].close >= ema[1] && bars[0].close < ema[0]);
      if(!ema_cross_dn)
         return;
      g_cnt_ema_cross++;

      // 35% upper rejection wick filter
      double upper_wick = bars[0].high - MathMax(bars[0].open, bars[0].close);
      if(InpRequireWickFilter && (upper_wick / bar_range) < InpMinWickRatio)
         return;
      g_cnt_wick_pass++;

      double tick = SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
      if(!MathIsValidNumber(tick) || tick <= 0.0) return;
      double sl_price = NormalizeDouble(MathCeil((z_high+InpSlBufferPoints*point)/tick)*tick,_Digits);
      double sl_dist  = sl_price - bid;
      double sl_pts   = sl_dist / point;
      if(sl_pts <= 0.0)
         return;

      if((spread_pts / sl_pts) * 100.0 > InpMaxSpreadPctOfSl)
      {
         g_cnt_spread_rej++;
         return;
      }

      double lots = 0.0;
      if(!ComputeOrderCalcLots(ORDER_TYPE_SELL, bid, sl_price, lots))
      {
         g_cnt_lot_rej++;
         return;
      }

      double tp_price = NormalizeDouble(MathRound((bid-sl_dist*InpRewardToRisk)/tick)*tick,_Digits);
      double stop_level = SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)*point;
      if(sl_price-ask < stop_level || ask-tp_price < stop_level) return;
      if(InpDryRun)
      {
         g_cnt_plans_logged++;
         PrintFormat("[DIAG_PLAN][SELL] %s lots=%.8f entry=%.5f sl=%.5f tp=%.5f (2R) spread=%.1f%% of SL",
                     _Symbol, lots, bid, sl_price, tp_price, (spread_pts / sl_pts) * 100.0);
      }
      else if(g_trade.Sell(lots, _Symbol, bid, sl_price, tp_price, "SD8EMA_DIAG_S"))
      {
         uint retcode = g_trade.ResultRetcode();
         if(retcode == TRADE_RETCODE_DONE || retcode == TRADE_RETCODE_DONE_PARTIAL)
            g_cnt_orders_sent++;
         PrintFormat("[TESTER_RESULT] retcode=%u deal=%I64u order=%I64u",retcode,g_trade.ResultDeal(),g_trade.ResultOrder());
      }
   }
}

