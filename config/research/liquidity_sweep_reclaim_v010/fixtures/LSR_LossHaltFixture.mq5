#property strict
#property script_show_inputs
// Engineering fixture for the v010 run-level loss halt. Tester only.
//
// Purpose: make the non-resetting three-net-loss halt OBSERVABLE without
// widening the candidate's strategy rules. It does not touch, include, subclass
// or re-implement the candidate. It only reproduces the halt *contract*:
//
//   completed net<0 increments the streak, net>=0 resets it,
//   at streak>=3 all NEW submissions are blocked for the rest of the run,
//   rejection/failure never increments, and nothing resets on a new day.
//
// Each tick it deliberately submits a losing market order (fixed tiny volume and
// a stop 1 point away on the wrong side of the spread). Because every order is
// expected to complete at a net loss, the third completion must halt entries and
// the counter must then freeze. Report the journal lines and the final counts.
//
// This is a TESTER-ONLY engineering artifact. It is not the candidate, it is not
// evidence, and passing it proves nothing about edge.
input int    InpLossesToHalt      = 3;          // must stay 3
input double InpVolume            = 0.01;
input int    InpStopPoints        = 1;
input int    InpMaxOrders         = 12;         // safety bound; halt should trip first
input long   InpMagic             = 900110;

int    gStreak      = 0;
bool   gHalted      = false;
int    gSubmitted   = 0;
int    gCompleted   = 0;
int    gRejected    = 0;
int    gBlocked     = 0;
long   gOpenTicket  = 0;

int OnInit()
{
   if(!MQLInfoInteger(MQL_TESTER))       return INIT_FAILED;
   if(MQLInfoInteger(MQL_OPTIMIZATION))  return INIT_FAILED;
   if(InpLossesToHalt != 3)              return INIT_FAILED;
   if(InpVolume <= 0 || InpStopPoints <= 0 || InpMaxOrders <= 0) return INIT_FAILED;
   PrintFormat("FIXTURE|INIT|symbol=%s|period=%d|halt_after=%d|program=%s",
               _Symbol, (int)_Period, InpLossesToHalt, MQLInfoString(MQL_PROGRAM_NAME));
   return INIT_SUCCEEDED;
}

// Net of a completed position: profit + commission + swap + fee, exactly once.
double NetOfPosition(ulong positionId)
{
   if(!HistorySelectByPosition(positionId)) return EMPTY_VALUE;
   int total = HistoryDealsTotal();
   if(total <= 0) return EMPTY_VALUE;
   double net = 0.0;
   for(int i = 0; i < total; i++)
   {
      ulong deal = HistoryDealGetTicket(i);
      if(deal == 0) return EMPTY_VALUE;
      if(HistoryDealGetInteger(deal, DEAL_POSITION_ID) != (long)positionId) continue;
      net += HistoryDealGetDouble(deal, DEAL_PROFIT)
           + HistoryDealGetDouble(deal, DEAL_COMMISSION)
           + HistoryDealGetDouble(deal, DEAL_SWAP)
           + HistoryDealGetDouble(deal, DEAL_FEE);
   }
   return net;
}

void ReconcileClosedPosition(ulong positionId)
{
   double net = NetOfPosition(positionId);
   if(net == EMPTY_VALUE)
   {
      // Unallocated or missing charge state fails closed; never guess a streak.
      PrintFormat("FIXTURE|HALT_PENDING_RECONCILE|position=%I64u", positionId);
      gHalted = true;
      return;
   }
   gCompleted++;
   if(net < 0.0)
   {
      gStreak++;
      PrintFormat("FIXTURE|COMPLETED_LOSS|position=%I64u|net=%.5f|streak=%d",
                  positionId, net, gStreak);
   }
   else
   {
      PrintFormat("FIXTURE|COMPLETED_RESET|position=%I64u|net=%.5f|streak_was=%d",
                  positionId, net, gStreak);
      gStreak = 0;
   }
   if(gStreak >= InpLossesToHalt && !gHalted)
   {
      gHalted = true;
      PrintFormat("FIXTURE|HALT_RAISED|streak=%d|no_in_run_reset=true", gStreak);
   }
}

void OnTick()
{
   if(gOpenTicket != 0)
   {
      if(!PositionSelectByTicket((ulong)gOpenTicket))
      {
         ReconcileClosedPosition((ulong)gOpenTicket);
         gOpenTicket = 0;
      }
      else
         return;   // one position at a time; matching the candidate's concurrency rule
   }

   if(gHalted)
   {
      gBlocked++;   // prove the halt keeps blocking rather than tripping once
      if(gBlocked == 1)
         PrintFormat("FIXTURE|HALT_BLOCKS_NEW_SUBMISSION|streak=%d|submitted=%d",
                     gStreak, gSubmitted);
      return;
   }
   if(gSubmitted >= InpMaxOrders)
   {
      PrintFormat("FIXTURE|SAFETY_LIMIT|submitted=%d|streak=%d|halted=%s",
                  gSubmitted, gStreak, gHalted ? "true" : "false");
      return;
   }

   MqlTick tick;
   if(!SymbolInfoTick(_Symbol, tick)) return;

   MqlTradeRequest request;
   MqlTradeResult  result;
   ZeroMemory(request);
   ZeroMemory(result);
   double point = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   bool sell = (gSubmitted % 2 == 1);        // alternate side so neither is special
   request.action       = TRADE_ACTION_DEAL;
   request.symbol       = _Symbol;
   request.volume       = InpVolume;
   request.type         = sell ? ORDER_TYPE_SELL : ORDER_TYPE_BUY;
   request.price        = sell ? tick.bid : tick.ask;
   request.sl           = sell ? request.price + InpStopPoints * point
                               : request.price - InpStopPoints * point;
   request.deviation    = 0;
   request.magic        = InpMagic;
   request.type_filling = ORDER_FILLING_FOK;

   if(!OrderSend(request, result) || result.retcode != TRADE_RETCODE_DONE)
   {
      // A rejection is NOT a completed loss and must never advance the streak.
      gRejected++;
      PrintFormat("FIXTURE|REJECTED|retcode=%u|streak=%d|submit_index=%d",
                  result.retcode, gStreak, gSubmitted);
      gSubmitted++;
      return;
   }
   gSubmitted++;
   gOpenTicket = (long)result.order;
}

void OnDeinit(const int reason)
{
   PrintFormat("FIXTURE|SUMMARY|submitted=%d|completed=%d|rejected=%d|streak=%d|"
               "halted=%s|halt_blocked_ticks=%d|reason=%d",
               gSubmitted, gCompleted, gRejected, gStreak,
               gHalted ? "true" : "false", gBlocked, reason);
   PrintFormat("FIXTURE|VERDICT|%s",
               (gStreak >= InpLossesToHalt && gHalted && gBlocked > 0)
               ? "THREE_LOSS_HALT_OBSERVED" : "NOT_PROVEN_BY_THIS_RUN");
}