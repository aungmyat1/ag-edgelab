#property version "1.10"
#property indicator_chart_window
#property indicator_plots 0

// Optional current-quote indicator only. No history reconstruction or trading.
input string InpExpectedServer="VTMarkets-Live 5";
input int InpMinIntervalMs=1000;
int handle=INVALID_HANDLE;
string run_id="", file_day="";
ulong last_write=0;
long last_quote_msc=0;
double last_bid=0,last_ask=0;

bool ContextValid()
{
   return !MQLInfoInteger(MQL_TESTER) && _Symbol=="BTCUSD" &&
      AccountInfoString(ACCOUNT_SERVER)==InpExpectedServer &&
      AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL &&
      AccountInfoString(ACCOUNT_CURRENCY)=="USD" &&
      SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT)=="USD";
}

string DayLabel(datetime ts)
{
   MqlDateTime d; TimeToStruct(ts,d);
   return StringFormat("%04d%02d%02d",d.year,d.mon,d.day);
}
datetime SessionStart(datetime ts)
{
   MqlDateTime d; TimeToStruct(ts,d); d.hour=7;d.min=0;d.sec=0;
   datetime start=StructToTime(d);
   if(ts<start)start-=86400;
   return start;
}
bool OpenDay(datetime quote_time)
{
   string day=DayLabel(quote_time);
   if(handle!=INVALID_HANDLE && file_day==day)return true;
   if(handle!=INVALID_HANDLE){FileFlush(handle);FileClose(handle);handle=INVALID_HANDLE;}
   string path="";
   for(int k=0;k<100;k++)
   {
      path=StringFormat("OR4H_QUOTES_%s_%s_%02d.csv",run_id,day,k);
      if(!FileIsExist(path))break;
      path="";
   }
   if(path==""){Print("QUOTE_LOGGER file collision limit");return false;}
   handle=FileOpen(path,FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_SHARE_READ,',');
   if(handle==INVALID_HANDLE){PrintFormat("QUOTE_LOGGER open error=%d",GetLastError());return false;}
   file_day=day;
   FileWrite(handle,"schema","capture_id","observed_TimeGMT_label","quote_server_label","quote_time_msc",
      "session_start_server","session_phase","server","account_trade_mode","account_currency","symbol",
      "point","tick_size","tick_value_loss_usd_1lot","contract_size","bid","ask","spread_points",
      "spread_price","spread_usd_1lot","spread_usd_0p1lot","sample_interval_ms");
   FileFlush(handle);
   PrintFormat("QUOTE_LOGGER current samples only path=%s",path);
   return true;
}
int OnInit()
{
   if(!ContextValid() || InpMinIntervalMs<0)return INIT_PARAMETERS_INCORRECT;
   run_id=StringFormat("%s_%I64u_%I64d",DayLabel(TimeLocal()),GetTickCount64(),ChartID());
   IndicatorSetString(INDICATOR_SHORTNAME,"OR4H Quote Telemetry (sampled)");
   Print("QUOTE_LOGGER v1.10 observation samples; gaps are unknown, not zero; no complete-tick guarantee");
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason)
{
   if(handle!=INVALID_HANDLE){FileFlush(handle);FileClose(handle);handle=INVALID_HANDLE;}
}
int OnCalculate(const int rates_total,const int prev_calculated,const datetime &time[],
   const double &open[],const double &high[],const double &low[],const double &close[],
   const long &tick_volume[],const long &volume[],const int &spread[])
{
   if(!ContextValid())return rates_total;
   ulong now=GetTickCount64();
   if(last_write>0 && now-last_write<(ulong)InpMinIntervalMs)return rates_total;
   MqlTick t;
   if(!SymbolInfoTick(_Symbol,t) || t.time_msc<=0 || !MathIsValidNumber(t.bid) ||
      !MathIsValidNumber(t.ask) || t.bid<=0 || t.ask<t.bid)return rates_total;
   if(t.time_msc==last_quote_msc && t.bid==last_bid && t.ask==last_ask)return rates_total;
   double point=SymbolInfoDouble(_Symbol,SYMBOL_POINT);
   double tick_size=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
   double tick_value=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE_LOSS);
   double contract=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE);
   if(!MathIsValidNumber(point) || !MathIsValidNumber(tick_size) || !MathIsValidNumber(tick_value) ||
      !MathIsValidNumber(contract) || point<=0 || tick_size<=0 || tick_value<=0 || contract<=0)return rates_total;
   if(!OpenDay(t.time))return rates_total;
   datetime start=SessionStart(t.time);
   string phase=t.time<start+14400?"RANGE_BUILDING":"POST_RANGE";
   int digits=(int)SymbolInfoInteger(_Symbol,SYMBOL_DIGITS);
   double diff=t.ask-t.bid;
   uint bytes=FileWrite(handle,"OR4H_QUOTE_SAMPLE_V1",run_id,TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS),
      TimeToString(t.time,TIME_DATE|TIME_SECONDS),t.time_msc,TimeToString(start,TIME_DATE|TIME_SECONDS),phase,
      AccountInfoString(ACCOUNT_SERVER),(int)AccountInfoInteger(ACCOUNT_TRADE_MODE),AccountInfoString(ACCOUNT_CURRENCY),
      _Symbol,DoubleToString(point,8),DoubleToString(tick_size,8),DoubleToString(tick_value,8),DoubleToString(contract,8),
      DoubleToString(t.bid,digits),DoubleToString(t.ask,digits),DoubleToString(diff/point,4),
      DoubleToString(diff,digits),DoubleToString(diff/tick_size*tick_value,8),
      DoubleToString(diff/tick_size*tick_value*0.10,8),InpMinIntervalMs);
   if(bytes==0){PrintFormat("QUOTE_LOGGER write error=%d",GetLastError());return rates_total;}
   FileFlush(handle);
   last_write=now;last_quote_msc=t.time_msc;last_bid=t.bid;last_ask=t.ask;
   return rates_total;
}
