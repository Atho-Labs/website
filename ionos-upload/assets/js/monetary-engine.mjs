// Exact height-based issuance; fiat valuations are explicitly floating-point projections.
export const defaults = Object.freeze({start:7000000, years:5, basis:'protocol', blocks:900820,
  driver:'cap', market:1000000, price:1, growth:0.5, path:'growth', holding:10000,
  units:'USD', inflation:0, cap:0, customCap:21000000, compare:'age', view:100,
  feeMode:'manual', vbytes:600, raw:1000, rate:3, floor:0, directFee:1800,
  payment:1, daily:1, tps:10, feeBlock:0.025, revenueMode:'block',
  activeVbytes:1000000, overheadVbytes:1000, overheadRaw:4000, overheadWork:0,
  latticeGroups:1, hashGroups:0, share:0, power:0, electricity:0.15, pool:0, costs:0});
const options = {basis:['protocol','exact','custom'], driver:['cap','price'], path:['growth','flat'],
  units:['USD','ATHO'], compare:['age','issued'], feeMode:['manual','lattice','hash','mixed','direct'], revenueMode:['block','tps']};
const limits = {start:[0,2e9],years:[0,2000],blocks:[1,1e7],market:[1,1e12],price:[0,1e12],growth:[-100,100],
  holding:[0,1e15],inflation:[-99.99,100],cap:[0,1e12],customCap:[15875000,1e12],view:[1,2000],
  vbytes:[1,250000],raw:[1,250000],rate:[0,1e6],floor:[0,1e12],directFee:[0,1e12],payment:[0,1e12],
  daily:[0,1e9],tps:[0,1e6],feeBlock:[0,1e9],activeVbytes:[1e6,3e6],overheadVbytes:[0,3e6],
  overheadRaw:[0,12e6],overheadWork:[0,93000],latticeGroups:[0,1024],hashGroups:[0,1024],
  share:[0,100],power:[0,1e12],electricity:[0,1000],pool:[0,100],costs:[0,1e15]};
export function validate(input) {
  const state = {...defaults};
  for (const key of Object.keys(defaults)) {
    if (input[key] === undefined) continue;
    if (options[key]) {if (!options[key].includes(input[key])) throw Error(`Invalid ${key}`); state[key]=input[key];}
    else {const value=Number(input[key]), [lo,hi]=limits[key];
      if (!Number.isFinite(value)||value<lo||value>hi) throw Error(`${key}: enter ${lo.toLocaleString()}–${hi.toLocaleString()}`);
      state[key]=value;
    }
  }
  for (const key of ['start','cap','customCap','raw','vbytes','latticeGroups','hashGroups','activeVbytes','overheadVbytes','overheadRaw','overheadWork','directFee','floor']) {
    if (!Number.isSafeInteger(state[key])) throw Error(`${key}: enter a whole number`);
  }
  if (state.cap && state.cap<15875000) throw Error('Comparison cap must be at least 15,875,000 ATHO');
  return state;
}
export function rational(value) {
  const text=String(value);
  if (!/^\d+(\.\d{1,9})?$/.test(text)) throw Error('Use a nonnegative decimal with at most 9 decimal places');
  const [whole,part='']=text.split('.'); return [BigInt(whole+part),10n**BigInt(part.length)];
}
export function createEngine(config) {
  const A=BigInt(config.atomsPerCoin), E=BigInt(config.eraBlocks), rewards=config.rewardsAtoms.map(BigInt);
  const H=E*BigInt(rewards.length), tail=BigInt(config.tailAtoms);
  const coin=n=>Number(n)/Number(A);
  function supply(height,cap=null) {
    const h=BigInt(height); if(h<0n) throw Error('Negative height');
    let amount=0n;
    rewards.forEach((r,j)=>{const blocks=h-BigInt(j)*E; amount+=(blocks<0n?0n:blocks>E?E:blocks)*r;});
    if(h>H) amount+=(h-H)*tail;
    return cap!==null&&amount>cap?cap:amount;
  }
  function reward(h,cap=null) {h=BigInt(h); return h===0n?0n:supply(h,cap)-supply(h-1n,cap);}
  function capHeight(cap) {cap=BigInt(cap); const milestone=supply(H); if(cap<milestone)throw Error('Cap below milestone'); return H+(cap-milestone+tail-1n)/tail;}
  function cadence(s) {return s.basis==='exact'?[BigInt(config.secondsPerYear),BigInt(config.blockSeconds)]:s.basis==='custom'?rational(s.blocks):[BigInt(config.protocolBlocksPerYear),1n];}
  function blocks(years,s) {const [n,d]=rational(years),[bn,bd]=cadence(s); return n*bn/(d*bd);}
  function age(height,s) {const [bn,bd]=cadence(s); return Number(height)*Number(bd)/Number(bn);}
  function capFor(s) {return s.cap?BigInt(Math.round(s.cap*Number(A))):null;}
  function fee(s) {
    const official=['lattice','hash','mixed'].includes(s.feeMode);
    const size=s.feeMode==='hash'?s.vbytes:s.raw;
    const required=official?Math.max(config.fee.floorAtoms,Math.ceil(size*config.fee.atomsPerUnit)):null;
    const atoms=s.feeMode==='direct'?s.directFee:Math.max(official?required:s.floor,Math.ceil(s.rate*(official?size:s.vbytes)));
    return {atoms,coin:atoms/Number(A),required,official};
  }
  function capacity(s) {
    // User-supplied measured sizes and block overhead, not an unverified serialization estimator.
    const work=s.latticeGroups*config.capacity.latticeGroupWork+s.hashGroups*config.capacity.hashGroupWork;
    const budget=Math.floor(s.activeVbytes*config.capacity.workPerMillionVbytes/1e6);
    const bySize=Math.floor(Math.max(0,s.activeVbytes-s.overheadVbytes)/s.vbytes);
    const byRaw=Math.floor(Math.max(0,config.capacity.rawBytes-s.overheadRaw)/s.raw);
    // ceil(weight/4)=vbytes; use the conservative upper edge of the supplied vbyte bucket.
    const byWeight=Math.floor(Math.max(0,config.capacity.weight-4*s.overheadVbytes)/(4*s.vbytes));
    const byWork=work?Math.floor(Math.max(0,budget-s.overheadWork)/work):Infinity;
    const perBlock=Math.min(bySize,byRaw,byWeight,byWork);
    return {perBlock,tps:perBlock/config.blockSeconds,bySize,byRaw,byWeight,byWork,budget,work};
  }
  function scenario(input) {
    const s=validate(input),cap=capFor(s),h0=BigInt(s.start),h1=h0+blocks(s.years,s);
    const a=supply(h0,cap),b=supply(h1,cap),s0=coin(a),s1=coin(b);
    const m0=s.driver==='price'?s.price*s0:s.market, p0=s0?m0/s0:null;
    const q=s.units==='ATHO'?s.holding:p0?s.holding/p0:s.holding===0?0:null;
    if(q!==null&&q>s0&&s0>0)throw Error('Holding cannot exceed the modeled starting supply');
    const t=s.years,ratio=s0&&s1?s1/s0:null,logRatio=ratio?Math.log(ratio):null;
    const be=t&&ratio?Math.expm1(logRatio/t):null;
    const logGrowth=s.path==='flat'?(logRatio??0):t===0?0:s.growth===-100?-Infinity:t*Math.log1p(s.growth/100);
    const safeExp=x=>x>709?Infinity:Math.exp(x);
    const m1=m0===0?0:m0*safeExp(logGrowth),p1=s1?m1/s1:null;
    const v0=q===null||p0===null?null:q*p0;
    const value=q===0||v0===0?0:q===null||p1===null?null:v0*safeExp(logGrowth-logRatio);
    const real=value===null?null:v0===0?0:v0*safeExp(logGrowth-logRatio-t*Math.log1p(s.inflation/100));
    const nextH=h0+blocks(1,s),annual=coin(supply(nextH,cap)-a),f=fee(s),c=capacity(s);
    const actualTps=Math.min(s.tps,c.tps);
    const feesPerBlock=s.revenueMode==='block'?s.feeBlock:actualTps*config.blockSeconds*f.coin;
    const annualBlocks=Number(blocks(1,s)),subsidy=p0===null?null:annual*p0,feeRevenue=p0===null?null:annualBlocks*feesPerBlock*p0;
    const nextReward=coin(reward(h0+1n,cap));
    return {s,cap,h0,h1,a,b,s0,s1,m0,m1,p0,p1,q,v0,value,real,be,
      realBe:be===null?null:(1+be)*(1+s.inflation/100)-1,
      dilution:ratio?1-1/ratio:null,annual,annualBlocks,annualGrowth:s0?annual/s0:null,
      annualDilution:s0?annual/(s0+annual):null,requiredGain:s0?m0*annual/s0:null,
      gap:s0?m0*s.growth/100-m0*annual/s0:null,nextReward,fee:f,capacity:c,actualTps,feesPerBlock,
      feeEquivalent:f.coin?nextReward/(f.coin*config.blockSeconds):null,subsidy,feeRevenue,
      totalRevenue:subsidy===null?null:subsidy+feeRevenue,
      feeShare:nextReward+feesPerBlock?feesPerBlock/(nextReward+feesPerBlock):null,
      minerNet:subsidy===null?null:(subsidy+feeRevenue)*s.share/100*(1-s.pool/100)-s.power/1000*24*365*s.electricity-s.costs};
  }
  function samples(s,maxYears=s.years,from=BigInt(s.start)) {
    const end=from+blocks(maxYears,s),heights=new Set([from.toString(),end.toString()]);
    // Sample whole heights from one origin: no repeated annual rounding.
    for(let k=1;k<241;k++)heights.add((from+(end-from)*BigInt(k)/240n).toString());
    const events=[];
    for(let j=1;j<=7;j++)events.push(BigInt(j)*E);
    for(const coins of [...config.comparisonCapsCoins,s.cap||s.customCap])events.push(capHeight(BigInt(coins)*A));
    for(const h of events)for(const delta of [-1n,0n,1n])if(h+delta>=from&&h+delta<=end)heights.add((h+delta).toString());
    return [...heights].map(BigInt).sort((a,b)=>a<b?-1:a>b?1:0).map(h=>({h,t:age(h-from,s)}));
  }
  function trajectories(model) {
    const {s,h0,a,m0,p0,q,cap}=model;
    let cumulativeSubsidy=0,cumulativeFees=0,previous=null;
    return samples(s).map(({h,t})=>{
      const atoms=supply(h,cap),supplyCoins=coin(atoms),ratio=a?Number(atoms)/Number(a):null;
      const factor=s.path==='flat'?(ratio??1):t===0?1:s.growth===-100?0:Math.exp(t*Math.log1p(s.growth/100));
      const market=m0===0?0:m0*factor,price=supplyCoins?market/supplyCoins:null;
      const logGrowth=s.path==='flat'?Math.log(ratio??1):t===0?0:s.growth===-100?-Infinity:t*Math.log1p(s.growth/100);
      const value=q===0||model.v0===0?0:q===null||price===null?null:model.v0*Math.exp(logGrowth-Math.log(ratio));
      const real=value===null?null:model.v0===0?0:model.v0*Math.exp(logGrowth-Math.log(ratio)-t*Math.log1p(s.inflation/100));
      if(previous){
        const midT=(previous.t+t)/2,midH=h0+(h-h0+previous.h-h0)/2n,midSupply=coin(supply(midH,cap));
        const midRatio=a?midSupply/coin(a):1;
        const midFactor=s.path==='flat'?midRatio:s.growth===-100?0:Math.exp(midT*Math.log1p(s.growth/100));
        const midPrice=midSupply?m0*midFactor/midSupply:0;
        cumulativeSubsidy+=coin(atoms-previous.atoms)*midPrice;
        cumulativeFees+=Number(h-previous.h)*model.feesPerBlock*midPrice;
      }
      const row={h,t,atoms,supply:supplyCoins,price,value,real,flatPrice:p0,flatCapPrice:supplyCoins?m0/supplyCoins:null,flatValue:q===null||p0===null||!ratio?null:q*p0/ratio,
        flatPriceValue:model.v0,market,subsidy:cumulativeSubsidy,fees:cumulativeFees,total:cumulativeSubsidy+cumulativeFees};
      previous=row;return row;
    });
  }
  return {config,A,E,H,tail,coin,supply,reward,capHeight,cadence,blocks,age,capFor,fee,capacity,scenario,samples,trajectories};
}
export function encodeScenario(s) {const p=new URLSearchParams({v:'atho-monetary-v1'});for(const k of Object.keys(defaults))if(s[k]!==defaults[k])p.set(k,String(s[k]));return p.toString();}
export function decodeScenario(search) {const p=new URLSearchParams(search);if(p.has('v')&&p.get('v')!=='atho-monetary-v1')throw Error('Unsupported scenario version');const s={};for(const k of Object.keys(defaults))if(p.has(k))s[k]=p.get(k);return validate(s);}
