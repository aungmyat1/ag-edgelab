#property strict
#property script_show_inputs
// Engineering exporter, separate from the candidate. No trading APIs.
// Export timestamps remain raw MT5/broker values, NOT asserted UTC.
input string InpIsolatedDataPath="";
input string InpFreshOutputFolder="";
input int InpWindow=0; // 0=2025, 1=2026; includes owner-authorized warm-up

bool SafeContext()
{
   string actual=TerminalInfoString(TERMINAL_DATA_PATH);
   string active="C:\\Users\\aungp\\AppData\\Roaming\\MetaQuotes\\Terminal\\9BB124B7D418C7FB69DF2865535BA9BF";
   StringToLower(actual); StringToLower(active);
   string expected=InpIsolatedDataPath; StringToLower(expected);
   return expected!="" && actual==expected && actual!=active
       && !TerminalInfoInteger(TERMINAL_CONNECTED)
       && !TerminalInfoInteger(TERMINAL_TRADE_ALLOWED)
       && !MQLInfoInteger(MQL_TESTER);
}

void OnStart()
{
   if(!SafeContext() || InpWindow<0 || InpWindow>1
      || StringLen(InpFreshOutputFolder)==0
      || StringFind(InpFreshOutputFolder,"..")>=0
      || StringFind(InpFreshOutputFolder,"\\")>=0
      || StringFind(InpFreshOutputFolder,"/")>=0
      || StringFind(InpFreshOutputFolder,":")>=0)
   { Print("[BLOCKED][LSR_EXPORT] Invalid isolated/offline context or inputs"); return; }
   // FolderCreate refuses an existing directory: no overwrite/resume.
   ResetLastError();
   if(!FolderCreate(InpFreshOutputFolder))
   { Print("[BLOCKED][LSR_EXPORT] Need a fresh output folder: ",GetLastError()); return; }
   datetime start=(InpWindow==0 ? D'2024.11.01' : D'2025.11.01');
   datetime evaluation=(InpWindow==0 ? D'2025.01.01' : D'2026.01.01');
   datetime finish=(InpWindow==0 ? D'2025.08.13' : D'2026.12.03');
   int audit=FileOpen(InpFreshOutputFolder+"\\requests.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(audit==INVALID_HANDLE) return;
   FileWrite(audit,"from_broker","end_exclusive_broker","role","m1_count","m1_error","tick_count","tick_error","status");
   bool ok=true;
   for(datetime from=start;from<finish && !IsStopped();from+=86400)
   {
      if(!SafeContext()) { ok=false; break; }
      datetime to=(datetime)MathMin((long)from+86400,(long)finish);
      MqlRates bars[]; MqlTick ticks[];
      ResetLastError();
      int nb=CopyRates("BTCUSD",PERIOD_M1,from,to-1,bars);
      int eb=GetLastError();
      ResetLastError();
      int nt=CopyTicksRange("BTCUSD",ticks,COPY_TICKS_ALL,(ulong)from*1000,(ulong)to*1000-1);
      int et=GetLastError();
      string role=(from<evaluation ? "WARMUP_ONLY" : "DEVELOPMENT_ALREADY_INSPECTED");
      bool valid=nb>=0 && nt>=0 && eb==0 && et==0 && SafeContext();
      FileWrite(audit,TimeToString(from,TIME_DATE|TIME_SECONDS),TimeToString(to,TIME_DATE|TIME_SECONDS),role,nb,eb,nt,et,(valid ? "REQUEST_OK_NOT_COVERAGE_PROOF" : "FAILED"));
      FileFlush(audit);
      if(!valid) { ok=false; break; }
      string day=TimeToString(from,TIME_DATE);
      int b=FileOpen(InpFreshOutputFolder+"\\"+day+"_m1_raw.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      int t=FileOpen(InpFreshOutputFolder+"\\"+day+"_ticks_raw.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(b==INVALID_HANDLE || t==INVALID_HANDLE)
      { if(b!=INVALID_HANDLE) FileClose(b); if(t!=INVALID_HANDLE) FileClose(t); ok=false; break; }
      FileWrite(b,"broker_time_seconds","open","high","low","close","tick_volume","real_volume","spread_points");
      FileWrite(t,"raw_time_seconds","raw_time_msc","bid","ask","last","volume","volume_real","flags");
      for(int i=0;i<nb;i++)
      {
         if(bars[i].time<from || bars[i].time>=to) { ok=false; break; }
         if(FileWrite(b,(long)bars[i].time,DoubleToString(bars[i].open,16),DoubleToString(bars[i].high,16),DoubleToString(bars[i].low,16),DoubleToString(bars[i].close,16),bars[i].tick_volume,bars[i].real_volume,bars[i].spread)==0) { ok=false; break; }
      }
      for(int i=0;i<nt && ok;i++)
      {
         if(ticks[i].time_msc<(long)from*1000 || ticks[i].time_msc>=(long)to*1000) { ok=false; break; }
         if(FileWrite(t,(long)ticks[i].time,ticks[i].time_msc,DoubleToString(ticks[i].bid,16),DoubleToString(ticks[i].ask,16),DoubleToString(ticks[i].last,16),ticks[i].volume,DoubleToString(ticks[i].volume_real,16),ticks[i].flags)==0) { ok=false; break; }
      }
      FileClose(b); FileClose(t);
      if(!ok) break;
   }
   if(IsStopped()) ok=false;
   FileWrite(audit,"FINAL","","",0,0,0,0,(ok ? "EXPORTED_REQUIRES_EXTERNAL_AUDIT" : "FAILED_OR_INTERRUPTED"));
   FileClose(audit);
   Print("[LSR_EXPORT] ",(ok ? "Export ended; coverage/clock/cost admission still required" : "FAILED; quarantine partial outputs"));
}
