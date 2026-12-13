#ifndef P1489_ATTEMPT_TRACE_V1
#define P1489_ATTEMPT_TRACE_V1
// Observation only: no strategy globals, prices, lots, flags or return values are changed.
long obs_signals=0,obs_ends=0,obs_attempts=0,obs_results=0,obs_true=0;
long obs_signal_id=0,obs_attempt_id=0;
bool obs_active=false,obs_side=false;
datetime obs_bar=0;
string obs_reason="NONE";
MqlTick obs_quote;
bool obs_quote_ok=false,obs_risk_entered=false,obs_risk_quote=false;
bool obs_risk_passed=false,obs_request=false,obs_request_bool=false;
bool obs_min_stop_read=false;
bool obs_margin_called=false,obs_margin_ok=false;
double obs_entry=0,obs_sl=0,obs_tp=0,obs_lots=0,obs_raw_lots=0;
double obs_risk_ask=0,obs_risk_bid=0,obs_spread_pct=0,obs_min_stop=0;
double obs_margin_required=0,obs_margin_free=0;
uint obs_retcode=0;
ulong obs_order=0,obs_deal=0;

string ObsEscape(string value)
{
   StringReplace(value,"\\","\\\\");
   StringReplace(value,"\"","\\\"");
   StringReplace(value,"\r","\\r");
   StringReplace(value,"\n","\\n");
   StringReplace(value,"\t","\\t");
   return value;
}
string ObsB(const bool value) { return value ? "true" : "false"; }
string ObsN(const double value) { return DoubleToString(value,16); }
void ObsEmit(const string payload) { Print("P1489_OBS ",payload); }

void ObsSignalEnd(const string disposition)
{
   if(!obs_active) return;
   obs_ends++;
   ObsEmit(StringFormat("{\"type\":\"signal_end\",\"signal\":%I64d,\"disposition\":\"%s\"}",
      obs_signal_id,ObsEscape(disposition)));
   obs_active=false;
}

void ObsSignalStart(const long id,const datetime bar,const bool side,
                    const double entry,const double stop,const double tp)
{
   if(obs_active) ObsSignalEnd("TRACE_REPLACED_ACTIVE");
   obs_active=true; obs_signal_id=id; obs_bar=bar; obs_side=side; obs_signals++;
   ObsEmit(StringFormat("{\"type\":\"signal\",\"signal\":%I64d,\"bar_server\":\"%s\",\"side\":\"%s\",\"entry\":\"%s\",\"stop\":\"%s\",\"tp\":\"%s\"}",
      id,TimeToString(bar,TIME_DATE|TIME_SECONDS),side ? "BUY" : "SELL",ObsN(entry),ObsN(stop),ObsN(tp)));
}

void ObsAttemptBegin(const bool side,const double entry,const double stop,const double tp)
{
   obs_attempt_id=++obs_attempts; obs_side=side; obs_entry=entry; obs_sl=stop; obs_tp=tp;
   obs_reason="NONE"; ZeroMemory(obs_quote); obs_quote_ok=false;
   obs_risk_entered=false; obs_risk_quote=false; obs_risk_passed=false;
   obs_request=false; obs_request_bool=false; obs_retcode=0; obs_order=0; obs_deal=0;
   obs_lots=0; obs_raw_lots=0; obs_risk_ask=0; obs_risk_bid=0; obs_spread_pct=0;
   obs_min_stop=0; obs_min_stop_read=false; obs_margin_called=false; obs_margin_ok=false;
   obs_margin_required=0; obs_margin_free=0;
}

bool ObsReject(const string reason) { obs_reason=reason; return false; }
bool ObsPropagateFailure() { return false; }
bool ObsReadQuote(const string symbol,MqlTick &quote)
{
   bool result=SymbolInfoTick(symbol,quote);
   obs_quote=quote; obs_quote_ok=result;
   return result;
}
string ObsQuoteFailureReason(const MqlTick &quote,const bool side,const double level)
{
   if(!obs_quote_ok) return "QUOTE_READ_FAILED";
   if(quote.bid<=0 || quote.ask<quote.bid) return "INVALID_QUOTE";
   if(level<=0) return "INVALID_PIVOT_LEVEL";
   if(side ? level>=quote.ask : level<=quote.bid) return "PIVOT_WRONG_SIDE_OF_MARKET";
   return "UNCLASSIFIED_QUOTE_FAILURE";
}
void ObsGeometry(const double entry,const double stop)
{ obs_entry=entry; obs_sl=stop; }
void ObsRiskEntry(const double entry,const double stop)
{ obs_risk_entered=true; ObsGeometry(entry,stop); }
void ObsBrokerMinimum(const double minimum) { obs_min_stop=minimum; obs_min_stop_read=true; }
void ObsRiskQuote(const double ask,const double bid,const double ratio,const double minimum)
{ obs_risk_quote=true; obs_risk_ask=ask; obs_risk_bid=bid; obs_spread_pct=ratio; obs_min_stop=minimum; }
void ObsLots(const double raw,const double lots) { obs_raw_lots=raw; obs_lots=lots; }
void ObsRiskPass() { obs_risk_passed=true; }
bool ObsOrderCalcMargin(const ENUM_ORDER_TYPE type,const string symbol,const double volume,
                       const double price,double &margin)
{
   bool result=OrderCalcMargin(type,symbol,volume,price,margin);
   obs_margin_called=true; obs_margin_ok=result; obs_margin_required=margin;
   return result;
}
void ObsFreeMargin(const double value) { obs_margin_free=value; }
void ObsTradeResult(const bool result,const double price,const double stop,
                    const double tp,const double lots)
{
   obs_request=true; obs_request_bool=result; obs_entry=price; obs_sl=stop; obs_tp=tp; obs_lots=lots;
   obs_retcode=trade.ResultRetcode(); obs_order=trade.ResultOrder(); obs_deal=trade.ResultDeal();
}
bool ObsBuyLimit(const double volume,const double price,const string symbol,const double sl,
                 const double tp,const ENUM_ORDER_TYPE_TIME time_type,const datetime expiry,const string comment)
{
   bool result=trade.BuyLimit(volume,price,symbol,sl,tp,time_type,expiry,comment);
   ObsTradeResult(result,price,sl,tp,volume);
   return result;
}
bool ObsSellLimit(const double volume,const double price,const string symbol,const double sl,
                  const double tp,const ENUM_ORDER_TYPE_TIME time_type,const datetime expiry,const string comment)
{
   bool result=trade.SellLimit(volume,price,symbol,sl,tp,time_type,expiry,comment);
   ObsTradeResult(result,price,sl,tp,volume);
   return result;
}

void ObsAttemptEnd(const bool returned,const int retry)
{
   obs_results++; if(returned) obs_true++;
   if(obs_reason=="NONE") obs_reason=returned ? "RETURN_TRUE" : "UNCLASSIFIED_RETURN_FALSE";
   string row=StringFormat("{\"type\":\"attempt\",\"attempt\":%I64d,\"signal\":%I64d,\"retry\":%d,\"server\":\"%s\",\"side\":\"%s\",\"symbol\":\"%s\",\"entry\":\"%s\",\"stop\":\"%s\",\"tp\":\"%s\",\"quote_read\":%s,\"quote_time\":%I64d,\"ask\":\"%s\",\"bid\":\"%s\",",
      obs_attempt_id,obs_signal_id,retry,TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS),
      obs_side ? "BUY" : "SELL",ObsEscape(_Symbol),ObsN(obs_entry),ObsN(obs_sl),ObsN(obs_tp),
      ObsB(obs_quote_ok),(long)obs_quote.time,ObsN(obs_quote.ask),ObsN(obs_quote.bid));
   row+=StringFormat("\"risk_entered\":%s,\"risk_quote_read\":%s,\"risk_ask\":\"%s\",\"risk_bid\":\"%s\",\"spread_to_stop_pct\":\"%s\",\"broker_min_read\":%s,\"broker_min_stop\":\"%s\",\"raw_lots\":\"%s\",\"lots\":\"%s\",\"risk_passed\":%s,",
      ObsB(obs_risk_entered),ObsB(obs_risk_quote),ObsN(obs_risk_ask),ObsN(obs_risk_bid),
      ObsN(obs_spread_pct),ObsB(obs_min_stop_read),ObsN(obs_min_stop),ObsN(obs_raw_lots),ObsN(obs_lots),ObsB(obs_risk_passed));
   row+=StringFormat("\"margin_called\":%s,\"margin_ok\":%s,\"margin_required\":\"%s\",\"margin_free\":\"%s\",\"request_called\":%s,\"request_bool\":%s,\"retcode\":%u,\"order\":%I64u,\"deal\":%I64u,\"returned\":%s,\"reason\":\"%s\"}",
      ObsB(obs_margin_called),ObsB(obs_margin_ok),ObsN(obs_margin_required),ObsN(obs_margin_free),
      ObsB(obs_request),ObsB(obs_request_bool),obs_retcode,obs_order,obs_deal,ObsB(returned),ObsEscape(obs_reason));
   ObsEmit(row);
}

void ObsFinish(const long parent_signals,const long parent_attempts)
{
   ObsSignalEnd("ALGORITHM_END_ACTIVE");
   ObsEmit(StringFormat("{\"type\":\"summary\",\"signals\":%I64d,\"signal_ends\":%I64d,\"attempts\":%I64d,\"results\":%I64d,\"returned_true\":%I64d,\"parent_signals\":%I64d,\"parent_attempts\":%I64d}",
      obs_signals,obs_ends,obs_attempts,obs_results,obs_true,parent_signals,parent_attempts));
}
#endif
