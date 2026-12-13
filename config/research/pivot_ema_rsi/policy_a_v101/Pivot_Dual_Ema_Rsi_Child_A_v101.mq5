// Engineering child; original submitted source is preserved separately.
//+------------------------------------------------------------------+
//|                                   Pivot_Dual_Ema_Rsi_Child_A.mq5 |
//|     PIVOT_DUAL_EMA_RSI_SUPPLIED_V1_20261214 — Policy A Child   |
//|     Tester-Only / Dry-Run Default / Closed-Bar / OrderCalcProfit |
//+------------------------------------------------------------------+
#property copyright "Local Research"
#property version   "1.01"
#property strict

#include <Trade/Trade.mqh>

enum ENUM_CHILD_TP_MODE
{
   CHILD_TP_FIXED_RR      = 0, // Fixed R-multiple target (default 2R)
   CHILD_TP_PIVOT_LEVEL   = 1  // Target R1 (long) / S1 (short) if >= min RR, else fixed RR
};

input group "=== Execution & Risk ==="
input bool               InpDryRun            = true;                 // Dry-run diagnostic mode (no order send)
input ulong              InpMagicNumber        = 1144993;              // EA Magic Number
input ENUM_TIMEFRAMES    InpTimeframe         = PERIOD_M5;            // Execution timeframe (M5 default)
input double             InpRiskPercent       = 0.25;                 // Risk per trade (% of equity)
input double             InpMaxSpreadPctOfSl  = 15.0;                 // Max spread as % of SL distance
input ENUM_CHILD_TP_MODE InpTpMode            = CHILD_TP_FIXED_RR;    // Exit target mode (full position)
input double             InpRewardToRisk      = 2.0;                  // Target R-multiple (default 2R)
input double             InpMinPivotTpRR      = 1.5;                  // Min R:R required for R1/S1 target
input bool               InpSinglePosGuard    = true;                 // Allow at most 1 open pos per symbol+magic

input group "=== Dual EMA, RSI & Pivot Policy A ==="
input int                InpFastEmaPeriod     = 8;                    // Fast EMA period (EMA8)
input int                InpSlowEmaPeriod     = 21;                   // Slow EMA period (EMA21)
input int                InpRsiPeriod         = 14;                   // RSI period (RSI14)
input double             InpRsiMidline        = 50.0;                 // RSI midline trigger
input double             InpRsiOversold       = 35.0;                 // RSI oversold rebound threshold
input double             InpRsiOverbought     = 65.0;                 // RSI overbought rollover threshold
input int                InpSlLookbackBars    = 12;                   // Closed bars (incl. signal) for SL extreme
input double             InpSlBufferPoints    = 10.0;                 // Buffer points beyond extreme (10 pts)

CTrade   g_trade;
double g_plan_loss_per_lot=0.0, g_plan_margin=0.0;
int      g_fast_ema_handle = INVALID_HANDLE;
int      g_slow_ema_handle = INVALID_HANDLE;
int      g_rsi_handle      = INVALID_HANDLE;
datetime g_last_bar_time   = 0;

ulong    g_cnt_bars        = 0;
ulong    g_cnt_occ_skip    = 0;
ulong    g_cnt_spread_rej  = 0;
ulong    g_cnt_lot_rej     = 0;
ulong    g_cnt_margin_rej  = 0;
ulong    g_cnt_plans       = 0;
ulong    g_cnt_orders_ok   = 0;
ulong    g_cnt_orders_fail = 0;

//+------------------------------------------------------------------+
//| Count decimals needed to preserve exact broker volume step        |
//+------------------------------------------------------------------+
int GetStepDigits(const double step)
{
   if(step <= 0.0)
      return 2;
   double scaled = step;
   int digits = 0;
   while(digits < 8 && MathAbs(scaled - MathRound(scaled)) > 1e-9)
   {
      scaled *= 10.0;
      digits++;
   }
   return digits;
}

//+------------------------------------------------------------------+
//| Check whether an open position already exists for symbol+magic   |
//+------------------------------------------------------------------+
bool HasOpenPositionForSymbolMagic()
{
   if(!InpSinglePosGuard)
      return false;

   int total = PositionsTotal();
   for(int i = 0; i < total; i++)
   {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) == _Symbol &&
         (ulong)PositionGetInteger(POSITION_MAGIC) == InpMagicNumber)
         return true;
   }
   return false;
}

//+------------------------------------------------------------------+
//| Compute traditional Daily Pivot (P, S1, R1) from closed D1 bar 1 |
//+------------------------------------------------------------------+
bool ComputePrevDayPivots(double &out_p, double &out_s1, double &out_r1)
{
   MqlRates d1[];
   ArraySetAsSeries(d1, true);
   if(CopyRates(_Symbol, PERIOD_D1, 1, 1, d1) < 1)
      return false;

   double h = d1[0].high;
   double l = d1[0].low;
   double c = d1[0].close;
   if(l <= 0.0 || c < l || c > h || h <= l || !MathIsValidNumber(h) || !MathIsValidNumber(l) || !MathIsValidNumber(c))
      return false;

   out_p  = (h + l + c) / 3.0;
   out_s1 = 2.0 * out_p - h;
   out_r1 = 2.0 * out_p - l;
   return (MathIsValidNumber(out_p) && MathIsValidNumber(out_s1) && MathIsValidNumber(out_r1));
}

//+------------------------------------------------------------------+
//| Size position via OrderCalcProfit; preserve step; reject < min   |
//+------------------------------------------------------------------+
bool ComputeValidLots(const ENUM_ORDER_TYPE order_type,
                      const double entry_price,
                      const double sl_price,
                      double &out_lots)
{
   out_lots = 0.0;
   if(InpRiskPercent <= 0.0 || !MathIsValidNumber(InpRiskPercent))
      return false;

   double equity = AccountInfoDouble(ACCOUNT_EQUITY);
   if(equity <= 0.0 || !MathIsValidNumber(equity))
      return false;

   double risk_money = equity * (InpRiskPercent / 100.0);
   if(!MathIsValidNumber(risk_money) || risk_money <= 0.0)
      return false;

   double calc_profit = 0.0;
   if(!OrderCalcProfit(order_type, _Symbol, 1.0, entry_price, sl_price, calc_profit))
      return false;

   if(!MathIsValidNumber(calc_profit) || calc_profit >= 0.0)
      return false;

   double loss_per_1lot = MathAbs(calc_profit);
   if(loss_per_1lot <= 0.0)
      return false;

   double min_lot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double max_lot  = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double step_lot = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   if(!MathIsValidNumber(min_lot) || !MathIsValidNumber(max_lot) || !MathIsValidNumber(step_lot) || min_lot <= 0.0 || max_lot <= 0.0 || step_lot <= 0.0 || min_lot > max_lot)
      return false;

   double raw_lots = risk_money / loss_per_1lot;
   if(!MathIsValidNumber(raw_lots) || raw_lots <= 0.0)
      return false;

   int step_digits = GetStepDigits(step_lot);
   double stepped = MathFloor(raw_lots / step_lot) * step_lot;
   stepped = NormalizeDouble(stepped, step_digits);

   // Reject rather than clamping up when below broker minimum volume
   if(stepped < min_lot - 1e-12)
      return false;

   if(stepped > max_lot + 1e-12)
      stepped = NormalizeDouble(MathFloor(max_lot / step_lot) * step_lot, step_digits);

   if(stepped < min_lot - 1e-12 || stepped <= 0.0)
      return false;

   if(!MathIsValidNumber(stepped) || stepped < min_lot || stepped > max_lot ||
      stepped*loss_per_1lot > risk_money + 1e-8)
      return false;
   g_plan_loss_per_lot = loss_per_1lot;
   out_lots = stepped;
   return true;
}

//+------------------------------------------------------------------+
//| Validate broker stop distance and free margin                     |
//+------------------------------------------------------------------+
bool PassesStopAndMarginChecks(const ENUM_ORDER_TYPE order_type,
                                 const double lots,
                                 const double entry_price,
                                 const double sl_price,
                                 const double tp_price, const double bid, const double ask)
{
   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   if(!MathIsValidNumber(point) || point <= 0.0)
      return false;

   int stops_level = (int)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL);
   double min_stop_dist = (double)stops_level * point;

   if(!MathIsValidNumber(entry_price) || !MathIsValidNumber(sl_price) ||
      !MathIsValidNumber(tp_price) || !MathIsValidNumber(bid) || !MathIsValidNumber(ask) ||
      bid <= 0.0 || ask < bid || sl_price <= 0.0 || tp_price <= 0.0)
      return false;
   bool buy = order_type == ORDER_TYPE_BUY;
   if(buy ? (sl_price >= entry_price || tp_price <= entry_price ||
             bid-sl_price < min_stop_dist || tp_price-bid < min_stop_dist) :
            (sl_price <= entry_price || tp_price >= entry_price ||
             sl_price-ask < min_stop_dist || ask-tp_price < min_stop_dist))
      return false;

   double margin_req = 0.0;
   if(!OrderCalcMargin(order_type, _Symbol, lots, entry_price, margin_req))
      return false;

   double free_margin = AccountInfoDouble(ACCOUNT_MARGIN_FREE);
   if(!MathIsValidNumber(margin_req) || !MathIsValidNumber(free_margin) || free_margin < 0.0 || margin_req < 0.0 || margin_req > free_margin)
   {
      g_cnt_margin_rej++;
      return false;
   }

   g_plan_margin = margin_req;
   return true;
}

//+------------------------------------------------------------------+
//| Tester-only initialization gate                                  |
//+------------------------------------------------------------------+
int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER) ||
      MQLInfoInteger(MQL_OPTIMIZATION) ||
      MQLInfoInteger(MQL_FORWARD))
   {
      Print("[CHILD_A_GATE] Rejected: Restricted to single-pass Strategy Tester execution.");
      return INIT_FAILED;
   }

   if(InpTimeframe != PERIOD_M5 || _Period != PERIOD_M5 || !InpSinglePosGuard ||
      !MathIsValidNumber(InpRiskPercent) || InpRiskPercent <= 0.0 ||
      !MathIsValidNumber(InpRewardToRisk) || !MathIsValidNumber(InpMinPivotTpRR) || InpMinPivotTpRR <= 0.0 ||
      !MathIsValidNumber(InpMaxSpreadPctOfSl) || !MathIsValidNumber(InpSlBufferPoints) || InpSlBufferPoints < 0.0 ||
      !MathIsValidNumber(InpRsiMidline) || !MathIsValidNumber(InpRsiOversold) || !MathIsValidNumber(InpRsiOverbought) ||
      InpRsiOversold <= 0.0 || InpRsiOversold >= InpRsiMidline ||
      InpRsiMidline >= InpRsiOverbought || InpRsiOverbought >= 100.0 ||
      (InpTpMode != CHILD_TP_FIXED_RR && InpTpMode != CHILD_TP_PIVOT_LEVEL) ||
      InpFastEmaPeriod <= 0 || InpSlowEmaPeriod <= InpFastEmaPeriod ||
      InpRsiPeriod <= 1 || InpSlLookbackBars < 1 ||
      InpRewardToRisk <= 0.0 || InpMaxSpreadPctOfSl < 0.0)
   {
      Print("[CHILD_A_GATE] Rejected: Invalid input parameters.");
      return INIT_PARAMETERS_INCORRECT;
   }

   g_trade.SetExpertMagicNumber(InpMagicNumber);
   if(!g_trade.SetTypeFillingBySymbol(_Symbol)) return INIT_FAILED;

   g_fast_ema_handle = iMA(_Symbol, InpTimeframe, InpFastEmaPeriod, 0, MODE_EMA, PRICE_CLOSE);
   g_slow_ema_handle = iMA(_Symbol, InpTimeframe, InpSlowEmaPeriod, 0, MODE_EMA, PRICE_CLOSE);
   g_rsi_handle      = iRSI(_Symbol, InpTimeframe, InpRsiPeriod, PRICE_CLOSE);

   if(g_fast_ema_handle == INVALID_HANDLE ||
      g_slow_ema_handle == INVALID_HANDLE ||
      g_rsi_handle      == INVALID_HANDLE)
   {
      Print("[CHILD_A_GATE] Rejected: Failed to initialize indicator handles.");
      return INIT_FAILED;
   }

   datetime t0[];
   ArraySetAsSeries(t0, true);
   if(CopyTime(_Symbol, InpTimeframe, 0, 1, t0) == 1)
      g_last_bar_time = t0[0];

   return INIT_SUCCEEDED;
}

void OnDeinit(const int reason)
{
   if(g_fast_ema_handle != INVALID_HANDLE) IndicatorRelease(g_fast_ema_handle);
   if(g_slow_ema_handle != INVALID_HANDLE) IndicatorRelease(g_slow_ema_handle);
   if(g_rsi_handle      != INVALID_HANDLE) IndicatorRelease(g_rsi_handle);

   PrintFormat("[CHILD_A_SUMMARY] bars=%I64u occ_skip=%I64u spread_rej=%I64u lot_rej=%I64u margin_rej=%I64u plans=%I64u orders_ok=%I64u orders_fail=%I64u",
               g_cnt_bars, g_cnt_occ_skip, g_cnt_spread_rej, g_cnt_lot_rej,
               g_cnt_margin_rej, g_cnt_plans, g_cnt_orders_ok, g_cnt_orders_fail);
}

//+------------------------------------------------------------------+
//| Closed-bar signal & execution logic (Policy A)                   |
//+------------------------------------------------------------------+
void OnTick()
{
   if(!MQLInfoInteger(MQL_TESTER) ||
      MQLInfoInteger(MQL_OPTIMIZATION) ||
      MQLInfoInteger(MQL_FORWARD))
      return;

   datetime bar0_time = iTime(_Symbol, InpTimeframe, 0);
   if(bar0_time == 0 || bar0_time == g_last_bar_time)
      return;
   g_last_bar_time = bar0_time;
   g_cnt_bars++;

   if(HasOpenPositionForSymbolMagic())
   {
      g_cnt_occ_skip++;
      return;
   }

   double p = 0.0, s1 = 0.0, r1 = 0.0;
   if(!ComputePrevDayPivots(p, s1, r1))
      return;

   int need_bars = MathMax(InpSlLookbackBars, 2);
   MqlRates bars[];
   ArraySetAsSeries(bars, true);
   if(CopyRates(_Symbol, InpTimeframe, 1, need_bars, bars) < need_bars)
      return;

   double fast_ema[], slow_ema[], rsi[];
   ArraySetAsSeries(fast_ema, true);
   ArraySetAsSeries(slow_ema, true);
   ArraySetAsSeries(rsi, true);

   if(CopyBuffer(g_fast_ema_handle, 0, 1, 2, fast_ema) < 2 ||
      CopyBuffer(g_slow_ema_handle, 0, 1, 2, slow_ema) < 2 ||
      CopyBuffer(g_rsi_handle,      0, 1, 2, rsi)      < 2)
      return;

   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   int digits   = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   MqlTick quote = {};
   if(!SymbolInfoTick(_Symbol,quote)) return;
   double ask = quote.ask, bid = quote.bid;
   double tick_size = SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   if(!MathIsValidNumber(tick_size) || tick_size <= 0.0 || !MathIsValidNumber(point)) return;

   if(point <= 0.0 || ask <= 0.0 || bid <= 0.0 || ask < bid ||
      !MathIsValidNumber(ask) || !MathIsValidNumber(bid))
      return;

   for(int k=0;k<need_bars;k++)
      if(!MathIsValidNumber(bars[k].open) || !MathIsValidNumber(bars[k].close) ||
         !MathIsValidNumber(bars[k].low) || !MathIsValidNumber(bars[k].high) ||
         bars[k].low <= 0.0 || bars[k].high < bars[k].low ||
         bars[k].open < bars[k].low || bars[k].open > bars[k].high ||
         bars[k].close < bars[k].low || bars[k].close > bars[k].high) return;
   for(int k=0;k<2;k++)
      if(!MathIsValidNumber(fast_ema[k]) || !MathIsValidNumber(slow_ema[k]) ||
         !MathIsValidNumber(rsi[k]) || rsi[k] < 0.0 || rsi[k] > 100.0) return;
   double spread_pts = (ask - bid) / point;

   // bars[0] = latest closed bar (shift 1); bars[1] = prior closed bar (shift 2)
   double swing_low  = bars[0].low;
   double swing_high = bars[0].high;
   for(int i = 0; i < InpSlLookbackBars; i++)
   {
      if(bars[i].low  < swing_low)  swing_low  = bars[i].low;
      if(bars[i].high > swing_high) swing_high = bars[i].high;
   }

   // Policy A: strict close > P for long, close < P for short (no reclaim branch)
   bool pivot_long  = (bars[0].close > p);
   bool pivot_short = (bars[0].close < p);

   bool ema_long  = (fast_ema[0] > slow_ema[0] && bars[0].close > fast_ema[0]);
   bool ema_short = (fast_ema[0] < slow_ema[0] && bars[0].close < fast_ema[0]);

   bool rsi_long  = (rsi[1] <= InpRsiMidline && rsi[0] > InpRsiMidline) ||
                    (rsi[1] <= InpRsiOversold && rsi[0] > InpRsiOversold);
   bool rsi_short = (rsi[1] >= InpRsiMidline && rsi[0] < InpRsiMidline) ||
                    (rsi[1] >= InpRsiOverbought && rsi[0] < InpRsiOverbought);

   if(pivot_long && ema_long && rsi_long)
   {
      double sl_raw  = NormalizeDouble(MathFloor((swing_low-InpSlBufferPoints*point)/tick_size)*tick_size,digits);
      double sl_dist = ask - sl_raw;
      double sl_pts  = sl_dist / point;
      if(sl_pts <= 0.0)
         return;

      if((spread_pts / sl_pts) * 100.0 > InpMaxSpreadPctOfSl)
      {
         g_cnt_spread_rej++;
         return;
      }

      string tp_rule = "FIXED_RR";
      double tp_raw = ask + sl_dist * InpRewardToRisk;
      if(InpTpMode == CHILD_TP_PIVOT_LEVEL && r1 > ask)
      {
         double rr_r1 = (r1 - ask) / sl_dist;
         if(rr_r1 >= InpMinPivotTpRR)
         { tp_raw = r1; tp_rule = "PIVOT_R1"; }
      }

      double sl_price = NormalizeDouble(sl_raw, digits);
      double tp_price = NormalizeDouble(MathRound(tp_raw/tick_size)*tick_size, digits);
      double lots     = 0.0;

      if(!ComputeValidLots(ORDER_TYPE_BUY, ask, sl_price, lots))
      {
         g_cnt_lot_rej++;
         return;
      }

      if(!PassesStopAndMarginChecks(ORDER_TYPE_BUY, lots, ask, sl_price, tp_price, bid, ask))
         return;

      g_cnt_plans++;
      PrintFormat("[CHILD_A][PLAN_BASIS] bar=%s quote_msc=%I64d bid=%.10f ask=%.10f lots=%.8f estimated_sl_loss=%.8f risk_budget=%.8f estimated_margin=%.8f tp_rule=%s",
         TimeToString(bars[0].time,TIME_DATE|TIME_SECONDS),quote.time_msc,bid,ask,lots,
         lots*g_plan_loss_per_lot,AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0,g_plan_margin,tp_rule);
      if(InpDryRun)
      {
         PrintFormat("[CHILD_A][DRY_RUN][BUY] %s lots=%s entry=%.*f sl=%.*f tp=%.*f P=%.*f spread_pct=%.1f%%",
                     _Symbol, DoubleToString(lots, GetStepDigits(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP))),
                     digits, ask, digits, sl_price, digits, tp_price, digits, p,
                     (spread_pts / sl_pts) * 100.0);
      }
      else
      {
         if(g_trade.Buy(lots, _Symbol, ask, sl_price, tp_price, "PIV_DUAL_A_L") &&
            (g_trade.ResultRetcode()==TRADE_RETCODE_DONE || g_trade.ResultRetcode()==TRADE_RETCODE_DONE_PARTIAL))
         {
            g_cnt_orders_ok++;
            PrintFormat("[CHILD_A][ORDER_OK][BUY] %s retcode=%u deal=%I64u fill=%.10f order=%I64u lots=%s",
                        _Symbol, g_trade.ResultRetcode(), g_trade.ResultDeal(), g_trade.ResultPrice(), g_trade.ResultOrder(),
                        DoubleToString(lots, GetStepDigits(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP))));
         }
         else
         {
            g_cnt_orders_fail++;
            PrintFormat("[CHILD_A][ORDER_FAIL][BUY] %s retcode=%u desc=%s",
                        _Symbol, g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
         }
      }
      return;
   }

   if(pivot_short && ema_short && rsi_short)
   {
      double sl_raw  = NormalizeDouble(MathCeil((swing_high+InpSlBufferPoints*point)/tick_size)*tick_size,digits);
      double sl_dist = sl_raw - bid;
      double sl_pts  = sl_dist / point;
      if(sl_pts <= 0.0)
         return;

      if((spread_pts / sl_pts) * 100.0 > InpMaxSpreadPctOfSl)
      {
         g_cnt_spread_rej++;
         return;
      }

      string tp_rule = "FIXED_RR";
      double tp_raw = bid - sl_dist * InpRewardToRisk;
      if(InpTpMode == CHILD_TP_PIVOT_LEVEL && s1 < bid)
      {
         double rr_s1 = (bid - s1) / sl_dist;
         if(rr_s1 >= InpMinPivotTpRR)
         { tp_raw = s1; tp_rule = "PIVOT_S1"; }
      }

      double sl_price = NormalizeDouble(sl_raw, digits);
      double tp_price = NormalizeDouble(MathRound(tp_raw/tick_size)*tick_size, digits);
      double lots     = 0.0;

      if(!ComputeValidLots(ORDER_TYPE_SELL, bid, sl_price, lots))
      {
         g_cnt_lot_rej++;
         return;
      }

      if(!PassesStopAndMarginChecks(ORDER_TYPE_SELL, lots, bid, sl_price, tp_price, bid, ask))
         return;

      g_cnt_plans++;
      PrintFormat("[CHILD_A][PLAN_BASIS] bar=%s quote_msc=%I64d bid=%.10f ask=%.10f lots=%.8f estimated_sl_loss=%.8f risk_budget=%.8f estimated_margin=%.8f tp_rule=%s",
         TimeToString(bars[0].time,TIME_DATE|TIME_SECONDS),quote.time_msc,bid,ask,lots,
         lots*g_plan_loss_per_lot,AccountInfoDouble(ACCOUNT_EQUITY)*InpRiskPercent/100.0,g_plan_margin,tp_rule);
      if(InpDryRun)
      {
         PrintFormat("[CHILD_A][DRY_RUN][SELL] %s lots=%s entry=%.*f sl=%.*f tp=%.*f P=%.*f spread_pct=%.1f%%",
                     _Symbol, DoubleToString(lots, GetStepDigits(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP))),
                     digits, bid, digits, sl_price, digits, tp_price, digits, p,
                     (spread_pts / sl_pts) * 100.0);
      }
      else
      {
         if(g_trade.Sell(lots, _Symbol, bid, sl_price, tp_price, "PIV_DUAL_A_S") &&
            (g_trade.ResultRetcode()==TRADE_RETCODE_DONE || g_trade.ResultRetcode()==TRADE_RETCODE_DONE_PARTIAL))
         {
            g_cnt_orders_ok++;
            PrintFormat("[CHILD_A][ORDER_OK][SELL] %s retcode=%u deal=%I64u fill=%.10f order=%I64u lots=%s",
                        _Symbol, g_trade.ResultRetcode(), g_trade.ResultDeal(), g_trade.ResultPrice(), g_trade.ResultOrder(),
                        DoubleToString(lots, GetStepDigits(SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP))));
         }
         else
         {
            g_cnt_orders_fail++;
            PrintFormat("[CHILD_A][ORDER_FAIL][SELL] %s retcode=%u desc=%s",
                        _Symbol, g_trade.ResultRetcode(), g_trade.ResultRetcodeDescription());
         }
      }
   }
}

