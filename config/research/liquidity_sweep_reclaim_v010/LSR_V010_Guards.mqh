#ifndef LSR_V010_GUARDS_MQH
#define LSR_V010_GUARDS_MQH
// Adapts the supplied guard patterns; no example broker numbers are adopted.
#include "D1PivotGuard.mqh"
#include "LSR_V010_Pins.mqh"
bool g_lsrStartupValidated=false;

bool LSR_InitFailure(const string reason)
{
   Print("LSR|FAIL_CLOSED|ONINIT|",reason);
   return false;
}

bool LSR_ValidPinHash(const string value)
{
   if(StringLen(value)!=64) return false;
   for(int i=0;i<64;i++)
   {
      ushort c=StringGetCharacter(value,i);
      if(!((c>='0' && c<='9') || (c>='a' && c<='f'))) return false;
   }
   return value!=StringFormat("%064d",0);
}

bool LSR_CheckDouble(const ENUM_SYMBOL_INFO_DOUBLE property,const double expected)
{
   double actual=0;
   ResetLastError();
   if(!SymbolInfoDouble(_Symbol,property,actual) || GetLastError()!=0 ||
      !MathIsValidNumber(actual) || !MathIsValidNumber(expected) || actual!=expected)
   {
      PrintFormat("LSR|FAIL_CLOSED|SYMBOL_DOUBLE|property=%d|expected=%.17g|actual=%.17g|error=%d",(int)property,expected,actual,GetLastError());
      return false;
   }
   return true;
}

bool LSR_CheckLong(const ENUM_SYMBOL_INFO_INTEGER property,const long expected)
{
   long actual=0;
   ResetLastError();
   if(!SymbolInfoInteger(_Symbol,property,actual) || GetLastError()!=0 || actual!=expected)
   {
      PrintFormat("LSR|FAIL_CLOSED|SYMBOL_INTEGER|property=%d|expected=%I64d|actual=%I64d|error=%d",(int)property,expected,actual,GetLastError());
      return false;
   }
   return true;
}

bool LSR_CheckString(const ENUM_SYMBOL_INFO_STRING property,const string expected)
{
   string actual="";
   ResetLastError();
   if(expected=="" || !SymbolInfoString(_Symbol,property,actual) || GetLastError()!=0 || actual!=expected)
      return LSR_InitFailure("CURRENCY_PROPERTY_MISMATCH_OR_UNPINNED");
   return true;
}

bool LSR_ValidateLockedInputs()
{
   if(InpTimeframe != 0) return LSR_InitFailure("INPUT_MISMATCH|InpTimeframe|expected=0");
   if(InpAutoEntry != true) return LSR_InitFailure("INPUT_MISMATCH|InpAutoEntry|expected=true");
   if(InpTrendTf != 16385) return LSR_InitFailure("INPUT_MISMATCH|InpTrendTf|expected=16385");
   if(InpTrendEmaLen != 50) return LSR_InitFailure("INPUT_MISMATCH|InpTrendEmaLen|expected=50");
   if(InpTrendUse3Ema != false) return LSR_InitFailure("INPUT_MISMATCH|InpTrendUse3Ema|expected=false");
   if(InpRequire1HTrend != true) return LSR_InitFailure("INPUT_MISMATCH|InpRequire1HTrend|expected=true");
   if(InpRequirePivot != true) return LSR_InitFailure("INPUT_MISMATCH|InpRequirePivot|expected=true");
   if(InpRequireEmaAlign != true) return LSR_InitFailure("INPUT_MISMATCH|InpRequireEmaAlign|expected=true");
   if(InpRequireRsiRange != true) return LSR_InitFailure("INPUT_MISMATCH|InpRequireRsiRange|expected=true");
   if(InpRsiMinLong != 30.0) return LSR_InitFailure("INPUT_MISMATCH|InpRsiMinLong|expected=30.0");
   if(InpRsiMaxLong != 70.0) return LSR_InitFailure("INPUT_MISMATCH|InpRsiMaxLong|expected=70.0");
   if(InpRsiMinShort != 30.0) return LSR_InitFailure("INPUT_MISMATCH|InpRsiMinShort|expected=30.0");
   if(InpRsiMaxShort != 70.0) return LSR_InitFailure("INPUT_MISMATCH|InpRsiMaxShort|expected=70.0");
   if(InpRequireRsiDiv != false) return LSR_InitFailure("INPUT_MISMATCH|InpRequireRsiDiv|expected=false");
   if(InpEmaFast != 21) return LSR_InitFailure("INPUT_MISMATCH|InpEmaFast|expected=21");
   if(InpEmaMid != 55) return LSR_InitFailure("INPUT_MISMATCH|InpEmaMid|expected=55");
   if(InpEmaSlow != 100) return LSR_InitFailure("INPUT_MISMATCH|InpEmaSlow|expected=100");
   if(InpRsiPeriod != 14) return LSR_InitFailure("INPUT_MISMATCH|InpRsiPeriod|expected=14");
   if(InpSwingLookback != 14) return LSR_InitFailure("INPUT_MISMATCH|InpSwingLookback|expected=14");
   if(InpMinSwingBars != 3) return LSR_InitFailure("INPUT_MISMATCH|InpMinSwingBars|expected=3");
   if(InpMinSwingAtrMult != 0.5) return LSR_InitFailure("INPUT_MISMATCH|InpMinSwingAtrMult|expected=0.5");
   if(InpPivotTolPoints != 150.0) return LSR_InitFailure("INPUT_MISMATCH|InpPivotTolPoints|expected=150.0");
   if(InpPivotTolAtrMult != 0.5) return LSR_InitFailure("INPUT_MISMATCH|InpPivotTolAtrMult|expected=0.5");
   if(InpSlBufferPoints != 30.0) return LSR_InitFailure("INPUT_MISMATCH|InpSlBufferPoints|expected=30.0");
   if(InpMinRR != 1.5) return LSR_InitFailure("INPUT_MISMATCH|InpMinRR|expected=1.5");
   if(InpMinWickToBodyRatio != 2.0) return LSR_InitFailure("INPUT_MISMATCH|InpMinWickToBodyRatio|expected=2.0");
   if(InpExecutionMode != 1) return LSR_InitFailure("INPUT_MISMATCH|InpExecutionMode|expected=1");
   if(InpCancelLimitAtRR != 1.0) return LSR_InitFailure("INPUT_MISMATCH|InpCancelLimitAtRR|expected=1.0");
   if(InpLimitRetracePct != 0.5) return LSR_InitFailure("INPUT_MISMATCH|InpLimitRetracePct|expected=0.5");
   if(InpRiskPct != 0.5) return LSR_InitFailure("INPUT_MISMATCH|InpRiskPct|expected=0.5");
   if(InpMaxSpreadToSL != 15.0) return LSR_InitFailure("INPUT_MISMATCH|InpMaxSpreadToSL|expected=15.0");
   if(InpCheckMargin != true) return LSR_InitFailure("INPUT_MISMATCH|InpCheckMargin|expected=true");
   if(InpMagicAuto != 20261206) return LSR_InitFailure("INPUT_MISMATCH|InpMagicAuto|expected=20261206");
   if(InpMagicManual != 20261207) return LSR_InitFailure("INPUT_MISMATCH|InpMagicManual|expected=20261207");
   if(InpManageManualTrades != true) return LSR_InitFailure("INPUT_MISMATCH|InpManageManualTrades|expected=true");
   if(InpSlippagePoints != 10) return LSR_InitFailure("INPUT_MISMATCH|InpSlippagePoints|expected=10");
   if(InpPartialTriggerRR != 1.0) return LSR_InitFailure("INPUT_MISMATCH|InpPartialTriggerRR|expected=1.0");
   if(InpPartialClosePct != 0.0) return LSR_InitFailure("INPUT_MISMATCH|InpPartialClosePct|expected=0.0");
   if(InpEnsureNetProfit != true) return LSR_InitFailure("INPUT_MISMATCH|InpEnsureNetProfit|expected=true");
   if(InpBeBufferPoints != 500.0) return LSR_InitFailure("INPUT_MISMATCH|InpBeBufferPoints|expected=500.0");
   if(InpAtrPeriod != 14) return LSR_InitFailure("INPUT_MISMATCH|InpAtrPeriod|expected=14");
   if(InpTrailAtrMult != 2.0) return LSR_InitFailure("INPUT_MISMATCH|InpTrailAtrMult|expected=2.0");
   if(InpTrailStepPoints != 30.0) return LSR_InitFailure("INPUT_MISMATCH|InpTrailStepPoints|expected=30.0");
   if(InpMaxTpRR != 3.5) return LSR_InitFailure("INPUT_MISMATCH|InpMaxTpRR|expected=3.5");
   if(InpUsePartial != false) return LSR_InitFailure("INPUT_MISMATCH|InpUsePartial|expected=false");
   if(InpUseBreakeven != true) return LSR_InitFailure("INPUT_MISMATCH|InpUseBreakeven|expected=true");
   if(InpUseTrail != true) return LSR_InitFailure("INPUT_MISMATCH|InpUseTrail|expected=true");
   if(InpBeTriggerRR != 1.0) return LSR_InitFailure("INPUT_MISMATCH|InpBeTriggerRR|expected=1.0");
   if(InpBeBufferAtrMult != 0.0) return LSR_InitFailure("INPUT_MISMATCH|InpBeBufferAtrMult|expected=0.0");
   if(InpMinSlAtrMult != 0.0) return LSR_InitFailure("INPUT_MISMATCH|InpMinSlAtrMult|expected=0.0");
   if(InpManageMode != 0) return LSR_InitFailure("INPUT_MISMATCH|InpManageMode|expected=0");
   if(InpTradeLongs != true) return LSR_InitFailure("INPUT_MISMATCH|InpTradeLongs|expected=true");
   if(InpTradeShorts != true) return LSR_InitFailure("INPUT_MISMATCH|InpTradeShorts|expected=true");
   if(InpRetryFailedSignals != false) return LSR_InitFailure("INPUT_MISMATCH|InpRetryFailedSignals|expected=false");
   if(InpMaxSignalTries != 3) return LSR_InitFailure("INPUT_MISMATCH|InpMaxSignalTries|expected=3");
   if(InpSignalRetryDelayMs != 2000) return LSR_InitFailure("INPUT_MISMATCH|InpSignalRetryDelayMs|expected=2000");
   if(InpTrailStartRR != 1.0) return LSR_InitFailure("INPUT_MISMATCH|InpTrailStartRR|expected=1.0");
   if(InpMaxSpreadPointsCost != 0.0) return LSR_InitFailure("INPUT_MISMATCH|InpMaxSpreadPointsCost|expected=0.0");
   if(InpGateManualTrades != false) return LSR_InitFailure("INPUT_MISMATCH|InpGateManualTrades|expected=false");
   if(InpMinDailyRangeAtrMult != 0.60) return LSR_InitFailure("INPUT_MISMATCH|InpMinDailyRangeAtrMult|expected=0.60");
   if(InpLogDailyGate != true) return LSR_InitFailure("INPUT_MISMATCH|InpLogDailyGate|expected=true");
   if(InpRegimeGateMode != 1) return LSR_InitFailure("INPUT_MISMATCH|InpRegimeGateMode|expected=1");
   if(InpRegimePrevRangeMult != 1.00) return LSR_InitFailure("INPUT_MISMATCH|InpRegimePrevRangeMult|expected=1.00");
   if(InpRegimeTrendMult != 1.50) return LSR_InitFailure("INPUT_MISMATCH|InpRegimeTrendMult|expected=1.50");
   if(InpLogRegimeGate != true) return LSR_InitFailure("INPUT_MISMATCH|InpLogRegimeGate|expected=true");
   return true;
}

bool LSR_ValidateOnInit()
{
   // Check tester first. Do not reset or zero the historical run-halt state here.
   if(!MQLInfoInteger(MQL_TESTER)) return LSR_InitFailure("NON_TESTER_FORBIDDEN");
   if(MQLInfoInteger(MQL_OPTIMIZATION)) return LSR_InitFailure("OPTIMIZATION_FORBIDDEN");
   if(MQLInfoInteger(MQL_FORWARD)) return LSR_InitFailure("UNREGISTERED_FORWARD_PASS_FORBIDDEN");
   if(_Symbol!="BTCUSD_PINNED") return LSR_InitFailure("WRONG_SYMBOL");
   if(_Period!=PERIOD_M5) return LSR_InitFailure("WRONG_CHART_PERIOD");
   if(!LSR_ValidateLockedInputs()) return false;
   if(!LSR_SPEC_PIN_READY || !LSR_COST_PIN_READY || !LSR_HISTORY_PIN_READY ||
      !LSR_ValidPinHash(LSR_SPEC_SHA256) || !LSR_ValidPinHash(LSR_COST_SHA256) ||
      !LSR_ValidPinHash(LSR_HISTORY_SHA256))
      return LSR_InitFailure("PINNED_SPEC_COST_HISTORY_INCOMPLETE_DO_NOT_RUN");
   if(AccountInfoString(ACCOUNT_CURRENCY)!="USD" || AccountInfoInteger(ACCOUNT_LEVERAGE)!=100 ||
      AccountInfoDouble(ACCOUNT_BALANCE)!=10000.0)
      return LSR_InitFailure("WRONG_ACCOUNT_CURRENCY_LEVERAGE_OR_INITIAL_BALANCE");
   if(!LSR_CheckLong(SYMBOL_CUSTOM,1)) return false;
   if(!LSR_CheckLong(SYMBOL_DIGITS,LSR_EXPECT_DIGITS)) return false;
   if(!LSR_CheckLong(SYMBOL_TRADE_STOPS_LEVEL,LSR_EXPECT_STOPS_LEVEL)) return false;
   if(!LSR_CheckLong(SYMBOL_TRADE_FREEZE_LEVEL,LSR_EXPECT_FREEZE_LEVEL)) return false;
   if(!LSR_CheckLong(SYMBOL_TRADE_CALC_MODE,LSR_EXPECT_CALC_MODE)) return false;
   if(!LSR_CheckLong(SYMBOL_TRADE_MODE,LSR_EXPECT_TRADE_MODE)) return false;
   if(!LSR_CheckLong(SYMBOL_FILLING_MODE,LSR_EXPECT_FILLING_MODE)) return false;
   if(!LSR_CheckLong(SYMBOL_ORDER_MODE,LSR_EXPECT_ORDER_MODE)) return false;
   if(!LSR_CheckLong(SYMBOL_EXPIRATION_MODE,LSR_EXPECT_EXPIRATION_MODE)) return false;
   if(!LSR_CheckLong(SYMBOL_SPREAD_FLOAT,LSR_EXPECT_SPREAD_FLOAT)) return false;
   if(!LSR_CheckLong(SYMBOL_SWAP_MODE,LSR_EXPECT_SWAP_MODE)) return false;
   if(!LSR_CheckLong(SYMBOL_SWAP_ROLLOVER3DAYS,LSR_EXPECT_SWAP_3DAY)) return false;
   if(!LSR_CheckDouble(SYMBOL_POINT,LSR_EXPECT_POINT)) return false;
   if(!LSR_CheckDouble(SYMBOL_TRADE_CONTRACT_SIZE,LSR_EXPECT_CONTRACT_SIZE)) return false;
   if(!LSR_CheckDouble(SYMBOL_TRADE_TICK_SIZE,LSR_EXPECT_TICK_SIZE)) return false;
   if(!LSR_CheckDouble(SYMBOL_TRADE_TICK_VALUE_PROFIT,LSR_EXPECT_TICK_VALUE_PROFIT)) return false;
   if(!LSR_CheckDouble(SYMBOL_TRADE_TICK_VALUE_LOSS,LSR_EXPECT_TICK_VALUE_LOSS)) return false;
   if(!LSR_CheckDouble(SYMBOL_VOLUME_MIN,LSR_EXPECT_VOLUME_MIN)) return false;
   if(!LSR_CheckDouble(SYMBOL_VOLUME_MAX,LSR_EXPECT_VOLUME_MAX)) return false;
   if(!LSR_CheckDouble(SYMBOL_VOLUME_STEP,LSR_EXPECT_VOLUME_STEP)) return false;
   if(!LSR_CheckDouble(SYMBOL_VOLUME_LIMIT,LSR_EXPECT_VOLUME_LIMIT)) return false;
   if(!LSR_CheckDouble(SYMBOL_MARGIN_INITIAL,LSR_EXPECT_MARGIN_INITIAL)) return false;
   if(!LSR_CheckDouble(SYMBOL_MARGIN_MAINTENANCE,LSR_EXPECT_MARGIN_MAINTENANCE)) return false;
   if(!LSR_CheckDouble(SYMBOL_MARGIN_HEDGED,LSR_EXPECT_MARGIN_HEDGED)) return false;
   if(!LSR_CheckDouble(SYMBOL_SWAP_LONG,LSR_EXPECT_SWAP_LONG)) return false;
   if(!LSR_CheckDouble(SYMBOL_SWAP_SHORT,LSR_EXPECT_SWAP_SHORT)) return false;
   if(!LSR_CheckString(SYMBOL_CURRENCY_BASE,LSR_EXPECT_CURRENCY_BASE)) return false;
   if(!LSR_CheckString(SYMBOL_CURRENCY_PROFIT,LSR_EXPECT_CURRENCY_PROFIT)) return false;
   if(!LSR_CheckString(SYMBOL_CURRENCY_MARGIN,LSR_EXPECT_CURRENCY_MARGIN)) return false;
   // Fixed spread pins are matched explicitly; variable spread comes from pinned ticks.
   if(LSR_EXPECT_SPREAD_FLOAT==0 && !LSR_CheckLong(SYMBOL_SPREAD,LSR_EXPECT_SPREAD_POINTS)) return false;
   if(LSR_EXPECT_DIGITS<0 || LSR_EXPECT_DIGITS>8 || LSR_EXPECT_POINT<=0 ||
      LSR_EXPECT_CONTRACT_SIZE<=0 || LSR_EXPECT_TICK_SIZE<=0 ||
      LSR_EXPECT_TICK_VALUE_PROFIT<=0 || LSR_EXPECT_TICK_VALUE_LOSS<=0 ||
      LSR_EXPECT_VOLUME_MIN<=0 || LSR_EXPECT_VOLUME_STEP<=0 ||
      LSR_EXPECT_VOLUME_MAX<LSR_EXPECT_VOLUME_MIN || LSR_EXPECT_TRADE_MODE!=SYMBOL_TRADE_MODE_FULL)
      return LSR_InitFailure("INVALID_PINNED_SYMBOL_MATH");
   TPivots initPivots;
   if(!TryComputeDailyPivots(initPivots,"ONINIT_COMPLETED_D1")) return false;
   PrintFormat("LSR|INIT_GUARDS_PASS|symbol=%s|spec=%s|cost=%s|history=%s|runtime_smoke_unproven",_Symbol,LSR_SPEC_SHA256,LSR_COST_SHA256,LSR_HISTORY_SHA256);
   return true;
}

// Revision 0.10.0-draft.2: no-reset run-level halt after 3 completed net losses.
struct LSRRunPosition
{
   ulong id;
   double entered;
   double exited;
   double net;
   long completed_msc;
   ulong closing_deal;
};
bool g_lsrRunHalted = false;
int g_lsrLoggedStreak = -1;

bool LSR_HaltRun(const string reason)
{
   if(!g_lsrRunHalted) Print("LSR|RUN_HALT|", reason);
   g_lsrRunHalted = true;
   return false;
}

bool LSR_ReconcileRunLossGate()
{
   if(g_lsrRunHalted) return false;
   if(!MQLInfoInteger(MQL_TESTER)) return LSR_HaltRun("NON_TESTER");
   if(!HistorySelect(0, TimeCurrent())) return LSR_HaltRun("HISTORY_SELECT_FAILED");
   LSRRunPosition rows[];
   int total = HistoryDealsTotal();
   for(int i=0; i<total; i++)
   {
      ResetLastError();
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0) return LSR_HaltRun("MISSING_DEAL_TICKET");
      long kind = HistoryDealGetInteger(deal, DEAL_TYPE);
      if(kind == DEAL_TYPE_BALANCE) continue; // tester deposit/cashflow, not position P/L
      double profit = HistoryDealGetDouble(deal, DEAL_PROFIT);
      double commission = HistoryDealGetDouble(deal, DEAL_COMMISSION);
      double swap = HistoryDealGetDouble(deal, DEAL_SWAP);
      double fee = HistoryDealGetDouble(deal, DEAL_FEE);
      if(GetLastError()!=0 || !MathIsValidNumber(profit) || !MathIsValidNumber(commission) ||
         !MathIsValidNumber(swap) || !MathIsValidNumber(fee)) return LSR_HaltRun("INVALID_CHARGE_STATE");
      if(kind != DEAL_TYPE_BUY && kind != DEAL_TYPE_SELL)
      {
         if(profit!=0 || commission!=0 || swap!=0 || fee!=0)
            return LSR_HaltRun("UNALLOCATED_NON_POSITION_CHARGE");
         continue;
      }
      string symbol = HistoryDealGetString(deal, DEAL_SYMBOL);
      ulong magic = (ulong)HistoryDealGetInteger(deal, DEAL_MAGIC);
      if(symbol != _Symbol || magic != InpMagicAuto) return LSR_HaltRun("UNEXPECTED_TRADE_POPULATION");
      ulong pid = (ulong)HistoryDealGetInteger(deal, DEAL_POSITION_ID);
      long entry = HistoryDealGetInteger(deal, DEAL_ENTRY);
      long time_msc = HistoryDealGetInteger(deal, DEAL_TIME_MSC);
      double volume = HistoryDealGetDouble(deal, DEAL_VOLUME);
      if(GetLastError()!=0 || pid==0 || time_msc<=0 || !MathIsValidNumber(volume) || volume<=0)
         return LSR_HaltRun("INVALID_POSITION_STATE");
      int index=-1;
      for(int j=0; j<ArraySize(rows); j++) if(rows[j].id==pid) { index=j; break; }
      if(index<0)
      {
         index=ArraySize(rows);
         if(ArrayResize(rows,index+1)!=index+1) return LSR_HaltRun("STATE_ALLOCATION_FAILED");
         rows[index].id=pid; rows[index].entered=0; rows[index].exited=0;
         rows[index].net=0; rows[index].completed_msc=0; rows[index].closing_deal=0;
      }
      rows[index].net += profit+commission+swap+fee;
      if(entry==DEAL_ENTRY_IN) rows[index].entered += volume;
      else if(entry==DEAL_ENTRY_OUT)
      {
         rows[index].exited += volume;
         if(time_msc>rows[index].completed_msc ||
            (time_msc==rows[index].completed_msc && deal>rows[index].closing_deal))
         { rows[index].completed_msc=time_msc; rows[index].closing_deal=deal; }
      }
      else return LSR_HaltRun("UNSUPPORTED_REVERSAL_OR_CLOSE_BY");
   }
   // Validate whole-position completion. Partial fills do not count as outcomes.
   for(int i=0; i<ArraySize(rows); i++)
   {
      if(rows[i].entered<=0 || rows[i].exited>rows[i].entered+0.00000001 ||
         !MathIsValidNumber(rows[i].net)) return LSR_HaltRun("UNRECONCILED_POSITION");
      if(MathAbs(rows[i].entered-rows[i].exited)>0.00000001)
      {
         bool found=false;
         for(int j=0; j<PositionsTotal(); j++)
         {
            if(PositionGetTicket(j)==0) return LSR_HaltRun("POSITION_LOOKUP_FAILED");
            if((ulong)PositionGetInteger(POSITION_IDENTIFIER)==rows[i].id &&
               MathAbs(PositionGetDouble(POSITION_VOLUME)-(rows[i].entered-rows[i].exited))<=0.00000001)
               found=true;
         }
         if(!found) return LSR_HaltRun("MISSING_OPEN_VOLUME");
         rows[i].completed_msc=0;
      }
   }
   // Complete-position timestamp order, with closing-deal ID as deterministic tie-break.
   for(int i=0; i<ArraySize(rows); i++)
      for(int j=i+1; j<ArraySize(rows); j++)
         if(rows[j].completed_msc<rows[i].completed_msc ||
            (rows[j].completed_msc==rows[i].completed_msc && rows[j].closing_deal<rows[i].closing_deal))
         { LSRRunPosition temp=rows[i]; rows[i]=rows[j]; rows[j]=temp; }
   int streak=0;
   for(int i=0; i<ArraySize(rows); i++)
   {
      if(rows[i].completed_msc==0) continue;
      streak = rows[i].net<0 ? streak+1 : 0;
      if(streak>=3) return LSR_HaltRun("THREE_CONSECUTIVE_COMPLETED_NET_LOSSES_NO_RESET");
   }
   if(streak!=g_lsrLoggedStreak)
   { PrintFormat("LSR|RUN_STREAK|count=%d|halted=false", streak); g_lsrLoggedStreak=streak; }
   return true;
}

// Sole new-entry gate; no epsilon reclassification or event-only duplicate tracking.
bool LSR_CanOpenNewTrade()
{
   if(!g_lsrStartupValidated) return LSR_HaltRun("STARTUP_NOT_VALIDATED");
   return LSR_ReconcileRunLossGate();
}
#endif
