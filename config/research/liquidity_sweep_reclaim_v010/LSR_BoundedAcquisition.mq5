#property strict
#property script_show_inputs
// Engineering history exporter, separate from the candidate EA. No trading APIs.
//
// Bounding model: per-day requests with an EXCLUSIVE end, driven by the
// authorized map in config/research/liquidity_sweep_reclaim_v010/
// authorized_acquisition_windows.json. Two closed segments, four boundaries.
//
// Timestamps written here are RAW broker time. This script performs no UTC
// conversion, no DST inference, no deduplication, no interpolation and no
// rounding. It also does not evaluate trades.
//
// Execution context: an ACQUISITION terminal only (connected, broker data,
// no trading possible). It must not be the offline BTCUSD_PINNED tester.
input string InpIsolatedDataPath="";   // must equal TERMINAL_DATA_PATH exactly
input string InpFreshOutputFolder="";  // new subfolder under MQL5\Files; refuses to overwrite
input int    InpSegment=0;             // 0 = Y2025 (2024-11-01..2025-08-13), 1 = Y2026 (2025-11-01..2026-12-03)
input int    InpRequireOffline=1;      // 1 = refuse a connected/trade-enabled terminal (offline audit replay only)

const string ACTIVE_DATA_DIR="C:\\Users\\aungp\\AppData\\Roaming\\MetaQuotes\\Terminal\\9BB124B7D418C7FB69DF2865535BA9BF";

bool SamePath(const string a,const string b)
{
   string x=a,y=b; StringToLower(x); StringToLower(y);
   StringReplace(x,"/","\\"); StringReplace(y,"/","\\");
   int n=StringLen(x); while(n>1 && StringGetCharacter(x,n-1)=='\\'){ StringSetLength(x,n-1); n--; }
   n=StringLen(y);      while(n>1 && StringGetCharacter(y,n-1)=='\\'){ StringSetLength(y,n-1); n--; }
   return x==y;
}

// Offline mode is an APPLICATION check, not proof of network isolation.
bool ContextOk()
{
   string actual=TerminalInfoString(TERMINAL_DATA_PATH);
   if(InpIsolatedDataPath=="" || !SamePath(actual,InpIsolatedDataPath)) return false;
   if(SamePath(actual,ACTIVE_DATA_DIR)) return false;          // never write into the live profile
   if(MQLInfoInteger(MQL_TESTER)) return false;                // never run inside the tester
   if(InpRequireOffline==1)
      if(TerminalInfoInteger(TERMINAL_CONNECTED) || TerminalInfoInteger(TERMINAL_TRADE_ALLOWED)) return false;
   return true;
}

void OnStart()
{
   if(InpSegment<0 || InpSegment>1)
   { Print("[BLOCKED][LSR_ACQ] InpSegment must be 0 or 1"); return; }
   if(!ContextOk())
   { Print("[BLOCKED][LSR_ACQ] Wrong data directory, live profile, tester, or offline requirement unmet"); return; }
   if(StringLen(InpFreshOutputFolder)==0
      || StringFind(InpFreshOutputFolder,"..")>=0
      || StringFind(InpFreshOutputFolder,"\\")>=0
      || StringFind(InpFreshOutputFolder,"/")>=0
      || StringFind(InpFreshOutputFolder,":")>=0)
   { Print("[BLOCKED][LSR_ACQ] InpFreshOutputFolder must be a bare new folder name"); return; }

   // Authorized bounds, raw broker time, end exclusive.
   datetime start   =(InpSegment==0 ? D'2024.11.01' : D'2025.11.01');
   datetime warmEnd =(InpSegment==0 ? D'2025.01.01' : D'2026.01.01');
   datetime finish  =(InpSegment==0 ? D'2025.08.13' : D'2026.12.03');
   string   segId   =(InpSegment==0 ? "Y2025" : "Y2026");

   ResetLastError();
   if(!FolderCreate(InpFreshOutputFolder))
   { Print("[BLOCKED][LSR_ACQ] Need a fresh folder (refusing overwrite): ",GetLastError()); return; }

   int audit=FileOpen(InpFreshOutputFolder+"\\requests.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(audit==INVALID_HANDLE){ Print("[BLOCKED][LSR_ACQ] Cannot open requests.csv"); return; }
   FileWrite(audit,"segment","from_broker","to_broker_end_exclusive","role",
                    "m1_count","m1_error","tick_count","tick_error","status");

   bool ok=true;
   long dayCount=0, m1Total=0, tickTotal=0;
   for(datetime from=start; from<finish && !IsStopped(); from+=(datetime)86400)
   {
      if(!ContextOk()){ ok=false; break; }
      datetime to=(datetime)MathMin((double)((long)from+86400),(double)(long)finish);
      string role=(from<warmEnd ? "WARMUP_ONLY" : "DEVELOPMENT_ALREADY_INSPECTED");

      MqlRates bars[]; MqlTick ticks[];
      ResetLastError();
      int nb=CopyRates("BTCUSD",PERIOD_M1,from,(datetime)((long)to-1),bars);
      int eb=GetLastError();
      ResetLastError();
      int nt=CopyTicksRange("BTCUSD",ticks,COPY_TICKS_ALL,(ulong)from*1000,(ulong)to*1000-1);
      int et=GetLastError();

      // Zero rows is a recorded outcome, never a coverage certificate.
      bool rowsPlausible=(nb>=0 && nt>=0 && eb==0 && et==0);
      string status=rowsPlausible ? (nb==0 && nt==0 ? "EMPTY_FEED_NO_DATA_REPORTED" : "REQUESTED_ROWS_RETURNED_UNVERIFIED")
                                 : "FAILED";
      FileWrite(audit,segId,TimeToString(from,TIME_DATE|TIME_SECONDS),
                       TimeToString(to,TIME_DATE|TIME_SECONDS),role,nb,eb,nt,et,status);
      FileFlush(audit);
      if(!rowsPlausible){ ok=false; break; }

      string day=TimeToString(from,TIME_DATE);
      int b=FileOpen(InpFreshOutputFolder+"\\"+day+"_m1_raw.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      int t=FileOpen(InpFreshOutputFolder+"\\"+day+"_ticks_raw.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
      if(b==INVALID_HANDLE || t==INVALID_HANDLE)
      { if(b!=INVALID_HANDLE) FileClose(b); if(t!=INVALID_HANDLE) FileClose(t); ok=false; break; }

      FileWrite(b,"broker_time_seconds","open","high","low","close","tick_volume","real_volume","spread_points");
      FileWrite(t,"raw_time_seconds","raw_time_msc","bid","ask","last","volume","volume_real","flags");

      for(int i=0;i<nb;i++)
      {
         if(bars[i].time<from || bars[i].time>=to){ ok=false; break; }   // exclusive end enforced
         if(FileWrite(b,(long)bars[i].time,
                        DoubleToString(bars[i].open,16),DoubleToString(bars[i].high,16),
                        DoubleToString(bars[i].low,16),DoubleToString(bars[i].close,16),
                        bars[i].tick_volume,bars[i].real_volume,bars[i].spread)==0){ ok=false; break; }
      }
      for(int i=0;i<nt && ok;i++)
      {
         if(ticks[i].time_msc<(long)from*1000 || ticks[i].time_msc>=(long)to*1000){ ok=false; break; }
         if(FileWrite(t,(long)ticks[i].time,ticks[i].time_msc,
                        DoubleToString(ticks[i].bid,16),DoubleToString(ticks[i].ask,16),
                        DoubleToString(ticks[i].last,16),ticks[i].volume,
                        DoubleToString(ticks[i].volume_real,16),ticks[i].flags)==0){ ok=false; break; }
      }
      FileClose(b); FileClose(t);
      if(!ok) break;
      dayCount++; m1Total+=nb; tickTotal+=nt;
   }
   if(IsStopped()) ok=false;

   FileWrite(audit,"FINAL","","","",(int)m1Total,0,(int)tickTotal,0,
                    (ok ? "EXPORT_ENDED_REQUIRES_EXTERNAL_AUDIT" : "FAILED_OR_INTERRUPTED"));
   FileClose(audit);
   PrintFormat("[LSR_ACQ] segment=%s days=%I64d m1_rows=%I64d tick_rows=%I64d result=%s",
               segId,dayCount,m1Total,tickTotal,
               ok ? "EXPORT_ENDED_REQUIRES_EXTERNAL_AUDIT" : "FAILED_OR_INTERRUPTED");
   Print("[LSR_ACQ] Coverage, clock mapping, cost authority and symbol specification ",
         "are still NOT established. These bytes are unadmitted until audited.");
}