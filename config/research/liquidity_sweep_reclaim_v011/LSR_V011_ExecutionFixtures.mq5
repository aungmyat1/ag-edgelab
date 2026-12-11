#property strict
#property script_show_inputs
// Synthetic engineering tests: no history, native trade or native global writes.
// Run only in a separately verified isolated terminal, never on active charts.
input string InpIsolatedDataPath="";
bool g_lsrStartupValidated=true;
double InpMinRR=1.5,InpMaxSpreadToSL=15;
uint InpSlippagePoints=10;
bool mockTester=true,mockStore=false,mockWrite=true,mockDelete=true,mockQuote=true;
bool mockCheck=true,mockSend=true;
uint mockCheckCode=0,mockSendCode=TRADE_RETCODE_PLACED;
ulong mockOrder=123,mockDeal=0;
double mockBid=100,mockAsk=100.1;
long mockMode=SYMBOL_TRADE_MODE_FULL,mockStops=0;
int sends=0,checks=0,flushes=0,passed=0,failed=0;
MqlTradeRequest checkedRequest={};
bool requestUnchanged=true;

long FX_MQLInfoInteger(ENUM_MQL_INFO_INTEGER p) { return mockTester ? 1 : 0; }
bool FX_SymbolInfoTick(string symbol,MqlTick &q)
{ q.bid=mockBid; q.ask=mockAsk; q.time_msc=100000; return mockQuote; }
bool FX_SymbolInfoDouble(string symbol,ENUM_SYMBOL_INFO_DOUBLE p,double &v)
{
   switch(p)
   {
      case SYMBOL_TRADE_TICK_SIZE: v=0.1; break;
      case SYMBOL_POINT: v=0.01; break;
      case SYMBOL_VOLUME_MIN: v=0.01; break;
      case SYMBOL_VOLUME_MAX: v=10; break;
      case SYMBOL_VOLUME_STEP: v=0.01; break;
      default: return false;
   }
   return true;
}
bool FX_SymbolInfoInteger(string symbol,ENUM_SYMBOL_INFO_INTEGER p,long &v)
{
   switch(p)
   {
      case SYMBOL_TRADE_MODE: v=mockMode; break;
      case SYMBOL_ORDER_MODE: v=SYMBOL_ORDER_LIMIT|SYMBOL_ORDER_SL|SYMBOL_ORDER_TP; break;
      case SYMBOL_TRADE_STOPS_LEVEL: v=mockStops; break;
      case SYMBOL_EXPIRATION_MODE: v=SYMBOL_EXPIRATION_GTC; break;
      default: return false;
   }
   return true;
}
bool FX_GlobalVariableCheck(string key) { return mockStore; }
datetime FX_GlobalVariableSet(string key,double value)
{ if(!mockWrite) return 0; mockStore=true; return (datetime)1; }
bool FX_GlobalVariableDel(string key)
{ if(!mockDelete) return false; mockStore=false; return true; }
void FX_GlobalVariablesFlush() { flushes++; }
bool FX_OrderCheck(MqlTradeRequest &r,MqlTradeCheckResult &c)
{ checks++; checkedRequest=r; c.retcode=mockCheckCode; return mockCheck; }
bool FX_OrderSend(MqlTradeRequest &r,MqlTradeResult &v)
{
   sends++;
   requestUnchanged=(r.action==checkedRequest.action && r.symbol==checkedRequest.symbol &&
      r.magic==checkedRequest.magic && r.volume==checkedRequest.volume &&
      r.price==checkedRequest.price && r.sl==checkedRequest.sl && r.tp==checkedRequest.tp &&
      r.type==checkedRequest.type && r.type_filling==checkedRequest.type_filling &&
      r.type_time==checkedRequest.type_time && r.expiration==checkedRequest.expiration &&
      r.stoplimit==checkedRequest.stoplimit && r.deviation==checkedRequest.deviation &&
      r.comment==checkedRequest.comment && r.position==checkedRequest.position &&
      r.position_by==checkedRequest.position_by && r.order==checkedRequest.order);
   v.retcode=mockSendCode; v.order=mockOrder; v.deal=mockDeal;
   return mockSend;
}

// Intercept every effectful dependency of the production execution header.
#define MQLInfoInteger FX_MQLInfoInteger
#define SymbolInfoTick FX_SymbolInfoTick
#define SymbolInfoDouble FX_SymbolInfoDouble
#define SymbolInfoInteger FX_SymbolInfoInteger
#define GlobalVariableCheck FX_GlobalVariableCheck
#define GlobalVariableSet FX_GlobalVariableSet
#define GlobalVariableDel FX_GlobalVariableDel
#define GlobalVariablesFlush FX_GlobalVariablesFlush
#define OrderCheck FX_OrderCheck
#define OrderSend FX_OrderSend
#include "LSR_V011_Execution.mqh"
#undef MQLInfoInteger
#undef SymbolInfoTick
#undef SymbolInfoDouble
#undef SymbolInfoInteger
#undef GlobalVariableCheck
#undef GlobalVariableSet
#undef GlobalVariableDel
#undef GlobalVariablesFlush
#undef OrderCheck
#undef OrderSend

void ResetCase()
{
   mockTester=true; g_lsrStartupValidated=true; g_lsr11Locked=false; mockStore=false;
   mockWrite=true; mockDelete=true; mockQuote=true; mockCheck=true; mockSend=true;
   mockCheckCode=0; mockSendCode=TRADE_RETCODE_PLACED; mockOrder=123; mockDeal=0;
   mockBid=100; mockAsk=100.1; mockMode=SYMBOL_TRADE_MODE_FULL; mockStops=0;
   sends=0; checks=0; flushes=0; requestUnchanged=true;
}
bool Buy(double entry=99,double sl=95,double tp=107,double volume=0.5)
{ return LSR11_SendLimit(true,volume,entry,sl,tp,"SYNTHETIC",1,(datetime)1); }
void Expect(string name,bool good)
{
   if(good) passed++; else failed++;
   PrintFormat("LSR11_FIXTURE|%s|%s",name,(good ? "PASS" : "FAIL"));
}
void OnStart()
{
   string actual=TerminalInfoString(TERMINAL_DATA_PATH);
   string active="C:\\Users\\aungp\\AppData\\Roaming\\MetaQuotes\\Terminal\\9BB124B7D418C7FB69DF2865535BA9BF";
   string expected=InpIsolatedDataPath;
   StringToLower(actual); StringToLower(active); StringToLower(expected);
   if(expected=="" || actual!=expected || actual==active ||
      TerminalInfoInteger(TERMINAL_CONNECTED) || TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) ||
      MQLInfoInteger(MQL_TESTER))
   { Print("LSR11_FIXTURE|BLOCKED|ISOLATED_OFFLINE_SCRIPT_CONTEXT_REQUIRED"); return; }
   ResetCase(); bool ok=Buy();
   Expect("valid_buy",ok && sends==1 && checks==1 && requestUnchanged && !mockStore && flushes==2);
   ResetCase(); ok=LSR11_SendLimit(false,0.5,101,105,93,"SYNTHETIC",1,(datetime)1);
   Expect("valid_sell",ok && sends==1 && requestUnchanged);
   ResetCase(); ok=Buy(99.01); Expect("off_tick",!ok && sends==0 && checks==0);
   ResetCase(); ok=Buy(99,95,107,0.505); Expect("off_volume_step",!ok && sends==0);
   ResetCase(); ok=Buy(99,95,107,11); Expect("max_volume",!ok && sends==0);
   ResetCase(); ok=Buy(100.2); Expect("crossed_limit",!ok && sends==0);
   ResetCase(); mockBid=101; Expect("crossed_quote",!Buy() && sends==0);
   ResetCase(); mockQuote=false; Expect("missing_quote",!Buy() && sends==0);
   ResetCase(); mockStops=200; Expect("broker_stop_distance",!Buy() && sends==0);
   ResetCase(); mockMode=SYMBOL_TRADE_MODE_SHORTONLY; Expect("wrong_direction_mode",!Buy() && sends==0);
   ResetCase(); ok=Buy(99,95,103); Expect("minimum_rr",!ok && sends==0);
   ResetCase(); mockAsk=101; Expect("spread_ratio",!Buy() && sends==0);
   ResetCase(); mockCheck=false; Expect("check_boolean_false",!Buy() && sends==0);
   ResetCase(); mockCheckCode=TRADE_RETCODE_INVALID_PRICE; Expect("check_code_failure",!Buy() && sends==0);
   ResetCase(); mockWrite=false; Expect("intent_write_failure",!Buy() && sends==0 && g_lsr11Locked);
   ResetCase(); mockSendCode=TRADE_RETCODE_INVALID_PRICE; mockOrder=0;
   Expect("send_definite_reject",!Buy() && sends==1 && !mockStore && !g_lsr11Locked);
   ResetCase(); mockSendCode=TRADE_RETCODE_TIMEOUT; mockOrder=0; mockSend=false;
   ok=Buy(); bool again=Buy();
   Expect("timeout_no_duplicate",!ok && !again && sends==1 && mockStore && g_lsr11Locked);
   g_lsr11Locked=false;
   Expect("reinit_store_preserved",!Buy() && sends==1 && mockStore);
   ResetCase(); mockOrder=0; Expect("placed_missing_identity",!Buy() && mockStore && g_lsr11Locked);
   ResetCase(); mockSendCode=TRADE_RETCODE_DONE_PARTIAL;
   Expect("partial_acceptance_quarantine",!Buy() && mockStore && g_lsr11Locked);
   ResetCase(); mockSendCode=TRADE_RETCODE_DONE; mockOrder=0; mockDeal=321;
   Expect("done_deal_identity",Buy() && !mockStore);
   ResetCase(); mockSend=false;
   Expect("false_send_with_success_code",!Buy() && mockStore);
   ResetCase(); mockSendCode=TRADE_RETCODE_INVALID_PRICE;
   Expect("reject_with_order_identity",!Buy() && mockStore);
   ResetCase(); mockDelete=false; ok=Buy(); again=Buy();
   Expect("clear_failure_no_duplicate",ok && !again && sends==1 && mockStore);
   ResetCase(); mockTester=false; Expect("non_tester_submission_refused",!Buy() && sends==0);
   ResetCase(); g_lsrStartupValidated=false; Expect("startup_not_validated",!Buy() && sends==0);
   PrintFormat("LSR11_FIXTURE|FINAL|passed=%d|failed=%d|NATIVE_TRADE_CALLS=0|SYNTHETIC_NOT_EDGE_EVIDENCE",passed,failed);
}
