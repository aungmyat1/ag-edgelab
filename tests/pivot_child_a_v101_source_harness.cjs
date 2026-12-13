// Synthetic execution of translated MQL bodies. No native/broker parity claim.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {test}=require('node:test');
const source=fs.readFileSync(require('node:path').join(__dirname,'../config/research/pivot_ema_rsi/policy_a_v101/Pivot_Dual_Ema_Rsi_Child_A_v101.mq5'),'utf8');
function extract(name,args){
 const m=new RegExp('(?:bool|int) '+name+'\\([^]*?\\)\\s*\\{').exec(source);assert.ok(m,name);
 let start=m.index+m[0].length,end=start,depth=1;
 while(depth){if(source[end]==='{')depth++;if(source[end]==='}')depth--;end++;}
 let body=source.slice(start,end-1).replace(/\/\/[^\n]*/g,'');
 body=body.replace(/OrderCalcProfit\(order_type, _Symbol, 1.0, entry_price, sl_price, calc_profit\)/g,'(calc_profit=profitValue,profitOK)');
 body=body.replace(/OrderCalcMargin\(order_type, _Symbol, lots, entry_price, margin_req\)/g,'(margin_req=marginValue,marginOK)');
 body=body.replace(/\((?:double|int|ulong)\)/g,'').replace(/\b(?:double|int|bool|ulong)\s+/g,'let ');
 return `function ${name}(${args}) {${body}}`;
}
const translated=[extract('GetStepDigits','step'),extract('ComputeValidLots','order_type,entry_price,sl_price'),
 extract('PassesStopAndMarginChecks','order_type,lots,entry_price,sl_price,tp_price,bid,ask'),extract('HasOpenPositionForSymbolMagic','')].join('\n');
function context(){
 const c={Math,_Symbol:'SYNTHETIC',InpRiskPercent:.25,InpSinglePosGuard:true,InpMagicNumber:1144993,
  ORDER_TYPE_BUY:0,ORDER_TYPE_SELL:1,out_lots:0,g_plan_loss_per_lot:0,g_plan_margin:0,g_cnt_margin_rej:0,
  profitValue:-1800,profitOK:true,marginValue:5,marginOK:true,positions:[],selected:null,
  ACCOUNT_EQUITY:'equity',ACCOUNT_MARGIN_FREE:'free',SYMBOL_VOLUME_MIN:'min',SYMBOL_VOLUME_MAX:'max',
  SYMBOL_VOLUME_STEP:'step',SYMBOL_POINT:'point',SYMBOL_TRADE_STOPS_LEVEL:'stops',POSITION_SYMBOL:'symbol',POSITION_MAGIC:'magic',
  specs:{equity:10000,free:1000,min:.001,max:100,step:.001,point:.01,stops:20},
  MathIsValidNumber:Number.isFinite,MathAbs:Math.abs,MathFloor:Math.floor,MathRound:Math.round,
  NormalizeDouble:(x,n)=>Number(x.toFixed(n))};
 c.AccountInfoDouble=k=>c.specs[k];c.SymbolInfoDouble=(s,k)=>c.specs[k];c.SymbolInfoInteger=(s,k)=>c.specs[k];
 c.PositionsTotal=()=>c.positions.length;c.PositionGetTicket=i=>{c.selected=c.positions[i];return i+1;};
 c.PositionGetString=k=>c.selected[k];c.PositionGetInteger=k=>c.selected[k];
 vm.createContext(c);vm.runInContext(translated,c);return c;
}
test('fine and non-power-of-ten step precision',()=>{
 const c=context();assert.equal(c.GetStepDigits(.001),3);assert.equal(c.GetStepDigits(.25),2);
 assert.equal(c.ComputeValidLots(0,100,90),true);assert.equal(c.out_lots,.013);assert.ok(c.out_lots*1800<=25);
});
test('volume max floors to step without increasing risk',()=>{
 const c=context();c.specs.max=.0145;c.profitValue=-1;
 assert.equal(c.ComputeValidLots(0,100,90),true);assert.equal(c.out_lots,.014);
});
for(const mode of ['below_min','invalid_step','positive_profit','profit_api_fail'])test('sizing rejects '+mode,()=>{
 const c=context();if(mode==='below_min')c.profitValue=-100000;if(mode==='invalid_step')c.specs.step=NaN;
 if(mode==='positive_profit')c.profitValue=10;if(mode==='profit_api_fail')c.profitOK=false;
 assert.equal(c.ComputeValidLots(0,100,90),false);
});
test('matching symbol and magic blocks; unrelated positions do not',()=>{
 const c=context();c.positions=[{symbol:'OTHER',magic:1144993},{symbol:'SYNTHETIC',magic:1}];
 assert.equal(c.HasOpenPositionForSymbolMagic(),false);
 c.positions.push({symbol:'SYNTHETIC',magic:1144993});assert.equal(c.HasOpenPositionForSymbolMagic(),true);
});
test('buy minimum stop uses bid, not entry ask',()=>{
 const c=context();assert.equal(c.PassesStopAndMarginChecks(0,.01,100.1,99.85,101,100,100.1),false);
 assert.equal(c.PassesStopAndMarginChecks(0,.01,100.1,99.7,101,100,100.1),true);
});
test('sell minimum stop uses ask, not entry bid',()=>{
 const c=context();assert.equal(c.PassesStopAndMarginChecks(1,.01,100,100.25,99,100,100.1),false);
 assert.equal(c.PassesStopAndMarginChecks(1,.01,100,100.4,99,100,100.1),true);
});
test('stop direction rejected even when absolute distance would pass',()=>{
 const c=context();assert.equal(c.PassesStopAndMarginChecks(0,.01,100.1,102,103,100,100.1),false);
});
for(const mode of ['api_failure','insufficient','invalid_free'])test('margin rejects '+mode,()=>{
 const c=context();if(mode==='api_failure')c.marginOK=false;if(mode==='insufficient')c.marginValue=2000;
 if(mode==='invalid_free')c.specs.free=NaN;
 assert.equal(c.PassesStopAndMarginChecks(0,.01,100.1,99,102,100,100.1),false);
});
const predicates=['pivot_long','pivot_short','ema_long','ema_short','rsi_long','rsi_short'].map(name=>{
 const m=new RegExp('bool '+name+'\\s*=([^]*?);').exec(source);assert.ok(m,name);return 'var '+name+'='+m[1]+';';
}).join('\n');
function signals(close,previous,current){
 const c=context();Object.assign(c,{p:100,bars:[{close}],fast_ema:[100.5],slow_ema:[100],rsi:[current,previous],
  InpRsiMidline:50,InpRsiOversold:35,InpRsiOverbought:65});vm.runInContext(predicates,c);return c;
}
test('strict Policy A rejects boundary and opposite-side reclaim',()=>{
 let c=signals(100,49,51);assert.equal(c.pivot_long,false);assert.equal(c.pivot_short,false);
 c=signals(99,34,36);assert.equal(c.pivot_long,false);
});
test('both midline and extreme rebound are enabled',()=>{
 assert.equal(signals(101,50,51).rsi_long,true);assert.equal(signals(101,35,36).rsi_long,true);
 assert.equal(signals(99,50,49).rsi_short,true);assert.equal(signals(99,65,64).rsi_short,true);
 assert.equal(signals(101,34,35).rsi_long,false);assert.equal(signals(99,66,65).rsi_short,false);
});
test('EMA alignment also requires close beyond fast EMA',()=>{
 assert.equal(signals(100.25,49,51).ema_long,false);assert.equal(signals(101,49,51).ema_long,true);
});
