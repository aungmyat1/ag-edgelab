#ifndef P148_VOLSPREAD_FILTER_V1
#define P148_VOLSPREAD_FILTER_V1
#include "P148_TfHelpers.pinned.mqh"
#include "P148_VolSpreadRules.mqh"

struct SP148VsCounters
{
   long candidates_seen,passed,rej_low_atr,rej_low_range,rej_high_range;
   long rej_spread_ratio,eval_errors,bypassed,overlap;
   long invalid_handle,copy_failed,invalid_point,invalid_geometry,lookahead;
   long error_parameters,mask_counts[16];
};
SP148VsCounters g_vs[3];
long g_vs_handles_created=0;

bool P148VsError(const int slot,const string reason,bool &pass_out,string &reason_out)
{
   pass_out=false; reason_out=reason; g_vs[slot].eval_errors++;
   if(reason=="invalid_handle") g_vs[slot].invalid_handle++;
   else if(reason=="copy_failed") g_vs[slot].copy_failed++;
   else if(reason=="invalid_point") g_vs[slot].invalid_point++;
   else if(reason=="lookahead") g_vs[slot].lookahead++;
   else if(reason=="invalid_geometry") g_vs[slot].invalid_geometry++;
   else g_vs[slot].error_parameters++;
   return false;
}

bool EvalAtrRangeAndSpreadFilterTf(const string symbol,const ENUM_TIMEFRAMES tf,
   const int shift,const bool enabled,const MqlTick &tick,const double entry_price,
   const double stop_loss_price,const double min_atr_price,const double min_ratio,
   const double max_ratio,const double max_spread,bool &pass_out,string &reason_out)
{
   int slot=TfHelperSlot(tf); g_vs[slot].candidates_seen++;
   pass_out=false; reason_out="";
   if(!enabled)
   {
      g_vs[slot].passed++; g_vs[slot].bypassed++;
      pass_out=true; reason_out="disabled"; return true;
   }
   if(shift<1) return P148VsError(slot,"lookahead",pass_out,reason_out);
   if(tf!=PERIOD_M5 && tf!=PERIOD_M15)
      return P148VsError(slot,"invalid_timeframe",pass_out,reason_out);
   double point=0;
   if(!SymbolInfoDouble(symbol,SYMBOL_POINT,point) ||
      !MathIsValidNumber(point) || point<=0)
      return P148VsError(slot,"invalid_point",pass_out,reason_out);
   double sl_dist=MathAbs(entry_price-stop_loss_price);
   if(!MathIsValidNumber(entry_price) || entry_price<=0 ||
      !MathIsValidNumber(stop_loss_price) || stop_loss_price<=0 ||
      !MathIsValidNumber(sl_dist) || sl_dist<=0 ||
      !MathIsValidNumber(tick.ask) || !MathIsValidNumber(tick.bid) ||
      tick.bid<=0 || tick.ask<tick.bid)
      return P148VsError(slot,"invalid_geometry",pass_out,reason_out);
   if(tick.time<=0 || tick.time>TimeCurrent())
      return P148VsError(slot,"lookahead",pass_out,reason_out);
   MqlRates rates[]; datetime next_open[]; double values[];
   ArraySetAsSeries(rates,true); ArraySetAsSeries(next_open,true);
   ArraySetAsSeries(values,true);
   // shift-1 is timestamp-only, never a forming-bar OHLC/indicator read.
   if(CopyRates(symbol,tf,shift,1,rates)!=1 ||
      CopyTime(symbol,tf,shift-1,1,next_open)!=1)
      return P148VsError(slot,"copy_failed",pass_out,reason_out);
   int seconds=PeriodSeconds(tf);
   if(seconds<=0 || rates[0].time<=0 || rates[0].time>=next_open[0] ||
      next_open[0]>TimeCurrent() || rates[0].time+seconds>TimeCurrent())
      return P148VsError(slot,"lookahead",pass_out,reason_out);
   if(!MathIsValidNumber(rates[0].high) || !MathIsValidNumber(rates[0].low) ||
      rates[0].low<=0 || rates[0].high<rates[0].low)
      return P148VsError(slot,"invalid_geometry",pass_out,reason_out);
   int before=TfHelperHandlesAlive();
   int cache=TfHelperAtrCacheGet(symbol,tf,14);
   g_vs_handles_created+=TfHelperHandlesAlive()-before;
   if(cache<0 || g_atr_cache[cache].h_atr==INVALID_HANDLE)
      return P148VsError(slot,"invalid_handle",pass_out,reason_out);
   int handle=g_atr_cache[cache].h_atr;
   if(BarsCalculated(handle)<14+shift || CopyBuffer(handle,0,shift,1,values)!=1)
      return P148VsError(slot,"copy_failed",pass_out,reason_out);
   double spread_to_sl_pct=100.0*(tick.ask-tick.bid)/sl_dist;
   int mask=0;
   int result=P148VsClassify(values[0],rates[0].high-rates[0].low,spread_to_sl_pct,
                            min_atr_price,min_ratio,max_ratio,max_spread,mask);
   if(result==VS_ERROR) return P148VsError(slot,"invalid_parameters_or_value",pass_out,reason_out);
   g_vs[slot].mask_counts[mask]++;
   if(mask!=0 && (mask&(mask-1))!=0) g_vs[slot].overlap++;
   if(result==VS_LOW_ATR) { g_vs[slot].rej_low_atr++; reason_out="low_atr"; }
   else if(result==VS_LOW_RANGE) { g_vs[slot].rej_low_range++; reason_out="low_range"; }
   else if(result==VS_HIGH_RANGE) { g_vs[slot].rej_high_range++; reason_out="high_range"; }
   else if(result==VS_SPREAD) { g_vs[slot].rej_spread_ratio++; reason_out="spread_ratio"; }
   else { g_vs[slot].passed++; pass_out=true; reason_out="pass"; }
   return true;
}

void P148VsPrintAndRelease()
{
   for(int i=0;i<3;i++)
   {
      long accounted=g_vs[i].passed+g_vs[i].rej_low_atr+g_vs[i].rej_low_range+
                     g_vs[i].rej_high_range+g_vs[i].rej_spread_ratio+g_vs[i].eval_errors;
      PrintFormat("VOLSPREAD_V1 tf=%s candidates_seen=%I64d passed=%I64d rej_low_atr=%I64d rej_low_range=%I64d rej_high_range=%I64d rej_spread_ratio=%I64d eval_errors=%I64d bypassed=%I64d overlap=%I64d closure=%s",
         TfHelperSlotName(i),g_vs[i].candidates_seen,g_vs[i].passed,g_vs[i].rej_low_atr,
         g_vs[i].rej_low_range,g_vs[i].rej_high_range,g_vs[i].rej_spread_ratio,
         g_vs[i].eval_errors,g_vs[i].bypassed,g_vs[i].overlap,
         accounted==g_vs[i].candidates_seen ? "PASS" : "FAIL");
      PrintFormat("VOLSPREAD_ERRORS tf=%s invalid_handle=%I64d copy_failed=%I64d invalid_point=%I64d invalid_geometry=%I64d lookahead=%I64d parameters=%I64d",
         TfHelperSlotName(i),g_vs[i].invalid_handle,g_vs[i].copy_failed,g_vs[i].invalid_point,
         g_vs[i].invalid_geometry,g_vs[i].lookahead,g_vs[i].error_parameters);
      for(int mask=0;mask<16;mask++)
         if(g_vs[i].mask_counts[mask]>0)
            PrintFormat("VOLSPREAD_MASK tf=%s mask=%d count=%I64d",TfHelperSlotName(i),mask,g_vs[i].mask_counts[mask]);
   }
   int release_requests=TfHelperReleaseAll();
   PrintFormat("VOLSPREAD_LIFECYCLE handles_created=%I64d release_requests=%d logical_alive_after=%d physical_release=NOT_PROVEN_IN_TESTER",
               g_vs_handles_created,release_requests,TfHelperHandlesAlive());
}
#endif
