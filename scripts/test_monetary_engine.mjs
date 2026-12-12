import {createEngine,defaults,validate,encodeScenario,decodeScenario} from '../assets/js/monetary-engine.mjs';
const assert={
  ok:(value,message='Assertion failed')=>{if(!value)throw Error(message);},
  equal:(a,b)=>{if(a!==b)throw Error(`${String(a)} != ${String(b)}`);},
  deepEqual:(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('Objects differ');},
  throws:fn=>{let threw=false;try{fn();}catch{threw=true;}if(!threw)throw Error('Expected rejection');}
};
const config=typeof process!=='undefined'
  ?JSON.parse((await import('node:fs')).readFileSync(new URL('../assets/files/monetary-config.json',import.meta.url)))
  :await (await fetch(new URL('../assets/files/monetary-config.json',import.meta.url))).json();
const e=createEngine(config),A=e.A;
let checks=0;
function equal(a,b){assert.equal(a,b);checks++;}
function close(a,b,tol=1e-8){assert.ok(Math.abs(a-b)<tol,`${a} != ${b}`);checks++;}
equal(e.supply(0n),0n);equal(e.reward(0n),0n);equal(e.supply(1n),8n*A);
let total=0n;
for(let j=0;j<7;j++){
  const h=BigInt(j+1)*e.E,r=BigInt(config.rewardsAtoms[j]);total+=r*e.E;
  equal(e.supply(h),total);equal(e.reward(h),r);equal(e.supply(h)-e.supply(h-1n),r);
  equal(e.reward(h+1n),j===6?e.tail:BigInt(config.rewardsAtoms[j+1]));
}
equal(e.supply(7000000n),15875000n*A);equal(e.reward(7000001n),6250000n);
const defaultModel=e.scenario(defaults);
equal(defaultModel.b,1615650625n*1000000n);close(defaultModel.dilution,0.017423708173,1e-12);
close(e.scenario({...defaults,growth:0}).value,9825.76291827,1e-7);
close(defaultModel.value,10073.88406141,0.01);
equal(e.supply(e.blocks(100,defaults)),21067625n*A);
equal(e.blocks(1,defaults),900820n);equal(e.blocks(1,{...defaults,basis:'exact'}),901028n);
equal(e.blocks(2,{...defaults,basis:'exact'}),1802057n);
equal(e.blocks(.5,{...defaults,basis:'custom',blocks:900820.5}),450410n);
close(defaultModel.annualGrowth,.003546535433,1e-12);close(defaultModel.subsidy,3546.535433,1e-6);
for(const [coins,h] of [[21000000,89000000n],[84000000,1097000000n],[105000000,1433000000n]]){
  const cap=BigInt(coins)*A;equal(e.capHeight(cap),h);equal(e.supply(h,cap),cap);equal(e.reward(h+1n,cap),0n);
  equal(e.reward(h,cap),e.tail);equal(e.supply(h-1n,cap),cap-e.tail);
}
const partial=15875000n*A+1n;equal(e.capHeight(partial),7000001n);equal(e.reward(7000001n,partial),1n);equal(e.reward(7000002n,partial),0n);
const zero=e.scenario({...defaults,years:0});equal(zero.be,null);equal(zero.value,10000);equal(zero.a,zero.b);
equal(e.scenario({...defaults,holding:0}).value,0);equal(e.scenario({...defaults,growth:-100}).value,0);
equal(e.scenario({...defaults,growth:-100,years:0}).value,10000);
const genesis=e.scenario({...defaults,start:0});equal(genesis.p0,null);equal(genesis.q,null);equal(genesis.annualGrowth,null);
const real=e.scenario({...defaults,inflation:2});close(real.realBe,(1+real.be)*1.02-1);
for(const growth of [-100,-2,0,100])for(const inflation of [-99.99,0,100])for(const holding of [0,10000]){
  const extreme=e.scenario({...defaults,years:2000,growth,inflation,holding});
  assert.ok(!Number.isNaN(extreme.real));assert.ok(e.trajectories(extreme).every(r=>!Number.isNaN(r.real)));
}
close(e.scenario({...defaults,growth:real.realBe*100,inflation:2}).real,10000,1e-7);
close(e.scenario({...defaults,growth:defaultModel.be*100}).value,10000,1e-7);
close(e.scenario({...defaults,path:'flat'}).value,10000);
equal(e.fee(defaults).atoms,1800);
equal(e.fee({...defaults,feeMode:'hash',rate:0}).atoms,600);
equal(e.fee({...defaults,feeMode:'hash',vbytes:1100}).required,1100);
equal(e.fee({...defaults,feeMode:'lattice',raw:2000}).required,2000);
equal(e.fee({...defaults,feeMode:'mixed',raw:2000}).required,2000);
equal(e.fee({...defaults,rate:0,floor:0}).atoms,0);
equal(e.scenario({...defaults,rate:0,floor:0}).feeEquivalent,null);
equal(e.scenario({...defaults,tps:1000000,revenueMode:'tps'}).actualTps,defaultModel.capacity.tps);
for(const invalid of [{years:-1},{market:NaN},{inflation:-100},{growth:-101},{start:1.5},{cap:1},{customCap:15875000.5},{basis:'oops'},{holding:1e15}])assert.throws(()=>e.scenario({...defaults,...invalid}));
assert.throws(()=>decodeScenario('?v=wrong'));assert.throws(()=>decodeScenario('?years=Infinity'));
assert.deepEqual(decodeScenario(encodeScenario({...defaults,basis:'exact',growth:-2})),{...defaults,basis:'exact',growth:-2});
for(const years of [0,1,5,100,2000]){
  const s={...defaults,years,growth:100},m=e.scenario(s),rows=e.trajectories(m);
  equal(rows[0].h,m.h0);equal(rows.at(-1).h,m.h1);equal(rows.at(-1).atoms,m.b);
  assert.ok(rows.length<=280);assert.ok(rows.every(r=>!Number.isNaN(r.value)&&!Number.isNaN(r.real)));
}
const before=performance.now();for(let i=0;i<100;i++)e.trajectories(e.scenario({...defaults,years:2000}));
console.log(`${checks} monetary assertions passed; 2,000-year engine mean ${(performance.now()-before)/100} ms (not browser rendering)`);
export const results={checks,meanMs:(performance.now()-before)/100};
