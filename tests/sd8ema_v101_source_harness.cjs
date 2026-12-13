// Source-derived tests with synthetic APIs; no native MQL/broker parity claim.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const {test}=require('node:test');
const source=fs.readFileSync(require('node:path').join(__dirname,'../config/research/sd_8ema/diagnostic_v101/SD_8EMA_Diag_TesterOnly_v101.mq5'),'utf8');
function extract(name,args){
 const m=new RegExp('(?:int|bool) '+name+'\\([^]*?\\)\\s*\\{').exec(source);assert.ok(m,name);
 let start=m.index+m[0].length,end=start,depth=1;
 while(depth){if(source[end]==='{')depth++;if(source[end]==='}')depth--;end++;}
 let body=source.slice(start,end-1).replace(/\/\/[^\n]*/g,'');
 body=body.replace(/OrderCalcProfit\(order_type, _Symbol, 1.0, entry_price, sl_price, profit_at_sl\)/g,'(profit_at_sl=profitValue,profitOK)');
 body=body.replace(/OrderCalcMargin\(order_type,_Symbol,out_lots,entry_price,margin\)/g,'(margin=marginValue,marginOK)');
 body=body.replace(/\(double\)/g,'').replace(/\b(?:double|int|bool)\s+/g,'let ');
 return `function ${name}(${args}) {${body}}`;
}
const translated=[extract('HasZoneOverlap','bar,z_low,z_high'),extract('FindLatestZone','rates,count'),extract('ComputeOrderCalcLots','order_type,entry_price,sl_price')].join('\n');
function context(){
 const c={Math,InpLookbackBars:60,InpBaseMaxBars:4,InpImpulseMinMult:1.8,InpRiskPercent:.25,_Symbol:'SYNTHETIC',
  z_low:0,z_high:0,out_imp_idx:-1,out_lots:0,profitValue:-10000,profitOK:true,marginValue:5,marginOK:true,
  ACCOUNT_EQUITY:'equity',ACCOUNT_MARGIN_FREE:'free',SYMBOL_VOLUME_MIN:'min',SYMBOL_VOLUME_MAX:'max',SYMBOL_VOLUME_STEP:'step',
  specs:{equity:10000,free:1000,min:.001,max:100,step:.001},MathAbs:Math.abs,MathMin:Math.min,MathMax:Math.max,MathFloor:Math.floor,
  MathIsValidNumber:Number.isFinite,NormalizeDouble:(x,n)=>Number(x.toFixed(n))};
 c.AccountInfoDouble=k=>c.specs[k];c.SymbolInfoDouble=(s,k)=>c.specs[k];vm.createContext(c);vm.runInContext(translated,c);return c;
}
function bars(){return Array.from({length:70},()=>({open:100,close:100,low:99,high:101}));}
function demand(b,i){b[i]={open:101,close:105,low:100,high:106};b[i+1]={open:100,close:101,low:99,high:102};}
test('zone overlap includes boundary equality but excludes near misses',()=>{
 const c=context();assert.equal(c.HasZoneOverlap({low:102,high:103},99,102),true);
 assert.equal(c.HasZoneOverlap({low:102.01,high:103},99,102),false);
});
test('departure at shift 2 is excluded; impulse at shift 3 is eligible',()=>{
 const c=context(),b=bars();demand(b,1);assert.equal(c.FindLatestZone(b,b.length),0);
 demand(b,2);assert.equal(c.FindLatestZone(b,b.length),1);assert.equal(c.out_imp_idx,2);
 assert.equal(c.z_low,99);assert.equal(c.z_high,102);
});
test('most recent qualifying zone wins',()=>{
 const c=context(),b=bars();demand(b,2);demand(b,10);assert.equal(c.FindLatestZone(b,b.length),1);assert.equal(c.out_imp_idx,2);
});
test('bearish impulse yields supply',()=>{
 const c=context(),b=bars();b[2]={open:99,close:95,low:94,high:100};b[3]={open:100,close:99,low:98,high:101};
 assert.equal(c.FindLatestZone(b,b.length),-1);assert.equal(c.z_high,101);
});
test('volume retains 0.001 steps and does not inflate to 2 decimals',()=>{
 const c=context();c.profitValue=-1800;assert.equal(c.ComputeOrderCalcLots(0,100,90),true);
 assert.equal(c.out_lots,.013);assert.ok(c.out_lots*1800<=25);
});
test('below minimum volume is rejected',()=>{
 const c=context();c.profitValue=-100000;assert.equal(c.ComputeOrderCalcLots(0,100,90),false);
});
test('maximum volume is floored to step',()=>{
 const c=context();c.profitValue=-1;c.specs.max=.0145;assert.equal(c.ComputeOrderCalcLots(0,100,90),true);assert.equal(c.out_lots,.014);
});
for(const mode of ['profit_fail','positive_profit','margin_fail','insufficient_margin','invalid_step'])test('reject '+mode,()=>{
 const c=context();if(mode==='profit_fail')c.profitOK=false;if(mode==='positive_profit')c.profitValue=10;
 if(mode==='margin_fail')c.marginOK=false;if(mode==='insufficient_margin')c.marginValue=2000;if(mode==='invalid_step')c.specs.step=NaN;
 assert.equal(c.ComputeOrderCalcLots(0,100,90),false);
});
