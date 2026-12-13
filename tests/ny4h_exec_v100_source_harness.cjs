// Execute unchanged MQL function bodies after limited syntax translation.
// Synthetic fixtures only. Broker/runtime APIs are mocks, not historical evidence.
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const {test} = require('node:test');
const path = require('node:path');
const crypto = require('node:crypto');
const sourcePath = path.join(__dirname,'../config/research/ny4h_reentry/exec_v100/NY4H_Reentry_Exec_v100.mq5');
const source = fs.readFileSync(sourcePath,'utf8');
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(sourcePath)).digest('hex'),
  '626ef2259665c0cd3a5d8667cbb5880ff118085cf56397face3d7b84e50b59e7');
function extract(name) {
  const match = new RegExp('(?:bool|void) '+name+'\\(([^)]*)\\)\\s*\\{').exec(source);
  assert.ok(match, name);
  const start=match.index+match[0].length; let end=start, depth=1;
  while(depth) {if(source[end]==='{')depth++; if(source[end]==='}')depth--;end++;}
  let body=source.slice(start,end-1).replace(/\/\/[^\n]*/g,'');
  // Scalar reference arguments are assigned at the call site; APIs stay mocked.
  body=body.replace(/ToNY\(([^,]+),(\w+),(\w+)\)/g,
    '(__map=MapNY($1),$2=__map.ny,$3=__map.segment,__map.ok)');
  body=body.replace(/OrderCalcProfit\(action,_Symbol,1.0,entry,stop,unit\)/g,
    '(unit=Profit(action,entry,stop),profitOK)');
  body=body.replace(/OrderCalcMargin\(action,_Symbol,lots,entry,margin\)/g,
    '(margin=requiredMargin,marginOK)');
  body=body.replace(/MqlDateTime (\w+);/g,'let $1={};');
  body=body.replace(/(?:MqlRates|double) (\w+)\[\];/g,'let $1=[];');
  body=body.replace(/\((?:ulong|datetime|int)\)/g,'');
  body=body.replace(/\b(?:datetime|double|int|bool|ulong|uint|ENUM_ORDER_TYPE|MqlTick|MqlRates)\s+/g,'let ');
  let args=match[1].split(',').map(x=>x.trim().split(/\s+/).at(-1)).join(',');
  return `function ${name}(${args}) { ${body} }`;
}
const translated=['BuildRange','Plan','OnTick'].map(extract).join('\n');
const date=Date.UTC(2026,7,1)/1000;
function context() {
  const c={console,Math,DBL_MAX:Number.MAX_VALUE,_Point:.01,_Digits:2,_Symbol:'SYNTHETIC',
    PERIOD_M5:5,ORDER_TYPE_BUY:0,ORDER_TYPE_SELL:1,
    SYMBOL_TRADE_TICK_SIZE:'tick',SYMBOL_TRADE_STOPS_LEVEL:'stops',SYMBOL_VOLUME_STEP:'step',
    SYMBOL_VOLUME_MIN:'min',SYMBOL_VOLUME_MAX:'max',ACCOUNT_EQUITY:'equity',ACCOUNT_MARGIN_FREE:'free',
    clockSegments:[{shift:0}],ready:false,rangeRejected:false,rangeHigh:110,rangeLow:90,
    dayKey:20260801,side:0,extreme:0,dayCount:0,signals:0,terminals:0,qualified:0,accepted:0,requests:[],retcode:10009,tradeOK:true,TRADE_RETCODE_DONE:10009,TRADE_RETCODE_DONE_PARTIAL:10010,TRADE_RETCODE_PLACED:10008,
    g_lastM5BarTime:date+12*3600-300,lastObserved:0,atrHandle:1,__map:null,
    now:date+12*3600,forming:date+12*3600,atr:4,atrOK:true,profitOK:true,
    marginOK:true,requiredMargin:5,occupied:false,clockOK:true,events:[],rejects:[],
    quote:{bid:100,ask:100},specs:{tick:.01,stops:0,step:.01,min:.01,max:100,equity:10000,free:10000},
    rangeBars:Array.from({length:48},(_,i)=>({time:date+i*300,low:90,high:110})),
    recent:Array.from({length:12},(_,i)=>({time:date+12*3600-(12-i)*300,low:96,high:104})),
    bar:{time:date+12*3600-300,open:100,close:100,low:99,high:101}};
  for(const m of source.matchAll(/input\s+(?:bool|string|ulong|double|int)\s+(\w+)\s*=([^;]+);/g))
    c[m[1]]=JSON.parse(m[2]);
  Object.assign(c,{
    Valid:Number.isFinite,MathAbs:Math.abs,MathMax:Math.max,MathMin:Math.min,
    MathFloor:Math.floor,MathCeil:Math.ceil,MathRound:Math.round,
    NormalizeDouble:(x,n)=>Number(x.toFixed(n)),ArraySize:x=>x.length,ArraySetAsSeries:()=>{},
    Context:()=>true,TimeCurrent:()=>c.now,iTime:()=>c.forming,
    MapNY:t=>({ok:c.clockOK,ny:t,segment:0}),
    DateKey:t=>{const d=new Date(t*1000);return d.getUTCFullYear()*10000+(d.getUTCMonth()+1)*100+d.getUTCDate();},
    TimeToStruct:(t,d)=>{const a=new Date(t*1000);Object.assign(d,{hour:a.getUTCHours(),min:a.getUTCMinutes(),sec:a.getUTCSeconds(),year:a.getUTCFullYear(),mon:a.getUTCMonth()+1,day:a.getUTCDate()});},
    StructToTime:d=>Date.UTC(d.year,d.mon-1,d.day,d.hour,d.min,d.sec)/1000,
    CopyRates:(symbol,tf,a,b,out)=>{const rows=a===1?(b===1?[c.bar]:c.recent):c.rangeBars;out.push(...rows);return rows.length;},
    CopyBuffer:(handle,buffer,shift,count,out)=>{assert.equal(shift,1);out.push(c.atr);return c.atrOK?1:0;},
    Occupied:()=>c.occupied,SymbolInfoTick:(symbol,out)=>{Object.assign(out,c.quote);return true;},
    SymbolInfoDouble:(symbol,k)=>c.specs[k],SymbolInfoInteger:(symbol,k)=>c.specs[k],
    AccountInfoDouble:k=>c.specs[k],Profit:(action,entry,stop)=>(action===0?stop-entry:entry-stop)*100,
    Event:(...args)=>c.events.push(args),Reject:(reason,bar)=>{c.terminals++;c.rejects.push(reason);}
  });
  c.trade={SetExpertMagicNumber:()=>{},Buy:(...a)=>{c.requests.push(a);return c.tradeOK;},Sell:(...a)=>{c.requests.push(a);return c.tradeOK;},ResultRetcode:()=>c.retcode,ResultOrder:()=>1,ResultDeal:()=>2};
  vm.createContext(c);vm.runInContext(translated,c);return c;
}
function plans(c){return c.events.filter(x=>x[0]==='DRY_RUN_PLAN');}
test('48 bars lock at 04:00, not at 03:59',()=>{
  const c=context();assert.equal(c.BuildRange(date+14399,date+14399,0),false);
  assert.equal(c.BuildRange(date+14400,date+14400,0),true);assert.equal(c.rangeHigh,110);
});
for(const kind of ['missing','duplicate','invalid','too_small']) test('range rejects '+kind,()=>{
  const c=context();if(kind==='missing')c.rangeBars.pop();
  if(kind==='duplicate')c.rangeBars[20].time=c.rangeBars[19].time;
  if(kind==='invalid')c.rangeBars[20].low=NaN;
  if(kind==='too_small')c.rangeBars.forEach(x=>{x.high=90.1;x.low=90;});
  assert.equal(c.BuildRange(date+14400,date+14400,0),false);assert.equal(c.rangeRejected,true);
});
for(const close of [90,110])test('boundary '+close+' retains state and updates extreme',()=>{
  const c=context();c.ready=true;c.side=1;c.extreme=112;c.bar={...c.bar,close,high:115,low:89};
  c.OnTick();assert.equal(c.signals,0);assert.equal(c.side,1);assert.equal(c.extreme,115);
});
test('strict inside consumes exactly once; repeat tick does not re-evaluate',()=>{
  const c=context();c.ready=true;c.side=1;c.extreme=112;c.OnTick();c.OnTick();
  assert.equal(c.signals,1);assert.equal(c.side,0);assert.equal(c.terminals,1);
});
test('opposite breakout replaces pending side',()=>{
  const c=context();c.ready=true;c.side=1;c.extreme=115;c.bar={...c.bar,close:89,low:88,high:100};
  c.OnTick();assert.equal(c.side,-1);assert.equal(c.extreme,88);
});
test('occupied resets pending breakout',()=>{
  const c=context();c.ready=true;c.side=1;c.extreme=115;c.occupied=true;c.OnTick();assert.equal(c.side,0);
});
test('2.5 ATR equality retains base, greater excursion tightens with 10 points',()=>{
  const a=context();a.Plan(true,90.1,a.bar.time);assert.equal(plans(a)[0][4],90);
  const b=context();b.atr=3.9;b.Plan(true,90.1,b.bar.time);assert.equal(plans(b)[0][4],95.9);
});
test('rolling extreme uses all 12 bars; cannot widen original stop',()=>{
  const c=context();c.atr=1;c.recent[11].low=94;c.Plan(true,90.1,c.bar.time);
  assert.equal(plans(c)[0][4],93.9);
  const d=context();d.atr=1;d.recent.forEach(x=>x.low=80);d.Plan(true,90.1,d.bar.time);
  assert.equal(plans(d)[0][4],90);
});
test('short tightening uses highest eligible high plus buffer',()=>{
  const c=context();c.atr=1;c.recent[11].high=106;c.Plan(false,109.9,c.bar.time);
  assert.equal(plans(c)[0][4],106.1);
});
test('absent ATR and fewer than 12 recent bars reject',()=>{
  const c=context();c.atrOK=false;c.Plan(true,90.1,c.bar.time);assert.deepEqual(c.rejects,['ATR_UNAVAILABLE']);
  const d=context();d.recent.pop();d.Plan(true,90.1,d.bar.time);assert.deepEqual(d.rejects,['ROLLING_HISTORY_UNAVAILABLE']);
});
test('0.25 percent equity risk floors volume and target is 2R',()=>{
  const c=context();c.Plan(true,90.1,c.bar.time);const p=plans(c)[0];
  assert.equal(p[6],.02);assert.equal(p[7],20);assert.equal(p[5],120);assert.ok(p[7]<=25);
});
test('below minimum volume rejects rather than clamps',()=>{
  const c=context();c.specs.min=.03;c.Plan(true,90.1,c.bar.time);assert.deepEqual(c.rejects,['VOLUME_BELOW_MINIMUM']);
});
test('spread gate includes 15 percent and rejects greater',()=>{
  const a=context();a.quote.bid=98.5;a.Plan(true,90.1,a.bar.time);assert.equal(plans(a).length,1);
  const b=context();b.quote.bid=98.49;b.Plan(true,90.1,b.bar.time);assert.deepEqual(b.rejects,['SPREAD_TO_STOP']);
});
test('three diagnostic plans daily, fourth rejected; not actual entries',()=>{
  const c=context();for(let i=0;i<4;i++)c.Plan(true,90.1,c.bar.time);
  assert.equal(plans(c).length,3);assert.equal(c.dayCount,3);assert.deepEqual(c.rejects,['DAILY_CAP']);
});
test('entry at 22:00 and previous-day signal cannot enter',()=>{
  const c=context();c.now=date+22*3600;c.Plan(true,90.1,date+21*3600+55*60);
  assert.deepEqual(c.rejects,['ENTRY_CUTOFF_OR_DAY']);
  const d=context();d.now=date+86400;d.Plan(true,90.1,date+23*3600+55*60);
  assert.deepEqual(d.rejects,['ENTRY_CUTOFF_OR_DAY']);
});
test('margin insufficiency and wrong-direction risk metrics fail closed',()=>{
  const c=context();c.requiredMargin=10001;c.Plan(true,90.1,c.bar.time);assert.deepEqual(c.rejects,['MARGIN']);
  const d=context();d.Profit=()=>10;d.Plan(true,90.1,d.bar.time);assert.deepEqual(d.rejects,['RISK_METRICS']);
});

for(const code of [10009,10010,10008,10030])test('execution retcode '+code,()=>{
 const c=context();c.InpDryRun=false;c.InpExecAuthorized=true;c.retcode=code;c.Plan(true,90.1,c.bar.time);
 assert.equal(c.requests.length,1);assert.equal(c.accepted,code===10030?0:1);
 assert.equal(c.dayCount,1);assert.equal(c.terminals,1);
});
test('failed execution counts qualified plan and cannot retry same consumed signal',()=>{
 const c=context();c.ready=true;c.side=-1;c.extreme=90;c.InpDryRun=false;c.InpExecAuthorized=true;c.tradeOK=false;c.OnTick();c.OnTick();
 assert.equal(c.requests.length,1);assert.equal(c.accepted,0);assert.equal(c.side,0);assert.equal(c.dayCount,1);
});
test('max-lot clamp emits explicit execution telemetry',()=>{
 const c=context();c.InpDryRun=false;c.specs.max=.01;c.Plan(true,90.1,c.bar.time);
 assert.ok(c.events.some(x=>x[0]==='SIZE_CLAMPED_TO_MAX_LOT'));
});
