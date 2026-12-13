// Synthetic execution of translated MQL bodies. No native/broker parity claim.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {test}=require('node:test');
const source=fs.readFileSync(require('node:path').join(__dirname,'../config/research/demo_one_shot_20261214/Pivot_A_Demo_OneShot_v100.mq5'),'utf8');
function extract(name,args){
 const m=new RegExp('(?:bool|int) '+name+'\\([^]*?\\)\\s*\\{').exec(source);assert.ok(m,name);
 let start=m.index+m[0].length,end=start,depth=1;
 while(depth){if(source[end]==='{')depth++;if(source[end]==='}')depth--;end++;}
 let body=source.slice(start,end-1).replace(/\/\/[^\n]*/g,'');
 body=body.replace(/OrderCalcProfit\(order_type, _Symbol, 1.0, entry_price, sl_price, calc_profit\)/g,'(calc_profit=profitValue,profitOK)');
 body=body.replace(/OrderCalcMargin\(order_type, _Symbol, lots, entry_price, margin_req\)/g,'(margin_req=marginValue,marginOK)');
 body=body.replace(/OrderCalcMargin\(order_type,_Symbol,1.0,entry_price,margin_one\)/g,'(margin_one=marginUnit,marginOK)');
 body=body.replace(/D'2027.01.01 00:00:00'/g,'1798761600');
 body=body.replace(/\((?:double|int|ulong)\)/g,'').replace(/\b(?:double|int|bool|ulong)\s+/g,'let ');
 return `function ${name}(${args}) {${body}}`;
}
const translated=[extract('GetStepDigits','step'),extract('ComputeValidLots','order_type,entry_price,sl_price'),
 extract('PassesStopAndMarginChecks','order_type,lots,entry_price,sl_price,tp_price,bid,ask'),extract('HasOpenPositionForSymbolMagic',''),extract('DemoScope',''),extract('OpenPermit',''),extract('SpendPermit','')].join('\n');
function context(){
 const c={Math,_Symbol:'SYNTHETIC',InpCashRiskCap:10,InpMarginCap:10,InpDryRun:false,InpDemoAuthorized:true,InpSinglePosGuard:true,InpMagicNumber:1144993,
  ORDER_TYPE_BUY:0,ORDER_TYPE_SELL:1,out_lots:0,g_plan_loss_per_lot:0,g_plan_margin:0,g_cnt_margin_rej:0,g_permit:-1,g_permit_spent:false,g_permit_name:"SYNTHETIC_PERMIT",
  INVALID_HANDLE:-1,FILE_READ:1,FILE_WRITE:2,FILE_BIN:4,FILE_COMMON:8,SEEK_SET:0,
  MQL_TESTER:"tester",MQL_OPTIMIZATION:"optimization",MQL_FORWARD:"forward",MQL_TRADE_ALLOWED:"mql_allowed",
  ACCOUNT_LOGIN:"login",ACCOUNT_TRADE_MODE:"mode",ACCOUNT_TRADE_MODE_DEMO:0,ACCOUNT_MARGIN_MODE:"margin_mode",ACCOUNT_MARGIN_MODE_RETAIL_HEDGING:2,ACCOUNT_SERVER:"server",TERMINAL_TRADE_ALLOWED:"terminal_allowed",ACCOUNT_TRADE_ALLOWED:"account_allowed",
  PERIOD_M5:5,_Period:5,now:1797200000,flags:{tester:false,optimization:false,forward:false,mql_allowed:true,terminal_allowed:true},account:{login:1144985,mode:0,margin_mode:2,server:"VTMarkets-Demo",account_allowed:true},Print:()=>{},
  profitValue:-500,profitOK:true,marginValue:9.6,marginUnit:480,marginOK:true,positions:[],selected:null,
  ACCOUNT_EQUITY:'equity',ACCOUNT_MARGIN_FREE:'free',SYMBOL_VOLUME_MIN:'min',SYMBOL_VOLUME_MAX:'max',
  SYMBOL_VOLUME_STEP:'step',SYMBOL_POINT:'point',SYMBOL_TRADE_STOPS_LEVEL:'stops',POSITION_SYMBOL:'symbol',POSITION_MAGIC:'magic',
  specs:{equity:10000,free:1000,min:.001,max:100,step:.001,point:.01,stops:20},
  MathIsValidNumber:Number.isFinite,MathAbs:Math.abs,MathMin:Math.min,MathFloor:Math.floor,MathRound:Math.round,
  NormalizeDouble:(x,n)=>Number(x.toFixed(n))};
 c.AccountInfoDouble=k=>c.specs[k];c.SymbolInfoDouble=(s,k)=>c.specs[k];c.SymbolInfoInteger=(s,k)=>c.specs[k];
 c.PositionsTotal=()=>c.positions.length;c.PositionGetTicket=i=>{c.selected=c.positions[i];return i+1;};
 c.PositionGetString=k=>c.selected[k];c.PositionGetInteger=k=>c.selected[k];
 c.MQLInfoInteger=k=>c.flags[k];c.TerminalInfoInteger=k=>c.flags[k];c.AccountInfoInteger=k=>c.account[k];c.AccountInfoString=k=>c.account[k];c.TimeCurrent=()=>c.now;c.OrdersTotal=()=>0;
 c.store={open:false,size:0,value:0};
 c.FileOpen=()=>{if(c.store.open)return -1;c.store.open=true;return 1;};c.FileSize=()=>c.store.size;
 c.FileWriteInteger=(h,value)=>{c.store.value=value;c.store.size=4;return 4;};c.FileReadInteger=()=>c.store.value;
 c.FileFlush=()=>{};c.FileSeek=()=>{};c.FileClose=()=>{c.store.open=false;};
 vm.createContext(c);vm.runInContext(translated,c);return c;
}

test('scope permits only bound demo BTCUSD M5 and denies real/tester/wrong account',()=>{
 const c=context();c._Symbol='BTCUSD';assert.equal(c.DemoScope(),true);
 for(const [field,value] of [['mode',2],['login',1144986],['server','LIVE'],['margin_mode',0]]){
  const a=context();a._Symbol='BTCUSD';a.account[field]=value;assert.equal(a.DemoScope(),false);
 }
 const a=context();a._Symbol='BTCUSD';a.flags.tester=true;assert.equal(a.DemoScope(),false);
 const b=context();b._Symbol='BTCUSD';b.now=1798761600;assert.equal(b.DemoScope(),false);
});
test('one-shot sizes to both $10 loss and $10 margin with 0.01 steps',()=>{
 const c=context();assert.equal(c.ComputeValidLots(0,100,90),true);
 assert.equal(c.out_lots,.02);assert.ok(c.out_lots*500<=10);assert.ok(c.out_lots*480<=10);
});
test('wide stop reduces volume rather than exceeding cash cap',()=>{
 const c=context();c.profitValue=-900;assert.equal(c.ComputeValidLots(0,100,90),true);assert.equal(c.out_lots,.011);
});
test('below-minimum volume rejects rather than clamping up',()=>{
 const c=context();c.profitValue=-20000;assert.equal(c.ComputeValidLots(0,100,90),false);
});
test('actual margin recalculation above cap rejects',()=>{
 const c=context();c.marginValue=10.01;assert.equal(c.PassesStopAndMarginChecks(0,.02,100.1,99,102,100,100.1),false);
});
test('exclusive permit persists a spent state across reinitialization',()=>{
 const c=context();c._Symbol='BTCUSD';assert.equal(c.OpenPermit(),true);assert.equal(c.SpendPermit(),true);
 assert.equal(c.store.value,1);assert.equal(c.SpendPermit(),false);
 c.FileClose();c.g_permit_spent=false;assert.equal(c.OpenPermit(),true);assert.equal(c.g_permit_spent,true);assert.equal(c.SpendPermit(),false);
});
test('second instance cannot open an already locked permit',()=>{
 const c=context();c._Symbol='BTCUSD';c.store.open=true;assert.equal(c.OpenPermit(),false);
});
for(const mode of ['dry','not_authorized','existing_position','trading_disabled'])test('permit cannot be consumed: '+mode,()=>{
 const c=context();c._Symbol='BTCUSD';assert.equal(c.OpenPermit(),true);
 if(mode==='dry')c.InpDryRun=true;if(mode==='not_authorized')c.InpDemoAuthorized=false;
 if(mode==='existing_position')c.positions=[{}];if(mode==='trading_disabled')c.flags.terminal_allowed=false;
 assert.equal(c.SpendPermit(),false);assert.equal(c.store.value,0);
});
