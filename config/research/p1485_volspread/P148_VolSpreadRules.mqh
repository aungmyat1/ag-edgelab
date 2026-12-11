#ifndef P148_VOLSPREAD_RULES_V1
#define P148_VOLSPREAD_RULES_V1
// Pure price-unit rules. Independent bits are diagnostics; outcome is first failure.
enum ENUM_P148_VS_RESULT { VS_PASS=0, VS_LOW_ATR=1, VS_LOW_RANGE=2,
                          VS_HIGH_RANGE=3, VS_SPREAD=4, VS_ERROR=5 };
int P148VsClassify(const double atr,const double range,const double spread_pct,
                  const double min_atr,const double min_ratio,
                  const double max_ratio,const double max_spread,int &mask)
{
   mask=0;
   if(!MathIsValidNumber(atr) || atr==EMPTY_VALUE ||
      !MathIsValidNumber(range) || range<0 ||
      !MathIsValidNumber(spread_pct) || spread_pct<0 ||
      !MathIsValidNumber(min_atr) || min_atr<0 ||
      !MathIsValidNumber(min_ratio) || min_ratio<0 ||
      !MathIsValidNumber(max_ratio) || max_ratio<0 ||
      !MathIsValidNumber(max_spread) || max_spread<0 ||
      (max_ratio>0 && min_ratio>max_ratio)) return VS_ERROR;
   if(atr>0 && (!MathIsValidNumber(min_ratio*atr) ||
                !MathIsValidNumber(max_ratio*atr))) return VS_ERROR;
   if(atr<=0 || atr<min_atr) mask|=1;
   if(atr>0 && min_ratio>0 && range<min_ratio*atr) mask|=2;
   if(atr>0 && max_ratio>0 && range>max_ratio*atr) mask|=4;
   if(max_spread>0 && spread_pct>max_spread) mask|=8;
   if((mask&1)!=0) return VS_LOW_ATR;
   if((mask&2)!=0) return VS_LOW_RANGE;
   if((mask&4)!=0) return VS_HIGH_RANGE;
   if((mask&8)!=0) return VS_SPREAD;
   return VS_PASS;
}

// Deterministic boundary oracle, executed by the child before indicator creation.
// No market access, handle creation or experiment counters are involved.
bool P148VsSelfTest()
{
   int m=0;
   if(P148VsClassify(10,5,15,0,.5,2.5,15,m)!=VS_PASS || m!=0) return false;
   if(P148VsClassify(10,25,15,0,.5,2.5,15,m)!=VS_PASS || m!=0) return false;
   if(P148VsClassify(0,0,0,0,.5,2.5,15,m)!=VS_LOW_ATR || m!=1) return false;
   if(P148VsClassify(-1,0,0,0,.5,2.5,15,m)!=VS_LOW_ATR || m!=1) return false;
   if(P148VsClassify(10,4,16,0,.5,2.5,15,m)!=VS_LOW_RANGE || m!=10) return false;
   if(P148VsClassify(10,26,16,0,.5,2.5,15,m)!=VS_HIGH_RANGE || m!=12) return false;
   if(P148VsClassify(10,10,16,0,.5,2.5,15,m)!=VS_SPREAD || m!=8) return false;
   if(P148VsClassify(10,100,100,0,0,0,0,m)!=VS_PASS || m!=0) return false;
   if(P148VsClassify(10,10,0,11,.5,2.5,15,m)!=VS_LOW_ATR || m!=1) return false;
   if(P148VsClassify(10,10,0,0,3,2,15,m)!=VS_ERROR) return false;
   if(P148VsClassify(EMPTY_VALUE,10,0,0,.5,2.5,15,m)!=VS_ERROR) return false;
   return true;
}
#endif
