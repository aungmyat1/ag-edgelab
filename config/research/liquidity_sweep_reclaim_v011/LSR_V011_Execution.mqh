#ifndef LSR_V011_EXECUTION_MQH
#define LSR_V011_EXECUTION_MQH
// Separate engineering child. Never reprices, retries, or converts to market.
const string LSR11_LOCK_KEY="LSR_V011_SUBMISSION_UNRESOLVED";
uint g_lsr11LastRetcode=0;
bool g_lsr11Locked=false;
uint LSR11_LastRetcode() { return g_lsr11LastRetcode; }

bool LSR11_ExecutionUnlocked()
{
   if(!MQLInfoInteger(MQL_TESTER) || !g_lsrStartupValidated) return false;
   // A leftover intent is quarantined even after EA reinitialization.
   // A new isolated job must explicitly reconcile any leftover agent state.
   if(g_lsr11Locked || GlobalVariableCheck(LSR11_LOCK_KEY))
   { Print("LSR11|FAIL_CLOSED|UNRESOLVED_SUBMISSION"); return false; }
   return true;
}

bool LSR11_OnGrid(const double value,const double step)
{
   if(!MathIsValidNumber(value) || !MathIsValidNumber(step) || value<=0 || step<=0) return false;
   double units=value/step;
   // Floating-point representation tolerance, NOT price snapping.
   return MathIsValidNumber(units) && MathAbs(units-MathRound(units))<=1e-7;
}

bool LSR11_Accepted(const bool sent,const uint code,const ulong order,const ulong deal)
{
   return sent && ((code==TRADE_RETCODE_PLACED && order>0) ||
                   (code==TRADE_RETCODE_DONE && (order>0 || deal>0)));
}

bool LSR11_DefiniteRejection(const uint code)
{
   switch(code)
   {
      case TRADE_RETCODE_REJECT:
      case TRADE_RETCODE_INVALID:
      case TRADE_RETCODE_INVALID_VOLUME:
      case TRADE_RETCODE_INVALID_PRICE:
      case TRADE_RETCODE_INVALID_STOPS:
      case TRADE_RETCODE_TRADE_DISABLED:
      case TRADE_RETCODE_MARKET_CLOSED:
      case TRADE_RETCODE_NO_MONEY:
      case TRADE_RETCODE_INVALID_EXPIRATION:
      case TRADE_RETCODE_INVALID_FILL: return true;
   }
   return false; // timeout/connection/partial/unknown: no automatic resubmission
}

bool LSR11_ReadDouble(const ENUM_SYMBOL_INFO_DOUBLE prop,double &value)
{
   ResetLastError();
   return SymbolInfoDouble(_Symbol,prop,value) && GetLastError()==0 && MathIsValidNumber(value);
}

bool LSR11_ReadLong(const ENUM_SYMBOL_INFO_INTEGER prop,long &value)
{
   ResetLastError();
   return SymbolInfoInteger(_Symbol,prop,value) && GetLastError()==0;
}

bool LSR11_SendLimit(const bool buy,const double volume,const double entry,const double sl,
                     const double tp,const string tag,const ulong magic,const datetime signalBar)
{
   g_lsr11LastRetcode=0;
   if(!LSR11_ExecutionUnlocked()) return false;
   MqlTick quote={};
   ResetLastError();
   if(!SymbolInfoTick(_Symbol,quote) || GetLastError()!=0 || quote.time_msc<=0 ||
      !MathIsValidNumber(quote.bid) || !MathIsValidNumber(quote.ask) || quote.bid<=0 || quote.ask<quote.bid)
   { Print("LSR11|REJECT_BEFORE_SEND|QUOTE_INVALID"); return false; }
   double tickSize=0,point=0,minVol=0,maxVol=0,step=0;
   long mode=0,orders=0,stops=0,expiry=0;
   if(!LSR11_ReadDouble(SYMBOL_TRADE_TICK_SIZE,tickSize) || !LSR11_ReadDouble(SYMBOL_POINT,point) ||
      !LSR11_ReadDouble(SYMBOL_VOLUME_MIN,minVol) || !LSR11_ReadDouble(SYMBOL_VOLUME_MAX,maxVol) ||
      !LSR11_ReadDouble(SYMBOL_VOLUME_STEP,step) || !LSR11_ReadLong(SYMBOL_TRADE_MODE,mode) ||
      !LSR11_ReadLong(SYMBOL_ORDER_MODE,orders) || !LSR11_ReadLong(SYMBOL_TRADE_STOPS_LEVEL,stops) ||
      !LSR11_ReadLong(SYMBOL_EXPIRATION_MODE,expiry) || point<=0 || stops<0)
   { Print("LSR11|REJECT_BEFORE_SEND|SYMBOL_READ_FAILED"); return false; }
   if(!LSR11_OnGrid(entry,tickSize) || !LSR11_OnGrid(sl,tickSize) || !LSR11_OnGrid(tp,tickSize) ||
      !LSR11_OnGrid(volume,step) || volume<minVol || volume>maxVol)
   { PrintFormat("LSR11|REJECT_BEFORE_SEND|GRID_OR_VOLUME|signal=%I64d|entry=%.17g|sl=%.17g|tp=%.17g|volume=%.17g|tick=%.17g|step=%.17g",(long)signalBar,entry,sl,tp,volume,tickSize,step); return false; }
   bool directionAllowed=(mode==SYMBOL_TRADE_MODE_FULL ||
                          (buy && mode==SYMBOL_TRADE_MODE_LONGONLY) ||
                          (!buy && mode==SYMBOL_TRADE_MODE_SHORTONLY));
   double distance=stops*point;
   double risk=(buy ? entry-sl : sl-entry);
   double reward=(buy ? tp-entry : entry-tp);
   double quoteDistance=(buy ? quote.ask-entry : entry-quote.bid);
   double spread=quote.ask-quote.bid;
   if(!directionAllowed || (orders&SYMBOL_ORDER_LIMIT)==0 || (orders&SYMBOL_ORDER_SL)==0 ||
      (orders&SYMBOL_ORDER_TP)==0 || (expiry&SYMBOL_EXPIRATION_GTC)==0 ||
      risk<=0 || reward<=0 || quoteDistance<=0 || quoteDistance<distance ||
      risk<distance || reward<distance || reward/risk<InpMinRR ||
      (InpMaxSpreadToSL>0 && spread/risk*100.0>InpMaxSpreadToSL))
   { PrintFormat("LSR11|REJECT_BEFORE_SEND|SIDE_DISTANCE_MODE_RR_SPREAD|signal=%I64d|risk=%.17g|reward=%.17g|quote_distance=%.17g|minimum=%.17g|spread=%.17g",(long)signalBar,risk,reward,quoteDistance,distance,spread); return false; }
   MqlTradeRequest request={}; MqlTradeCheckResult check={}; MqlTradeResult result={};
   request.action=TRADE_ACTION_PENDING; request.symbol=_Symbol; request.magic=magic;
   request.type=(buy ? ORDER_TYPE_BUY_LIMIT : ORDER_TYPE_SELL_LIMIT);
   request.volume=volume; request.price=entry; request.sl=sl; request.tp=tp;
   request.type_time=ORDER_TIME_GTC;
   // Native documented policy for pending orders, independent of market FOK/IOC flags.
   request.type_filling=ORDER_FILLING_RETURN;
   request.deviation=InpSlippagePoints; request.comment=tag;
   PrintFormat("LSR11|INTENT|signal=%I64d|branch=%s|magic=%I64u|type=%d|quote_msc=%I64d|bid=%.17g|ask=%.17g|entry=%.17g|sl=%.17g|tp=%.17g|lots=%.17g|risk_price=%.17g|rr=%.17g|spread_pct=%.17g",
               (long)signalBar,tag,magic,(int)request.type,quote.time_msc,quote.bid,quote.ask,entry,sl,tp,volume,risk,reward/risk,spread/risk*100.0);
   ResetLastError();
   bool checked=OrderCheck(request,check); int checkError=GetLastError();
   PrintFormat("LSR11|CHECK|signal=%I64d|ok=%d|retcode=%u|error=%d|margin=%.17g|free=%.17g|comment=%s",(long)signalBar,checked,check.retcode,checkError,check.margin,check.margin_free,check.comment);
   // Official OrderCheck example reports retcode=0 on success (not send's 10009).
   if(!checked || checkError!=0 || check.retcode!=0)
   { g_lsr11LastRetcode=check.retcode; return false; }
   // No changes to request after checking; durable intent written before send.
   g_lsr11Locked=true;
   ResetLastError();
   if(GlobalVariableSet(LSR11_LOCK_KEY,1)==0 || GetLastError()!=0)
   { Print("LSR11|FAIL_CLOSED|INTENT_STATE_WRITE_FAILED"); return false; }
   GlobalVariablesFlush();
   ResetLastError(); bool sent=OrderSend(request,result); int sendError=GetLastError();
   g_lsr11LastRetcode=result.retcode;
   bool accepted=LSR11_Accepted(sent,result.retcode,result.order,result.deal);
   PrintFormat("LSR11|SEND|signal=%I64d|bool=%d|retcode=%u|external=%d|error=%d|order=%I64u|deal=%I64u|request_id=%u|accepted=%d|comment=%s",
               (long)signalBar,sent,result.retcode,result.retcode_external,sendError,result.order,result.deal,result.request_id,accepted,result.comment);
   if(accepted || (LSR11_DefiniteRejection(result.retcode) && result.order==0 && result.deal==0))
   {
      if(!GlobalVariableDel(LSR11_LOCK_KEY))
      { Print("LSR11|FAIL_CLOSED|INTENT_CLEAR_FAILED"); return accepted; }
      GlobalVariablesFlush(); g_lsr11Locked=false;
   }
   else Print("LSR11|FAIL_CLOSED|SUBMISSION_AMBIGUOUS_RECONCILE_BEFORE_NEW_JOB");
   return accepted;
}
#endif
