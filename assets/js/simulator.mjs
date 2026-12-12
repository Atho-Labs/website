import {createEngine, defaults, validate, encodeScenario, decodeScenario} from './monetary-engine.mjs';
const $=id=>document.getElementById(id), colors=['#46a7ff','#ffb066','#57d6c6','#ba9cff','#d9e8ff'];
const num=(n,d=2)=>n===null||Number.isNaN(n)?'Not defined':!Number.isFinite(n)?'Out of range':Math.abs(n)>=1e15?n.toExponential(4):n.toLocaleString('en-US',{maximumFractionDigits:d});
const usd=n=>n===null?'Not defined':!Number.isFinite(n)?'Out of range':`$${num(n,Math.abs(n)>0&&Math.abs(n)<0.01?10:Math.abs(n)<1?6:2)}`;
const pct=n=>n===null?'Not defined':`${num(n*100,5)}%`;
const compact=n=>Math.abs(n)>=1e9?`${num(n/1e9,2)}B`:Math.abs(n)>=1e6?`${num(n/1e6,2)}M`:Math.abs(n)>=1e3?`${num(n/1e3,1)}k`:num(n,3);
const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const metric=(label,value,note)=>`<article class="lab-metric"><span>${label}</span><strong>${value}</strong><small>${note}</small><a href="#scenario-drawer" data-assumptions>Change assumptions</a></article>`;
const groups=[
  ['Monetary policy & time',[
    ['start','Start block height','number','Tail milestone = 7,000,000; genesis = 0.'],
    ['years','Holding horizon · years','number','0–2,000 years. Fractional years supported.',0,2000,.01],
    ['basis','Annual block-count basis',['protocol:Protocol year · 900,820','exact:Exact 365 days · 901,028.57','custom:Custom projection'],'Changes time mapping, not block rewards.'],
    ['blocks','Custom blocks / year','number','Used only in custom mode.',1,1e7,.01],
    ['view','Supply chart · years from genesis','range','Zoom the supply and capped comparison charts.',1,2000,1],
    ['cap','Policy being modeled',['0:Official · permanent tail','21000000:Counterfactual · 21M cap','84000000:Counterfactual · 84M cap','105000000:Counterfactual · 105M cap'],'Official Atho has no hard cap.'],
    ['customCap','Extra comparison ceiling · ATHO','number','Additional counterfactual curve; minimum 15.875M.',15875000,1e12,1],
    ['compare','Comparison price basis',['age:Same-age capped schedule','issued:Fully issued denominators'],'Fully issued is a static arithmetic benchmark.']]],
  ['Value & holdings',[
    ['driver','Valuation input',['cap:Hypothetical market cap','price:Hypothetical unit price'],'Changing age holds this input constant.'],
    ['market','Starting market cap · USD','number','No live market feed or price prediction.',1,1e12,1],
    ['price','Starting price · USD / ATHO','number','Used only in unit-price mode.',0,1e12,.000001],
    ['path','Market-cap path',['growth:Constant annual growth','flat:Supply-linked · flat unit price'],'Flat price tracks supply, not constant CAGR.'],
    ['growth','Cap growth · % / year','range','Typed range −100% to +100%.',-100,100,.01],
    ['holding','Starting holding','number','Cannot exceed modeled supply.',0,1e15,.01],
    ['units','Holding units',['USD:USD value','ATHO:ATHO quantity'],'Changing units preserves coin quantity.'],
    ['inflation','Fiat inflation · % / year','number','Constant hypothetical rate, above −100%.',-99.99,100,.01]]],
  ['Fees & demand',[
    ['feeMode','Transaction fee mode',['manual:Illustrative · manual vbytes','lattice:Launch policy · Lattice','hash:Launch policy · Hash-only','mixed:Launch policy · mixed inputs','direct:Known total fee · atoms'],'No unverified signature-size preset.'],
    ['vbytes','Measured transaction · vbytes','number','ceil((3 × base bytes + raw bytes) / 4).',1,250000,1],
    ['raw','Measured transaction · raw bytes','number','Required for policy fees and raw capacity.',1,250000,1],
    ['rate','Atoms per fee unit','number','Raw byte for Lattice/mixed; vbyte for Hash/manual.',0,1e6,.01],
    ['floor','Illustrative minimum · atoms','number','Manual mode only; official floor stays 600.',0,1e12,1],
    ['directFee','Known total fee · atoms','number','Direct mode only.',0,1e12,1],
    ['payment','Payment amount · ATHO','number','Used to show fee as a percentage.',0,1e12,.01],
    ['daily','Payments / day','number','Recurring cost assumes 365 days.',0,1e9,1],
    ['tps','Requested transactions / second','number','Demand shown separately from modeled capacity.',0,1e6,.01]]],
  ['Mining & capacity · advanced',[
    ['revenueMode','Mining fee assumption',['block:Average ATHO fees / block','tps:Feasible TPS × transaction fee'],'Fee/block bypasses the demand model.'],
    ['feeBlock','Average fees · ATHO / block','number','Hypothetical, not observed network fees.',0,1e9,.001],
    ['activeVbytes','Assumed active block · vbytes','number','ASWB work budget is derived from this limit.',1e6,3e6,1],
    ['overheadVbytes','Block overhead · vbytes','number','Editable allowance; not a validated block template.',0,3e6,1],
    ['overheadRaw','Block overhead · raw bytes','number','Header, coinbase and non-payment allowance.',0,12e6,1],
    ['overheadWork','Other block signature work','number','Reserve for non-modeled signature groups.',0,93000,1],
    ['latticeGroups','Lattice signer groups / tx','number','1 shared work unit per distinct signer group.',0,1024,1],
    ['hashGroups','Hash signer groups / tx','number','64 shared work units per distinct signer group.',0,1024,1],
    ['share','Miner hashrate share · %','number','Optional gross revenue share, not a guarantee.',0,100,.01],
    ['power','Miner power · watts','number','Constant consumption, all day.',0,1e12,1],
    ['electricity','Electricity · USD / kWh','number','Optional operating cost.',0,1000,.001],
    ['pool','Pool fee · %','number','Applied to modeled miner gross revenue.',0,100,.01],
    ['costs','Other annual costs · USD','number','Before tax; excludes capital appreciation.',0,1e15,.01]]]
];
const basicKeys=new Set(['years','market','growth','holding','basis']);
const basicLabels={years:'Explore how many years?',market:'Starting market value · USD',growth:'Annual market growth · %',holding:'Your example holding',basis:'Blocks per year'};
const basicHints={years:'Starts at the tail milestone by default.',market:'Hypothetical total coin value—not a live price.',growth:'0% means no market growth. Not a forecast.',holding:'Example starting value in USD.',basis:'Default: 900,820 blocks, matching the monetary policy.'};
let engine,state,model,raf,charts=[],saved=[],hidden=new Map(),inspectors=new Map(),statusTimer;
function announce(text){$('lab-status').textContent=text;clearTimeout(statusTimer);statusTimer=setTimeout(()=>$('lab-status').textContent='',5000);}
function makeControls(){
  const field=([key,label,type,hint,min=0,max=2e9,step=1])=>`<label class="lab-field" for="field-${key}"><span>${basicLabels[key]||label}</span>${Array.isArray(type)?`<select id="field-${key}" name="${key}">${type.map(o=>{const [value,...label]=o.split(':');return `<option value="${value}">${label.join(':')}</option>`;}).join('')}</select>`:`<input id="field-${key}" name="${key}" type="number" min="${min}" max="${max}" step="${step}" inputmode="decimal">${type==='range'?`<input type="range" min="${min}" max="${max}" step="${step}" aria-label="${label} slider" data-range="${key}">`:''}`}<small>${basicHints[key]||hint}</small></label>`;
  const fields=groups.flatMap(([,fields])=>fields);
  $('scenario-form').innerHTML=`<div class="lab-basic-fields">${['years','market','growth','holding','basis'].map(key=>field(fields.find(f=>f[0]===key))).join('')}</div><details id="advanced-controls" class="lab-advanced"><summary>More options <span>Profiles, fees, mining and custom assumptions</span></summary>${groups.map(([name,fields])=>`<details class="lab-control-group"><summary>${name}</summary><fieldset><legend class="sr-only">${name}</legend>${fields.filter(f=>!basicKeys.has(f[0])).map(field).join('')}</fieldset></details>`).join('')}</details><button type="button" id="advanced-notice" hidden>Custom advanced settings are active · review</button>`;
  $('advanced-notice').addEventListener('click',()=>{$('advanced-controls').open=true;document.querySelectorAll('.lab-control-group').forEach(d=>d.open=true);$('advanced-controls').scrollIntoView({block:'start'});});
  $('scenario-form').addEventListener('submit',e=>e.preventDefault());
  $('scenario-form').addEventListener('input',e=>{
    const key=e.target.name||e.target.dataset.range;if(!key)return;
    let next={...state,[key]:e.target.value};
    try{
      if(key==='units'&&model.q!==null)next.holding=next.units==='ATHO'?model.q:model.q*(model.p0??0);
      if(key==='driver'){next.market=model.m0;next.price=model.p0??0;}
      next=validate(next);const candidate=engine.scenario(next);
      state=next;model=candidate;$('scenario-error').textContent='';
      document.querySelectorAll('#scenario-form [aria-invalid]').forEach(n=>n.removeAttribute('aria-invalid'));
      syncControls(e.target);schedule();
      if(key==='basis'&&state.basis==='custom'){
        const field=$('field-blocks');for(let parent=field.parentElement;parent;parent=parent.parentElement)if(parent.tagName==='DETAILS')parent.open=true;
        requestAnimationFrame(()=>field.focus());
      }
    }catch(error){$('scenario-error').textContent=error.message;e.target.setAttribute('aria-invalid','true');}
  });
}
function syncControls(active=null){for(const key of Object.keys(defaults)){
  const input=$(`field-${key}`);if(input&&input!==active)input.value=state[key];
  const range=document.querySelector(`[data-range="${key}"]`);if(range&&range!==active)range.value=state[key];
  }
  $('field-blocks').disabled=state.basis!=='custom';$('field-price').disabled=state.driver!=='price';$('field-market').disabled=state.driver!=='cap';
  $('field-growth').disabled=state.path==='flat';document.querySelector('[data-range="growth"]').disabled=state.path==='flat';
  $('advanced-notice').hidden=!Object.keys(defaults).some(k=>!basicKeys.has(k)&&state[k]!==defaults[k]);
  const holdingLabel=$('field-holding').closest('label');holdingLabel.querySelector('small').textContent=state.units==='ATHO'?'Example coin quantity in ATHO. More options changes units.':basicHints.holding;
  $('field-market').closest('label').hidden=state.driver==='price';
}
function schedule(){cancelAnimationFrame(raf);raf=requestAnimationFrame(render);}
function setScenario(next){try{const valid=validate(next),candidate=engine.scenario(valid);state=valid;model=candidate;syncControls();$('scenario-error').textContent='';render();}catch(e){$('scenario-error').textContent=e.message;}}
function table(headers,rows,caption){return `<table><caption>${caption}</caption><thead><tr>${headers.map(h=>`<th scope="col">${escape(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(c=>`<td>${escape(c)}</td>`).join('')}</tr>`).join('')}</tbody></table>`;}
function download(blob,name){const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);}
function chart(id,title,description,rows,series,{xLabel='Years',unit='',step=false,logX=false}={}){
  const root=$(id),visible=series.filter(s=>!hidden.get(`${id}/${s.key}`));
  const width=Math.max(260,Math.min(1100,root.clientWidth-36)),height=300,left=68,right=22,top=20,bottom=46;
  const minX=rows[0]?.x??0,maxX=rows.at(-1)?.x??1;
  const transform=x=>logX?Math.log10(x):x,loX=transform(minX),hiX=transform(maxX);
  const x=n=>left+(transform(n)-loX)/(hiX-loX||1)*(width-left-right);
  const values=rows.flatMap(r=>visible.map(s=>r[s.key])).filter(v=>v!==null&&Number.isFinite(v));
  const minY=Math.min(0,...values),maxY=Math.max(0,...values),span=maxY-minY||1;
  const y=n=>height-bottom-(n-minY)/span*(height-bottom-top);
  let svg=`<svg class="chart-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="${escape(title)}. ${escape(description)}"><title>${escape(title)}</title><desc>${escape(description)}. Use the data table for exact values.</desc>`;
  for(let j=0;j<=4;j++){const value=minY+span*j/4,yy=y(value);svg+=`<path d="M${left},${yy}H${width-right}" stroke="#213346" stroke-width="1"/><text x="${left-10}" y="${yy+4}" text-anchor="end">${compact(value)}</text>`;}
  for(let j=0;j<=4;j++){const value=logX?10**(loX+(hiX-loX)*j/4):minX+(maxX-minX)*j/4;svg+=`<text x="${x(value)}" y="${height-24}" text-anchor="middle">${compact(value)}</text>`;}
  svg+=`<text x="${width-right}" y="${height-4}" text-anchor="end">${escape(xLabel)}</text>`;
  visible.forEach((s,index)=>{let path='',prev=null;for(const r of rows){const value=r[s.key];if(value===null||!Number.isFinite(value)){prev=null;continue;}const xx=x(r.x),yy=y(value);path+=prev===null?`M${xx},${yy}`:step?`H${xx}V${yy}`:`L${xx},${yy}`;prev=r;}svg+=`<path d="${path}" fill="none" stroke="${s.color||colors[index]}" stroke-width="2.5" ${s.dash?'stroke-dasharray="7 5"':''}/>`;});
  svg+='<path class="chart-crosshair" d="" stroke="#dbefff" stroke-opacity=".5" stroke-dasharray="3 4"/></svg>';
  const selected=root.querySelector('.chart-scrub')?.value??0;
  root.innerHTML=`<h3>${title}</h3><p class="chart-description">${description} ${unit?`Vertical axis: ${escape(unit)}.`:''}</p>${svg}<div class="chart-legend">${series.map((s,i)=>`<button type="button" data-series="${s.key}" aria-pressed="${!hidden.get(`${id}/${s.key}`)}"><i style="--series:${s.color||colors[i]}"></i>${escape(s.label)}</button>`).join('')}</div><label class="lab-small" for="scrub-${id}">Inspect a point · ${xLabel}</label><input class="chart-scrub" id="scrub-${id}" type="range" min="0" max="${rows.length-1}" value="${Math.min(selected,rows.length-1)}" step="1"><div class="chart-inspect" aria-live="off"></div><div class="chart-actions"><button data-export="csv">Download CSV</button><button data-export="png">Download PNG</button></div><details><summary>Accessible data table · ${rows.length} samples</summary><div class="lab-scroll"></div></details>`;
  root.querySelector('details').addEventListener('toggle',event=>{const area=root.querySelector('.lab-scroll');if(event.target.open&&!area.childElementCount)area.innerHTML=table([xLabel,'Block height',...series.map(s=>`${s.label} (${unit})`)],rows.map(r=>[num(r.x,6),r.h===undefined?'—':String(r.h),...series.map(s=>num(r[s.key],10))]),title);});
  const inspect=index=>{const r=rows[index];root.querySelector('.chart-inspect').textContent=`${xLabel}: ${num(r.x,6)}${r.h!==undefined?` · Height ${num(Number(r.h),0)}`:''} · ${series.filter(s=>!hidden.get(`${id}/${s.key}`)).map(s=>`${s.label}: ${num(r[s.key],8)} ${unit}`).join(' · ')}`;root.querySelector('.chart-crosshair').setAttribute('d',`M${x(r.x)},${top}V${height-bottom}`);};
  const sync=index=>{inspect(index);for(const [otherId,other] of inspectors)if(otherId!==id&&other.axis===xLabel)other.show(rows[index].x);};
  inspectors.set(id,{axis:xLabel,show:value=>{let best=0;rows.forEach((r,i)=>{if(Math.abs(r.x-value)<Math.abs(rows[best].x-value))best=i;});root.querySelector('.chart-scrub').value=best;inspect(best);}});
  root.querySelector('.chart-scrub').addEventListener('input',e=>sync(Number(e.target.value)));
  root.querySelector('svg').addEventListener('pointermove',e=>{const box=e.currentTarget.getBoundingClientRect(),position=(e.clientX-box.left)/box.width*width;let best=0;rows.forEach((r,i)=>{if(Math.abs(x(r.x)-position)<Math.abs(x(rows[best].x)-position))best=i;});root.querySelector('.chart-scrub').value=best;sync(best);});
  root.querySelectorAll('[data-series]').forEach(button=>button.addEventListener('click',()=>{const key=`${id}/${button.dataset.series}`;hidden.set(key,!hidden.get(key));chart(id,title,description,rows,series,{xLabel,unit,step,logX});}));
  root.querySelector('[data-export=csv]').addEventListener('click',()=>{
    const quote=v=>`"${String(v).replaceAll('"','""')}"`;
    const lines=[['Atho configuration',engine.config.version],['Scenario',encodeScenario(state)],['Units',unit],['X basis',xLabel],['Sample x','Height','Supply atoms (if present)',...series.map(s=>s.label)],...rows.map(r=>[r.x,r.h??'',r.atoms??'',...series.map(s=>r[s.key]??'Not defined')])];
    download(new Blob([lines.map(row=>row.map(quote).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),`atho-${id}.csv`);
  });
  root.querySelector('[data-export=png]').addEventListener('click',async()=>{try{
    const image=new Image(),svgNode=root.querySelector('svg').cloneNode(true);svgNode.setAttribute('xmlns','http://www.w3.org/2000/svg');
    svgNode.querySelectorAll('text').forEach(t=>{t.setAttribute('fill','#b6d3ee');t.setAttribute('font-size','13');t.setAttribute('font-family','monospace');});
    const blob=new Blob([new XMLSerializer().serializeToString(svgNode)],{type:'image/svg+xml'}),url=URL.createObjectURL(blob);
    try{image.src=url;await image.decode();const canvas=document.createElement('canvas');canvas.width=1440;canvas.height=790;const ctx=canvas.getContext('2d');ctx.fillStyle='#060b11';ctx.fillRect(0,0,1440,790);ctx.fillStyle='#e2f0ff';ctx.font='28px monospace';ctx.fillText(title,36,48);ctx.font='18px monospace';ctx.fillText(`${unit} · ${xLabel} · ${engine.config.version}`,36,80);ctx.drawImage(image,0,100,1440,600);ctx.font='16px monospace';ctx.fillText('atho.io/simulator · Hypothetical scenario · See shared URL for assumptions',36,730);ctx.fillText(series.map(s=>s.label).join(' / ').slice(0,120),36,762);canvas.toBlob(b=>{if(b)download(b,`atho-${id}.png`);},'image/png');}finally{URL.revokeObjectURL(url);}
  }catch{announce('Chart export unavailable in this browser. CSV remains available.');}});
  inspect(Math.min(Number(selected),rows.length-1));charts.push(root);
}
function render(){
  charts=[];inspectors.clear();const m=model,s=state,c=engine.config,cap=m.cap;
  $('primary-metrics').innerHTML=metric('Future scheduled supply',`${num(m.s1,8)} ATHO`,`Height ${num(Number(m.h1),0)} · ${s.cap?'counterfactual capped':'official uncapped'} schedule`)+metric('Example price per ATHO',usd(m.p1),'Hypothetical market value divided by future supply—not a forecast')+metric('Growth to preserve value',pct(m.be),'Constant annual market growth needed to preserve the starting price at your endpoint')+metric('One year of mining subsidy',usd(m.subsidy),`${num(m.annual,8)} newly issued ATHO valued at the starting price`);
  $('scenario-brief').textContent=`${num(s.years)} years ahead · ${s.path==='flat'?'unit price held flat':`${num(s.growth)}% assumed annual market growth`} · ${s.cap?`${compact(s.cap)} hypothetical ceiling`:'Atho’s official permanent tail'}`;
  $('plain-result').textContent=m.value===null?'Choose a starting height with issued coins to model a holding.':`In this example, ${usd(m.v0)} becomes ${usd(m.value)} after ${num(s.years)} years. You still hold ${num(m.q,8)} ATHO. ${s.inflation?`After assumed inflation, its purchasing power is ${usd(m.real)}.`:'This is a modeled value, not a prediction.'}`;
  const basis=s.basis==='protocol'?'Protocol year':s.basis==='exact'?'Exact 365-day target':'Custom projection';
  $('policy-basis').innerHTML=`<strong>${basis} · ${num(m.annualBlocks,0)} whole blocks in the next modeled year</strong><br>${num(m.annual,8)} ATHO issuance · ${num(m.nextReward,8)} ATHO next-block reward<br>Height ${num(s.start,0)} to ${num(Number(m.h0+engine.blocks(1,s)),0)}. ${s.basis==='exact'?'Rational cadence: 31,536,000 / 35 = 901,028.5714 blocks/year.':s.basis==='protocol'?'Matches the monetary policy’s 900,820-block accounting year.':'Custom annual cadence is not a consensus change.'} <a href="#field-basis" data-assumptions>Change year basis</a>`;
  $('schedule-rows').innerHTML=c.rewardsAtoms.map((r,j)=>`<tr><td>${num(j*1e6+1,0)}–${num((j+1)*1e6,0)}</td><td>${num(engine.coin(BigInt(r)),8)}</td><td>${num(engine.coin(engine.supply(BigInt(j+1)*engine.E)),8)}</td></tr>`).join('')+'<tr><td>7,000,001 onward</td><td>0.0625</td><td>Permanent tail · no hard cap</td></tr>';
  const supplyRows=engine.samples(s,s.view,0n).map(({h,t})=>({x:t,h,atoms:engine.supply(h),official:engine.coin(engine.supply(h)),reward:engine.coin(engine.reward(h)),annual:engine.coin(engine.supply(h+engine.blocks(1,s))-engine.supply(h)),growth: h?100*Number(engine.supply(h+engine.blocks(1,s))-engine.supply(h))/Number(engine.supply(h)):null}));
  chart('supply-chart','Scheduled supply from genesis','Official Atho schedule. Era and tail boundaries are sampled explicitly.',supplyRows,[{key:'official',label:'Atho · permanent tail'}],{unit:'ATHO'});
  chart('reward-chart','Block subsidy','Step function at inclusive height boundaries; genesis emits zero.',supplyRows,[{key:'reward',label:'Subsidy at height'}],{unit:'ATHO / block',step:true});
  chart('inflation-chart','Next-year supply growth','A rolling year from each sampled height; undefined at zero supply.',supplyRows,[{key:'growth',label:'Annual supply growth'}],{unit:'%'});
  const caps=c.comparisonCapsCoins.map(Number);if(!caps.includes(s.customCap))caps.push(s.customCap);
  const compareRows=supplyRows.map(row=>({...row,...Object.fromEntries(caps.map(coins=>[`cap${coins}`,engine.coin(engine.supply(row.h,BigInt(coins)*engine.A))]))}));
  chart('compare-chart','Scheduled supply with hypothetical ceilings','Identical early issuance; subsidies stop at the selected ceiling.',compareRows,[{key:'official',label:'Official Atho',color:colors[0]},...caps.map((coins,i)=>({key:`cap${coins}`,label:`${compact(coins)} cap`,color:colors[(i+1)%colors.length],dash:true}))],{unit:'ATHO'});
  $('comparison-table').innerHTML=table(['Supply basis','Supply at start · ATHO','USD / ATHO','First cap height','Age at cap · years','Next-year growth'],[['Official Atho',num(engine.coin(engine.supply(m.h0)),8),usd(engine.coin(engine.supply(m.h0))?m.m0/engine.coin(engine.supply(m.h0)):null),'No hard cap','No hard cap',pct(engine.supply(m.h0)?Number(engine.supply(m.h0+engine.blocks(1,s))-engine.supply(m.h0))/Number(engine.supply(m.h0)):null)],...caps.map(coins=>{const ca=BigInt(coins)*engine.A,a=s.compare==='issued'?ca:engine.supply(m.h0,ca),b=s.compare==='issued'?ca:engine.supply(m.h0+engine.blocks(1,s),ca),height=engine.capHeight(ca);return [`${compact(coins)} · ${s.compare==='issued'?'fully issued denominator':'same-age schedule'}`,num(engine.coin(a),8),usd(a?m.m0/engine.coin(a):null),num(Number(height),0),num(engine.age(height,s),4),pct(a?Number(b-a)/Number(a):null)];})],`Equal starting market cap: ${usd(m.m0)}. Fully issued denominators are not circulating supplies.`);
  $('holding-metrics').innerHTML=metric('Unchanged coin quantity',m.q===null?'Not defined':`${num(m.q,8)} ATHO`,'Issuance does not remove coins from a holding')+metric('Ending nominal value',usd(m.value),`Initial value ${usd(m.v0)} · ${s.years} years`)+metric('Ending purchasing power',usd(m.real),`${num(s.inflation)}% constant annual fiat inflation`)+metric('Ownership dilution',pct(m.dilution),`Real endpoint break-even CAGR: ${pct(m.realBe)}`);
  const trajectory=engine.trajectories(m),forward=trajectory.map(r=>({...r,x:r.t}));
  chart('holdings-chart','Holding value over the selected horizon','Selected growth, zero growth, flat price and inflation-adjusted value.',forward,[{key:'value',label:'Selected nominal'},{key:'flatValue',label:'Flat market cap',dash:true},{key:'flatPriceValue',label:'Flat unit price',dash:true},{key:'real',label:'Real purchasing power'}],{unit:'USD',xLabel:'Years from start'});
  chart('price-chart','Implied unit price','Derived from one shared market-cap and supply scenario.',forward,[{key:'price',label:'Selected price'},{key:'flatCapPrice',label:'Flat market cap',dash:true},{key:'flatPrice',label:'Flat unit price',dash:true}],{unit:'USD / ATHO',xLabel:'Years from start'});
  const beRows=forward.map(r=>{const next=engine.supply(r.h+engine.blocks(1,s),cap),ratio=r.atoms?Number(next)/Number(r.atoms):null;return {...r,next:ratio?(ratio-1)*100:null,endpoint:r.t&&m.a?Math.expm1(Math.log(Number(r.atoms)/Number(m.a))/r.t)*100:null};});
  chart('breakeven-chart','Required cap growth','Next-year threshold and constant-CAGR endpoint threshold are different quantities.',beRows,[{key:'next',label:'Next-year threshold'},{key:'endpoint',label:'Endpoint CAGR',dash:true}],{unit:'%',xLabel:'Years from start'});
  $('mining-metrics').innerHTML=metric('Annual fees · snapshot',usd(m.feeRevenue),`${num(m.feesPerBlock,8)} ATHO fees/block`)+metric('Annual subsidy + fees',usd(m.totalRevenue),'Network-wide revenue at starting price, before costs')+metric('Cap gain to offset next-year issuance',usd(m.requiredGain),`${pct(m.annualGrowth)} · ${usd(m.requiredGain===null?null:m.requiredGain/365)} per illustrative day`)+metric('Growth surplus / shortfall',usd(m.gap),'Selected annual cap growth minus constant-price issuance value')+metric('Miner annual net · optional',usd(m.minerNet),`${s.share}% share; electricity, pool fee and other costs deducted`)+metric('Annual ownership dilution',pct(m.annualDilution),`Supply growth is ${pct(m.annualGrowth)}; these percentages differ`);
  const budgetRows=Array.from({length:61},(_,j)=>{const market=10**(3+j*9/60),budget=m.s0?market*m.annual/m.s0:null;return{x:market,subsidy:budget,required:budget,growth:market*s.growth/100};});
  chart('budget-chart','Annual subsidy value vs market cap','Subsidy value and required cap gain overlap exactly at constant starting price.',budgetRows,[{key:'subsidy',label:'Subsidy value'},{key:'required',label:'Required cap gain',dash:true},{key:'growth',label:'Selected cap growth'}],{unit:'USD / year',xLabel:'Hypothetical market cap · USD · log scale',logX:true});
  chart('revenue-chart','Cumulative mining revenue','Midpoint-priced intervals; total is subsidy plus assumed fees. Selected policy applies.',forward,[{key:'subsidy',label:'Subsidies'},{key:'fees',label:'Fees'},{key:'total',label:'Total'}],{unit:'USD',xLabel:'Years from start'});
  const feeUSD=m.p0===null?null:m.fee.coin*m.p0;
  $('fee-metrics').innerHTML=metric('Modeled fee',`${num(m.fee.atoms,0)} atoms`,`${num(m.fee.coin,8)} ATHO · ${m.fee.official?'verified policy floor applied':'illustrative or user-supplied fee'}`)+metric('Fee at starting price',usd(feeUSD),`Fee / payment: ${s.payment?pct(m.fee.coin/s.payment):'not defined at zero payment'}`)+metric('Recurring annual fees',`${num(m.fee.coin*s.daily*365,8)} ATHO`,`${usd(feeUSD===null?null:feeUSD*s.daily*365)} · ${num(s.daily)} payments/day`)+metric('Fee-only equivalent demand',m.feeEquivalent===null?'Not defined':`${num(m.feeEquivalent)} TPS`,'Sustained demand for fees to equal the next-block subsidy')+metric('Requested / feasible demand',`${num(s.tps)} / ${num(m.actualTps)} TPS`,'Feasible demand is limited by the explicitly modeled resources')+metric('Fee share of block revenue',pct(m.feeShare),'Assumed fees ÷ (next subsidy + assumed fees)');
  const cp=m.capacity;let warnings=[];
  if(s.tps>cp.tps)warnings.push('Requested TPS exceeds modeled capacity; the TPS-driven revenue calculation uses the lower feasible value.');
  if(s.vbytes>s.raw||s.vbytes<Math.ceil(s.raw/4))warnings.push('Entered raw/vbyte sizes are inconsistent with the weight rule; capacity is illustrative until corrected.');
  if(s.feeMode==='hash'&&(s.hashGroups===0||s.latticeGroups>0))warnings.push('Hash-only fee mode needs measured Hash-only signer groups; adjust the capacity controls.');
  if(cp.work===0)warnings.push('No signer work entered: the work limit is not modeled.');
  $('capacity-note').textContent=`Conditional packing bound: ${num(cp.tps)} TPS · ${num(cp.perBlock,0)} transactions/block. Limits after overhead: vbytes ${num(cp.bySize,0)}, raw ${num(cp.byRaw,0)}, weight ${num(cp.byWeight,0)}, signature work ${Number.isFinite(cp.byWork)?num(cp.byWork,0):'not modeled'} transactions/block. ASWB budget ${num(cp.budget,0)} work units; each modeled tx ${cp.work} units. This is not measured throughput or proof that a block is valid. ${warnings.join(' ')}`;
  const feeRows=Array.from({length:101},(_,j)=>{const tps=j*Math.max(150,s.tps)/100;return{x:tps,fees:tps*c.blockSeconds*m.fee.coin,tail:m.nextReward};});
  chart('fee-chart','Fee demand vs subsidy','Requested demand is shown, not silently clipped to capacity.',feeRows,[{key:'fees',label:'Fees / block'},{key:'tail',label:'Next-block subsidy',dash:true}],{unit:'ATHO / block',xLabel:'Transactions / second'});
  $('source-version').innerHTML=`Configuration <strong>${escape(c.version)}</strong> · Fee policy ${escape(c.fee.version)} · Resource rules ${escape(c.capacity.version)}. Verified against <a href="https://github.com/Atho-Labs/Atho-Alpha/tree/${c.sourceCommit}/crates/atho-core">source commit ${c.sourceCommit.slice(0,7)}</a>. The simulator is not consensus software.`;
  renderSaved();document.dispatchEvent(new CustomEvent('simulator-rendered'));
}
function renderSaved(){ $('saved-scenarios').innerHTML=saved.map((entry,i)=>`<div class="saved-row">Scenario ${i+1}: ${entry.state.years} years · ${entry.state.growth}% growth · ${usd(entry.value)} nominal · ${pct(entry.dilution)} dilution <button data-load="${i}">Load</button><button data-remove="${i}">Remove</button></div>`).join(''); }
async function init(){
  const response=await fetch('./assets/files/monetary-config.json');if(!response.ok)throw Error('Could not load monetary configuration');engine=createEngine(await response.json());
  try{state=decodeScenario(location.search);model=engine.scenario(state);}catch(error){state={...defaults};model=engine.scenario(state);$('scenario-error').textContent=`Shared scenario not loaded: ${error.message}. Defaults are shown.`;}
  makeControls();syncControls();if(matchMedia('(max-width:800px)').matches)$('scenario-drawer').open=false;
  let resizeTimer;window.addEventListener('resize',()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(schedule,120);});
  $('reset-scenario').addEventListener('click',()=>{setScenario(defaults);history.replaceState(null,'',location.pathname);announce('Default scenario restored.');});
  $('share-scenario').addEventListener('click',async()=>{const url=`${location.origin}${location.pathname}?${encodeScenario(state)}${location.hash}`;history.replaceState(null,'',url);try{await navigator.clipboard.writeText(url);announce('Scenario link copied.');}catch{announce('Scenario saved in the address bar. Copy the URL to share.');}});
  $('save-scenario').addEventListener('click',()=>{if(saved.length===3){announce('Remove a saved comparison first (maximum three).');return;}saved.push({state:{...state},value:model.value,dilution:model.dilution});renderSaved();announce('Comparison saved for this session.');});
  $('saved-scenarios').addEventListener('click',e=>{if(e.target.dataset.load!==undefined)setScenario(saved[Number(e.target.dataset.load)].state);if(e.target.dataset.remove!==undefined){saved.splice(Number(e.target.dataset.remove),1);renderSaved();}});
  document.querySelectorAll('[data-preset]').forEach(b=>b.addEventListener('click',()=>{
    const kind=b.dataset.preset,next={...state,path:'growth'};
    if(kind==='flat')next.growth=0;if(kind==='modest')next.growth=.5;if(kind==='decline')next.growth=-2;
    if(kind==='nominal'){if(model.be===null)return announce('Choose a positive duration and a nonzero starting supply.');next.growth=model.be*100;}
    if(kind==='real'){const base=engine.scenario({...state,inflation:2});if(base.realBe===null)return announce('Choose a positive duration and nonzero supply.');next.inflation=2;next.growth=base.realBe*100;}
    if(kind==='price')next.path='flat';if(kind==='early'){next.start=Number(engine.blocks(1,next));next.years=5;next.cap=0;}
    if(kind==='long'){next.view=100;next.years=100;}
    if(kind==='feeonly'){next.cap=21000000;next.start=Number(engine.capHeight(21000000n*engine.A));}
    setScenario(next);announce(`Preset applied: ${b.textContent}.`);
  }));
  document.addEventListener('click',e=>{const link=e.target.closest('[data-assumptions]');if(link){$('scenario-drawer').open=true;const target=link.getAttribute('href');requestAnimationFrame(()=>{const field=target?.startsWith('#field-')?$(target.slice(1)):$('field-years');for(let parent=field?.parentElement;parent;parent=parent.parentElement)if(parent.tagName==='DETAILS')parent.open=true;field?.focus();});}});
  document.querySelectorAll('.lab-extra-charts').forEach(detail=>detail.addEventListener('toggle',()=>{if(detail.open)schedule();}));
  render();document.documentElement.dataset.simulatorReady='true';
}
init().catch(error=>{$('scenario-error').textContent=`Simulator unavailable: ${error.message}. Please use the monetary policy documentation below.`;});
