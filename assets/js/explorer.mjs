import { explorerConfig as config } from "./explorer-config.mjs?v=20261219";
import { blockAge, layoutTreemap } from "./explorer-layout.mjs?v=20261219";

const escape = (value) => String(value ?? "—").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const number = value => value != null && Number.isFinite(Number(value)) ? new Intl.NumberFormat("en-US", {maximumFractionDigits:2}).format(Number(value)) : "—";
const short = (value, size = 12) => typeof value === "string" && value.length > size * 2 ? `${value.slice(0,size)}…${value.slice(-8)}` : value ?? "—";
const route = (view, id, extra = {}) => `?${new URLSearchParams({view, ...(config.network!=="testnet"?{network:config.network}:{}), ...(id !== undefined ? {id} : {}), ...extra})}`;
const link = (view, id, label = short(id), extra = {}) => `<span class="ex-identifier"><a href="${escape(route(view,id,extra))}" title="${escape(id)}">${escape(label)}</a>${typeof id==='string'&&(/^[0-9a-fA-F]{96}$/.test(id)||/^[ATRP].{52}$/.test(id))?copy(id):""}</span>`;
const bytes = value => value == null ? "—" : Number(value) >= 1e6 ? `${number(Number(value)/1e6)} MB` : Number(value) >= 1000 ? `${number(Number(value)/1000)} kB` : `${number(value)} B`;
export function atoms(value) {
  try {
    if (value == null || (typeof value === "number" && !Number.isSafeInteger(value))) return "—";
    let amount = BigInt(value), negative = amount < 0n;
    if (negative) amount = -amount;
    return `${negative ? "−" : ""}${(amount / 100000000n).toLocaleString("en-US")}.${(amount % 100000000n).toString().padStart(8,"0")}`;
  } catch { return "—"; }
}
const badge = (value = "unknown") => `<span class="ex-badge ${escape(["coinbase","lattice","hash","mixed","pending","confirmed"].includes(value) ? value : "")}">${escape({coinbase:"Mining reward",lattice:"Lattice",hash:"Hash",mixed:"Mixed",pending:"Pending",confirmed:"Confirmed"}[value] || value)}</span>`;
const age = blockAge;
const time = timestamp => timestamp != null && Number.isFinite(Number(timestamp)) ? `<span title="${escape(new Date(Number(timestamp)*1000).toISOString())}">${escape(new Date(Number(timestamp)*1000).toLocaleString())}</span>` : "—";
const copy = value => value ? `<button type="button" class="ex-copy" data-copy="${escape(value)}" title="Copy to clipboard" aria-label="Copy ${escape(short(value,8))}"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/></svg></button>` : "";
const empty = (title, detail = "") => `<div class="ex-empty"><strong>${escape(title)}</strong>${escape(detail)}</div>`;
const panel = (title, content, action = "", note = "") => `<section class="ex-panel"><div class="ex-panel-head"><div><h2>${escape(title)}</h2>${note ? `<p>${escape(note)}</p>` : ""}</div>${action}</div>${content}</section>`;
const table = (headers, rows, label = "Explorer data", keys=[]) => rows.length ? `<div class="ex-scroll" tabindex="0" role="region" aria-label="${escape(label)}"><table class="ex-table"><thead><tr>${headers.map(header=>`<th scope="col">${escape(header)}</th>`).join("")}</tr></thead><tbody>${rows.map((row,index)=>`<tr${keys[index]?` data-row-key="${escape(keys[index])}"`:""}>${row.map(cell=>`<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody></table></div>` : empty("No records in this range", "Try a different period, or wait for new transactions.");
const metric = (label, value, note = "") => `<div class="ex-metric"><span class="ex-metric-label">${escape(label)}</span><strong>${escape(value)}</strong><small>${escape(note)}</small></div>`;
const metrics = values => `<div class="ex-metrics">${values.map(value=>metric(...value)).join("")}</div>`;
const details = rows => `<dl class="ex-details">${rows.map(([label,value,wide])=>`<div${wide ? ' class="wide"':""}><dt>${escape(label)}</dt><dd>${value}</dd></div>`).join("")}</dl>`;
const pager = (view, page, more, id) => `<div class="ex-pagination"><a ${page < 1 ? 'class="is-disabled" aria-disabled="true"' : ""} href="${escape(route(view,id,{...(view==='blocks'?{days:selectedDays()}:{}),page:Math.max(0,page-1)}))}">Previous</a><span>Page ${page+1}</span><a ${more ? "" : 'class="is-disabled" aria-disabled="true"'} href="${escape(route(view,id,{...(view==='blocks'?{days:selectedDays()}:{}),page:page+1}))}">Next</a></div>`;
const cache = new Map();
let generation = 0, current = null, dashboard = null, toastTimer, loading = false,lastSuccessAt=0;

export async function api(path, ttl = 3000) {
  if(!config.available) throw new Error("No mainnet explorer backend is configured.");
  if (!path.startsWith("/") || path.includes("://")) throw new Error("Invalid explorer request.");
  const cached = cache.get(path);
  if (cached && Date.now() - cached.at < ttl) return cached.promise;
  const promise = (async () => {
    for(let attempt=0;attempt<2;attempt++){
    const controller = new AbortController();
    const timer = setTimeout(()=>controller.abort(), 10000);
    try {
      const response = await fetch(`${config.apiBase}/api/v1${path}`, {signal:controller.signal, credentials:"omit", headers:{Accept:"application/json"}});
      const reader=response.body.getReader(),decoder=new TextDecoder(),chunks=[];
      let received=0;
      for(;;){
        const {done,value}=await reader.read();if(done)break;
        received+=value.byteLength;
        if(received>4*1024*1024){await reader.cancel();throw Object.assign(new Error('This response exceeds the explorer limit. Use a smaller page.'),{code:'response_too_large'});}
        chunks.push(decoder.decode(value,{stream:true}));
      }
      const text=chunks.join('')+decoder.decode();
      let payload;
      try{payload=JSON.parse(text);}catch{throw Object.assign(new Error('The explorer returned an invalid response. Please try again.'),{retryable:response.status>=500});}
      if (!response.ok || !payload.success) {
        const code = payload.error?.code || payload.error;
        throw Object.assign(new Error(({not_found:"No matching record was found on testnet.",wrong_network:"This address belongs to a different network.",invalid_address_or_uri:"This address is not valid.",transaction_not_canonical:"This transaction is no longer in the active chain.",history_unavailable:"This historical data is not available from the node.",response_too_large:"This response exceeds the explorer limit. Use a smaller page.",rate_limited:"Too many requests. Please try again in a moment.",node_busy:"The network data service is busy. Please try again shortly.",incompatible_node_network:"The node is running a different network. Data has not been displayed."})[code] || "Network data is temporarily unavailable. Please try again."),{code,retryable:[502,503,504].includes(response.status)&&code!=='incompatible_node_network'});
      }
      if (payload.network_id !== config.networkId || payload.genesis_hash !== config.genesisHash) throw new Error("The node identity does not match Atho testnet. Data has not been displayed.");
      const entry=cache.get(path);
      if(entry?.promise===promise)entry.bytes=received;
      while([...cache.values()].reduce((sum,item)=>sum+(item.bytes||0),0)>8*1024*1024)cache.delete(cache.keys().next().value);
      return payload.data;
    } catch(error){
      if(attempt===0&&(error.retryable||error.name==='AbortError'||error.name==='TypeError')){await new Promise(resolve=>setTimeout(resolve,250+Math.random()*250));continue;}
      if(error.name==='AbortError')throw Object.assign(new Error('The lookup took too long. Please try again.'),{code:'lookup_timeout'});
      throw error;
    } finally { clearTimeout(timer); }
    }
  })();
  cache.set(path,{at:Date.now(),promise});
  if (cache.size > 150) cache.delete(cache.keys().next().value);
  try { return await promise; } catch(error) { if(cache.get(path)?.promise===promise)cache.delete(path); throw error; }
}

const plotNumber=value=>new Intl.NumberFormat('en-US',{maximumSignificantDigits:6}).format(value);
export function chart(points, field, label, unit = "", color = "#4b9eff", options={}) {
  const timed=points.map(p=>({...p,x:p.timestamp??Date.parse(`${p.day}T00:00:00Z`)/1000,y:p[field]==null?null:Number(p[field])})).filter(p=>Number.isFinite(p.x)).sort((a,b)=>a.x-b.x);
  const valid=timed.filter(p=>Number.isFinite(p.x)&&p.y!=null&&Number.isFinite(p.y));
  if(!valid.length)return `<div class="ex-chart-empty">No observations for ${escape(label.toLowerCase())} in this period.</div>`;
  const start=options.start??Math.min(...timed.map(p=>p.x)),end=options.end??Math.max(...timed.map(p=>p.x)),max=Math.max(...valid.map(p=>p.y)),scale=max||1;
  const observed=valid.filter(p=>p.x>=start&&p.x<=end),average=observed.length?observed.reduce((sum,p)=>sum+p.y/observed.length,0):null,kind=timed.some(p=>p.end>p.x)?'bin':'observation';
  const x=p=>12+(p.x-start)/Math.max(1,end-start)*576,y=p=>158-p.y/scale*142;
  let pen=false,path='';
  for(const p of timed){if(p.y==null||!Number.isFinite(p.y)){pen=false;continue;}path+=`${pen?'L':'M'}${x(p).toFixed(2)},${y(p).toFixed(2)} `;pen=true;}
  const date=stamp=>new Date(stamp*1000).toLocaleString(undefined,{month:'short',day:'numeric',...(end-start<=86400?{hour:'2-digit',minute:'2-digit'}:{}),timeZone:'UTC'});
  const dots=valid.map(p=>{const dot=`<circle cx="${x(p)}" cy="${y(p)}" r="4" fill="${color}" class="ex-chart-point"><title>${escape(new Date(p.x*1000).toISOString())}: ${escape(plotNumber(p.y))} ${escape(unit)}</title></circle>`;return options.clickable&&p.end>p.timestamp?`<a href="${escape(route('transactions',undefined,{since:p.timestamp,until:p.end}))}" aria-label="View transactions from ${escape(new Date(p.x*1000).toISOString())}">${dot}</a>`:dot;}).join('');
  const model={points:timed.map(p=>({timestamp:p.x,end:p.end,value:p.y})),start,end,label,unit,color,clickable:!!options.clickable,average,kind};
  return `<div class="ex-chart" data-chart="${escape(JSON.stringify(model))}"><div class="ex-plot"><div class="ex-y-axis"><span>${escape(plotNumber(max))}</span><span>${escape(plotNumber(max/2))}</span><span>0</span></div><svg viewBox="0 0 600 180" preserveAspectRatio="none" role="img" aria-label="${escape(label)}"><title>${escape(label)} · UTC time scale · ${escape(unit)}</title>${[16,87,158].map(yy=>`<line x1="12" x2="588" y1="${yy}" y2="${yy}" stroke="#263348" stroke-dasharray="3 5"/>`).join('')}<path data-chart-line d="${path}" fill="none" stroke="${color}" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round"/>${dots}</svg></div><div class="ex-time-axis"><span>${escape(date(start))}</span><span>${escape(date((start+end)/2))} · UTC</span><span>${escape(date(end))}</span></div><div class="ex-chart-labels"><span>Peak ${escape(plotNumber(max))} ${escape(unit)}</span><span>${valid.length} observations${options.clickable?' · select a point to inspect':''}</span></div></div>`;
}

function blockRows(blocks) {
  return table(["Height","Block hash","Transactions","Size","Fees · ATHO","Time"], blocks.map(block=>[
    link("block",block.height,number(block.height)), `<span class="ex-mono">${link("block",block.hash,short(block.hash))}</span>`,
    number(block.transaction_count),bytes(block.size_bytes),atoms(block.fees_total_atoms),`<span title="${escape(new Date(block.timestamp*1000).toLocaleString())}">${age(block.timestamp)}</span>`
  ]),"Blocks");
}

function txRows(transactions,absolute=false) {
  return table(["Transaction","Profile","Output value · ATHO","Fee · ATHO","Size","Time"], transactions.map(tx=>[
    `<span class="ex-mono">${link("tx",tx.txid,short(tx.txid))}</span>`,badge(tx.profile || (tx.is_coinbase ? "coinbase":"pending")),
    atoms(tx.value_atoms), atoms(tx.fee_atoms), bytes(tx.vsize_bytes),absolute?time(tx.timestamp||tx.received_at):age(tx.timestamp || tx.received_at)
  ]),"Transactions",transactions.map(tx=>tx.txid));
}

const feeBands=[{max:1,label:'≤1',color:'#237e75'},{max:2,label:'>1–2',color:'#2769a8'},{max:5,label:'>2–5',color:'#7359a7'},{max:10,label:'>5–10',color:'#9b722f'},{max:Infinity,label:'>10',color:'#a45262'}];
const feeBand=rate=>Number.isFinite(Number(rate))&&rate!=null?feeBands.find(band=>Number(rate)<=band.max):{color:'#536174'};
let mempoolScale='fit';
function mempoolMap(pool,stats={}) {
  const txs=pool.transactions||[],budget=Number(stats.active_block_limit_vbytes)||1000000,rectangles=layoutTreemap(txs,mempoolScale==='block'?budget:0,pool.mempool_vsize_bytes),rates=txs.map(t=>Number(t.feerate_atoms_per_vbyte)).filter(Number.isFinite).sort((a,b)=>a-b);
  const isEmpty=Number(pool.transaction_count)===0;
  const idleMap=isEmpty?`<div class="ex-map-empty ex-map-idle"><div class="ex-idle-mark" aria-hidden="true"><svg viewBox="0 0 96 96"><circle cx="48" cy="48" r="40"/><path d="M25 52h14l5 7h8l5-7h14v17H25z"/><path class="ex-idle-check" d="m36 35 8 8 17-18"/></svg></div><span class="ex-idle-eyebrow">NOTHING WAITING</span><strong>Mempool is clear</strong><span>No pending network transactions observed.</span><div class="ex-idle-status">0 pending <span>·</span> Auto-updating</div><small>New transactions will appear here automatically.</small></div>`:`<div class="ex-map-empty"><strong>Transaction map unavailable</strong><span>${number(pool.transaction_count)} pending network transactions reported. Their tile data is not available yet.</span></div>`;
  const median=rates.length?(rates[Math.floor((rates.length-1)/2)]+rates[Math.ceil((rates.length-1)/2)])/2:null;
  const ratio=Number(pool.mempool_vsize_bytes||0)/budget;
  const map=txs.length?rectangles.map(({tx,x,y,w,h,weight})=>tx.kind?`<div class="ex-map-reserve ${tx.kind}" style="left:${x}%;top:${y}%;width:${w}%;height:${h}%" title="${tx.kind==='capacity'?'Unused virtual-byte budget':'Other pending transactions'}: ${escape(bytes(weight))}">${w*h>1000?`<span>${tx.kind==='capacity'?'Unused vbyte budget':'Other pending'}<small>${escape(bytes(weight))}</small></span>`:""}</div>`:`<a class="ex-map-tile" href="${escape(route("tx",tx.txid))}" style="left:${x}%;top:${y}%;width:${w}%;height:${h}%;--fee-color:${feeBand(tx.feerate_atoms_per_vbyte).color}" title="${escape(tx.txid)} · ${escape(bytes(tx.vsize_bytes))} · ${escape(number(tx.feerate_atoms_per_vbyte))} atoms/vB" aria-label="Transaction ${escape(tx.txid)}, ${escape(bytes(tx.vsize_bytes))}, ${escape(number(tx.feerate_atoms_per_vbyte))} atoms per virtual byte">${w*h>160?`<span>${escape(number(tx.feerate_atoms_per_vbyte))}<small>atoms/vB</small>${w*h>1500?`<small>${escape(bytes(tx.vsize_bytes))} · ${escape(short(tx.txid,6))}</small>`:''}</span>`:""}</a>`).join(""):idleMap;
  const sizes=txs.map(tx=>Number(tx.vsize_bytes)).filter(value=>Number.isFinite(value)&&value>0),received=txs.map(tx=>Number(tx.received_at)).filter(value=>Number.isFinite(value)&&value>0),free=Math.max(0,budget-Number(pool.mempool_vsize_bytes||0));
  const legend=`<div class="ex-fee-legend"><strong>Fee rate · atoms/vB</strong><div>${feeBands.map(band=>`<span><i style="background:${band.color}"></i>${band.label}</span>`).join('')}${mempoolScale==='block'?'<span><i class="ex-unused-key"></i>Unused budget</span>':''}${txs.length<Number(pool.transaction_count)?'<span><i class="ex-other-key"></i>Other pending</span>':''}</div><small>Colors show fee bands, not confirmation guarantees.</small></div>`;
  const controls=`<div class="ex-map-toolbar"><span>Transaction map</span><div role="group" aria-label="Mempool map scale">${[['fit','Fit activity'],['block','Block scale']].map(([mode,label])=>`<button type="button" data-map-scale="${mode}" aria-pressed="${mempoolScale===mode}">${label}</button>`).join('')}</div></div>`;
  const caption=mempoolScale==='fit'?'Fitted to pending activity · Tile area = share of pending vbytes, not block fullness.':'Block scale · Tile area = vbytes; dark space = unused block vbyte budget.';
  const summary=details([["Unconfirmed",number(pool.transaction_count)],["Pending fees",`${atoms(pool.total_fee_atoms)} ATHO`],["Virtual size",bytes(pool.mempool_vsize_bytes)],["Raw size",bytes(pool.mempool_size_bytes)],["Median shown fee rate",median==null?"—":`${number(median)} atoms/vB`],["Shown fee range",rates.length?`${number(rates[0])} – ${number(rates.at(-1))} atoms/vB`:"—"]]);
  const extra=details([["Unused virtual budget",bytes(free)],["Largest shown transaction",sizes.length?bytes(Math.max(...sizes)):"—"],["Oldest shown arrival",received.length?age(Math.min(...received)):"—"],["Replacement policy",pool.replacement_policy==='disabled_first_seen'?'First-seen · replacement disabled':escape(pool.replacement_policy||'Not reported')]]);
  return `<div class="ex-mempool-dashboard"><div class="ex-pool-summary"><div class="ex-pool-intro"><h3>Pending network activity</h3><p>${isEmpty?'No pending network transactions observed. This view updates automatically.':'Pending network transactions. Select a colored tile to inspect it.'}</p></div>${summary}<div class="ex-pool-capacity"><div><span>Pending vbytes / ${escape(bytes(budget))} block budget</span><strong>${number(ratio*100)}%</strong></div><progress max="100" value="${Math.min(100,ratio*100)}"></progress></div><div class="ex-pool-extra">${extra}</div><p class="ex-note">Arrival time is when the explorer first observed a network transaction. The map compares vbytes; raw-byte and signature-work limits also apply. Sample statistics describe only the transactions shown.</p></div><div>${controls}<div class="ex-transaction-map" data-map-mode="${mempoolScale}">${map}</div>${legend}<p class="ex-map-caption">${caption}<br>${number(txs.length)} of ${number(pool.transaction_count)} pending transactions shown${txs.length<pool.transaction_count?" · other pending vbytes grouped":""}.</p></div></div>`;
}

function networkMetrics(data) {
  const {status:s,stats:n,mempool:m} = data;
  return metrics([["Block height",number(s.height),`${number(n.total_transactions)} total transactions`],
    ["Mempool",number(m.transaction_count),`${bytes(m.mempool_vsize_bytes)} virtual size`],
    ["Estimated hashrate",n.estimated_hashrate || "—","Observed network work"],
    ["Difficulty",n.difficulty_display || number(n.difficulty),"Per-block retarget"],
    ["Circulating supply",`${number(Number(n.circulating_supply_atoms)/1e8)} ATHO`,"15.875M soft-cap milestone, then tail"],
    ["Block interval",`${number(n.average_block_time_seconds)}s`,`${n.target_block_time_seconds || 35}s target`]]);
}

function adoption(data) {
  const p = data.profiles || {}, total = (p.lattice||0)+(p.hash||0)+(p.mixed||0), percent = value => total ? (value||0)/total*100 : 0;
  return `<div class="ex-segment" role="img" aria-label="${escape(number(total))} indexed non-coinbase transactions"><i style="width:${percent(p.lattice)}%"></i><i class="hash" style="width:${percent(p.hash)}%"></i><i class="mixed" style="width:${percent(p.mixed)}%"></i></div><div class="ex-legend"><span><i></i>Lattice ${number(p.lattice||0)}</span><span><i class="hash"></i>Hash ${number(p.hash||0)}</span><span><i class="mixed"></i>Mixed ${number(p.mixed||0)}</span></div><p class="ex-note">Profiles are classified from spent inputs, not destinations. Mining rewards have no spending signature and are excluded. Indexed through block ${number(data.height)}.</p>`;
}

async function renderOverview(data) {
  const blockTrack = `<div class="ex-block-track">${data.blocks.map(block=>`<a class="ex-block-tile" style="--block-fill:${Math.min(100,100*block.vsize_bytes/(data.stats.active_block_limit_vbytes||1000000))}%" href="${escape(route("block",block.height))}" title="Mined ${escape(new Date(block.timestamp*1000).toLocaleString())}"><span class="ex-block-age">${age(block.timestamp)}</span><strong>#${number(block.height)}</strong><span>${bytes(block.vsize_bytes)} vsize</span><span>${number(block.transaction_count)} ${block.transaction_count===1?"transaction":"transactions"}</span><small>${atoms(block.fees_total_atoms)} ATHO fees</small></a>`).join("")}</div>`;
  return `<section class="ex-chain-section"><div class="ex-panel-head"><h2>Latest blocks</h2><div class="ex-timeline-controls"><button type="button" data-timeline-scroll="-1" aria-label="Scroll to newer blocks">Newer</button><button type="button" data-timeline-scroll="1" aria-label="Scroll to older blocks">Older</button><a href="?view=blocks">Block history</a></div></div>${blockTrack}<p class="ex-timeline-hint">Swipe or drag to explore · older blocks to the right</p></section>`+networkHealth(data)+networkMetrics(data)+milestonePanel(data)+
    panel("Mempool",mempoolMap(data.mempool,data.stats),'<a href="?view=mempool">Pending transactions</a>')+
    `<div class="ex-overview-flow">${panel("Transaction activity · 7 days",chart(data.activity.points,"transactions","Indexed transactions","tx",undefined,{start:data.activity.start,end:data.activity.end,clickable:true}),'<a href="?view=transactions">Browse history</a>',"Hourly UTC bins · select a point to inspect")}${panel("Signature profiles",adoption(data.analytics),'<a href="/docs#cryptography">About profiles</a>')}</div>`+
    panel("Recent transactions",txRows(data.recent.items),'<a href="?view=transactions">Last 7 days →</a>',"Mining rewards and payments · output values include change");
}

function networkHealth(data){
  const s=data.status,a=data.analytics,peers=Number(s.peer_count),lag=Math.max(0,s.height-(a.height??s.height)),attention=!s.chain_synced||!s.safe_to_serve||lag>0||a.error||peers===0||s.pruning?.healthy===false;
  return `<section class="ex-health${attention?' is-attention':''}" aria-label="Network health summary" title="Observed through this explorer, not a network-wide availability guarantee"><strong>Network health</strong><span>${s.chain_synced&&s.safe_to_serve?'Chain synced':'Chain syncing'}</span><span>${a.error?'Index paused':lag?`Index ${number(lag)} blocks behind`:'Index current'}</span><span>${Number.isFinite(peers)?`${number(peers)} connected peers`:'Peers not reported'}</span><a href="?view=network">Details</a></section>`;
}
function milestonePanel(data){
  const height=Number(data.status.height),threshold=height>=1?10**Math.floor(Math.log10(height)):0;
  if(!threshold)return '';
  return `<section class="ex-milestone"><div><span>Network milestone · Testnet</span><strong>Block #${number(threshold)} reached</strong><small>Observed at height ${number(height)} · dated snapshot, not a live status card</small></div><button type="button" class="ex-control" data-share-milestone="${threshold}">Share milestone</button></section>`;
}

async function renderBlock(id,page,data) {
  if (!/^(?:[0-9]{1,12}|[0-9a-fA-F]{96})$/.test(id || "")) throw new Error("Enter a valid block height or 96-character block hash.");
  const type = /^[0-9]+$/.test(id) ? "height":"hash";
  const base = `/block/${type}/${id}`;
  const [block,txs] = await Promise.all([api(base+"/summary"),api(base+`/transactions?limit=25&offset=${page*25}`)]);
  const h = block.header || {}, confirmations = Math.max(0,data.status.height-block.height+1);
  return `<div class="ex-detail-title"><h2>Block #${number(block.height)}</h2>${badge(confirmations ? "confirmed":"pending")}</div>`+
    panel("Block details",details([["Block hash",`<span class="ex-hash">${escape(block.hash)}</span>${copy(block.hash)}`,true],["Confirmations",number(confirmations)], ["Time on your device",time(block.timestamp)],
      ["Transactions",number(block.transaction_count)],["Fees",`${atoms(block.fees_total_atoms)} ATHO`],["Raw size",bytes(block.size_bytes)],["Virtual size",bytes(block.vsize_bytes)],["Weight",`${number(block.weight_bytes)} WU`],["Version",escape(h.version)],
      ["Previous block",link("block",block.previous_block_hash,short(block.previous_block_hash)),true],["Merkle root",`<span class="ex-hash">${escape(h.merkle_root)}</span>`,true],["Witness root",`<span class="ex-hash">${escape(h.witness_root)}</span>`,true],["Difficulty target",`<span class="ex-hash">${escape(h.difficulty_target)}</span>`,true],["Nonce",escape(h.nonce)]])+`<div class="ex-actions">${block.height>0?`<a class="ex-control" href="${route("block",block.height-1)}">Previous block</a>`:""}${block.height<data.status.height?`<a class="ex-control" href="${route("block",block.height+1)}">Next block</a>`:""}<button class="ex-control" data-json="${escape(base+'/summary')}">View JSON</button></div>`)+
    panel("Transactions in this block",txRows(txs.transactions.map(tx=>({...tx,timestamp:block.timestamp})))+pager("block",page,txs.has_more,id));
}

async function renderTransaction(id,page,data) {
  if (!/^[0-9a-fA-F]{96}$/.test(id || "")) throw new Error("Enter a valid 96-character Atho transaction ID.");
  const [summary,status,inputs,outputs] = await Promise.all([api(`/tx/${id}/summary`),api(`/tx/${id}/status`),api(`/tx/${id}/inputs?limit=25&offset=${page*25}`),api(`/tx/${id}/outputs?limit=25&offset=${page*25}`)]);
  const tx = summary.transaction;
  const inputRows = inputs.items.map(input=>[number(input.index),input.previous_address?link("address",input.previous_address,short(input.previous_address,14)):"Not yet indexed",atoms(input.previous_value_atoms),`<span class="ex-mono">${link("tx",input.previous_txid,short(input.previous_txid))}</span>`,number(input.output_index)]);
  const outputRows = outputs.items.map(output=>[number(output.index),output.address_hint?link("address",output.address_hint,short(output.address_hint,18)):"Non-address output", atoms(output.value_atoms),escape(output.address_typo_check || "—")]);
  return `<div class="ex-detail-title"><h2>Transaction</h2>${badge(tx.is_coinbase?"coinbase":summary.source==="mempool"?"pending":"confirmed")}</div>`+
    panel("Payment details",details([["Transaction ID",`<span class="ex-hash">${escape(id)}</span>${copy(id)}`,true],["Witness transaction ID",`<span class="ex-hash">${escape(tx.wtxid)}</span>${copy(tx.wtxid)}`,true],
      ["Block",summary.height!=null?link("block",summary.height,`#${number(summary.height)}`):"Not yet confirmed"],["Confirmations",number(status.confirmations || 0)],["Fee",`${atoms(summary.fee_atoms)} ATHO`],["Fee rate",summary.fee_atoms!=null?`${number(Number(summary.fee_atoms)/tx.vsize_bytes)} atoms/vB`:"—"],["Raw size",bytes(tx.size_bytes)],["Virtual size",bytes(tx.vsize_bytes)],["Inputs",number(tx.input_count)],["Outputs",number(tx.output_count)]])+`<div class="ex-actions"><button class="ex-control" data-json="/tx/${escape(id)}/summary">View JSON</button>${summary.height!=null?`<button class="ex-control" data-json="/tx/${escape(id)}/proof">View inclusion proof</button>`:""}</div>`)+
    panel("Inputs",tx.is_coinbase?empty("Mining reward", "Newly issued coins; no previous outputs are spent."):table(["Input","From address","Value · ATHO","Previous transaction","Output index"],inputRows))+panel("Outputs",table(["Output","Recipient","Amount · ATHO","Address check"],outputRows)+pager("tx",page,inputs.has_more||outputs.has_more,id))+`<p class="ex-note">Output values include change and may include self-transfers; they are not a measure of economic payment volume. A mempool payment is not confirmed.</p>`;
}

async function renderAddress(id,page) {
  if (!/^[ATRP][2-9A-HJ-NP-Za-hjkmnp-z]{52}$/.test(id || "")) throw new Error("Enter a valid Atho address.");
  const [address,utxos] = await Promise.all([api(`/address/${encodeURIComponent(id)}?limit=25&offset=${page*25}&min_confirmations=1`),api(`/address/${encodeURIComponent(id)}/utxos?limit=25&offset=${page*25}&min_confirmations=1`)]);
  const activity = (address.transactions || []).map(tx=>[link("tx",tx.txid,short(tx.txid)),tx.height!=null?link("block",tx.height,number(tx.height)):"Pending",escape(tx.kind),`${atoms(tx.net_atoms)} ATHO`,tx.timestamp?age(tx.timestamp):"—"]);
  return `<div class="ex-detail-title"><h2>Address</h2></div>`+panel("Public address",details([["Address",`<span class="ex-hash">${escape(id)}</span>${copy(id)}`,true],["Address check",escape(address.typo_check)],["Confirmed balance",`${atoms(address.balance_atoms)} ATHO`],["Spendable",`${atoms(address.spendable_atoms)} ATHO`],["Immature mining rewards",`${atoms(address.immature_atoms)} ATHO`],["Transactions",number(address.tx_count)],["Unspent outputs",number(address.utxo_count)]])+`<div class="ex-actions"><button class="ex-control" data-json="/address/${escape(id)}">View JSON</button><button class="ex-control" data-copy="${escape(location.href)}">Copy page link</button></div>`)+
    panel("Transaction history",table(["Transaction","Block","Activity","Net amount","Time"],activity)+pager("address",page,(page+1)*25<Math.max(address.page?.total||0,utxos.page?.total||0),id))+
    panel("Unspent outputs",table(["Transaction","Output","Amount · ATHO","Confirmations"],(utxos.utxos || []).map(output=>[link("tx",output.txid,short(output.txid)),number(output.output_index??output.vout),atoms(output.value_atoms),number(output.confirmations)]))+pager("address",page,(page+1)*25<Math.max(address.page?.total||0,utxos.page?.total||0),id))+
    `<p class="ex-note">An address is not a person or wallet. Confirmed balances and immature rewards come from the node’s canonical index. Pending self-transfers can include change.</p>`;
}

const selectedDays=()=>[1,7,30].includes(Number(new URLSearchParams(location.search).get('days')))?Number(new URLSearchParams(location.search).get('days')):7;
const loadSeries=data=>selectedDays()===7?Promise.resolve(data.activity):api(`/explorer/series?days=${selectedDays()}`,30000);
const rangeControls=view=>`<div class="ex-range" aria-label="Chart period">${[1,7,30].map(days=>`<a class="ex-control ${days===selectedDays()?'is-selected':''}" href="${route(view,undefined,{days})}">${days===1?'24 hours':`${days} days`}</a>`).join('')}<span>UTC time scale · indexed chain data</span></div>`;
function seriesCharts(series,compact=false){
  const points=series.points.map(p=>({...p,fee_atho:Number(p.fee_atoms)/1e8,output_atho:Number(p.output_atoms)/1e8,reward_atho:Number(p.reward_atoms)/1e8,raw_kb:p.size_bytes/1000,virtual_kb:p.vsize_bytes/1000,work_mh:p.hashrate_hps==null?null:p.hashrate_hps/1e6}));
  const specs=compact?[['fee_atho','Block fees','ATHO','#a990ff'],['active_addresses','Active addresses','addresses','#20d2b3'],['difficulty','Mean difficulty','relative','#4b9eff'],['work_mh','Observed work rate','MH/s','#20d2b3']]:[
    ['transactions','Transactions','tx','#4b9eff'],['payments','Non-coinbase transactions','tx','#20d2b3'],['active_addresses','Active addresses','addresses','#20d2b3'],['fee_atho','Block fees','ATHO','#a990ff'],['difficulty','Mean difficulty','relative','#4b9eff'],['work_mh','Observed work rate','MH/s','#20d2b3'],['block_seconds','Observed block interval','seconds','#f2bb67'],['blocks','Blocks mined','blocks','#4b9eff'],['raw_kb','Raw block data','kB','#a990ff'],['virtual_kb','Virtual block data','kvB','#20d2b3'],['reward_atho','Mining payouts','ATHO','#f2bb67'],['output_atho','Total output value · includes change','ATHO','#a990ff']];
  return `<div class="ex-grid ex-stat-charts">${specs.map(([field,title,unit,color])=>panel(title,chart(points,field,title,unit,color,{start:series.start,end:series.end,clickable:field==='transactions'}))).join('')}</div><p class="ex-note ex-coverage">Indexed through #${number(series.index_height)} · ${number(series.step_seconds/3600)}-hour UTC bins; edge bins may be partial. Missing estimates are gaps, not zero. Active addresses include mining recipients. Work rate is an observation, not a network census.</p>`;
}
async function renderTransactions(page,data){
  const params=new URLSearchParams(location.search),query=new URLSearchParams({days:'7',limit:'25',offset:String(page*25)});
  for(const key of ['since','until'])if(/^\d{1,11}$/.test(params.get(key)||''))query.set(key,params.get(key));
  const result=await api(`/explorer/transactions?${query}`),filters={since:result.start,until:result.end};
  const pagination=`<div class="ex-pagination"><a ${page?'':'aria-disabled="true" class="is-disabled"'} href="${route('transactions',undefined,{...filters,page:Math.max(0,page-1)})}">Previous</a><span>Page ${page+1} · ${number(result.total)} transactions</span><a ${result.has_more?'':'aria-disabled="true" class="is-disabled"'} href="${route('transactions',undefined,{...filters,page:page+1})}">Next</a></div>`;
  return panel('Transaction activity · last 7 days',chart(data.activity.points,'transactions','Transactions','tx',undefined,{start:data.activity.start,end:data.activity.end,clickable:true}),'<a href="?view=transactions">Reset period</a>')+panel('Transaction history',txRows(result.items,true)+pagination,'',`${new Date(result.start*1000).toISOString()} — ${new Date(result.end*1000).toISOString()} · times below are local to your device`);
}
async function renderHolders(page){
  const result=await api(`/explorer/holders?limit=25&offset=${page*25}`),distribution=result.distribution,total=BigInt(distribution.total_balance_atoms),colors=['#2fa7ff','#25d1bb','#8d92fa','#5472c5','#344c73'];
  const percentage=value=>total?Number(BigInt(value)*1000000n/total)/10000:0;
  let offset=0;const slices=distribution.groups.map((g,i)=>{const start=offset;offset+=percentage(g.balance_atoms);return `${colors[i]} ${start}% ${offset}%`;});
  const donut=`<div class="ex-donut" style="background:conic-gradient(${total?slices.join(','):'#253044 0% 100%'})" role="img" aria-label="Distribution by address rank"><div><span>Funded addresses</span><strong>${number(distribution.total_addresses)}</strong></div></div><div class="ex-distribution">${distribution.groups.map((g,i)=>`<div><span><i style="background:${colors[i]}"></i>Rank ${escape(g.label)}</span><strong>${number(percentage(g.balance_atoms))}%</strong></div>`).join('')}</div>`;
  return `<div class="ex-holders-layout">${panel('Balance distribution',donut)}${panel('Top funded addresses',table(['Rank','Address','Balance · ATHO','Share','Profile'],result.items.map((row,index)=>[number(page*25+index+1),link('address',row.address,short(row.address,12)),atoms(row.balance_atoms),`<div class="ex-holder-share"><progress max="100" value="${percentage(row.balance_atoms)}"></progress><span>${number(percentage(row.balance_atoms))}%</span></div>`,badge(row.profile)]))+pager('holders',page,result.has_more),'',`Indexed through #${number(result.index_height)} · ranked by confirmed balance`)}</div><p class="ex-note ex-coverage">Percentages use all indexed address balances, including immature mining rewards. Addresses are not people or wallets. No market price is assumed.</p>`;
}
function policyStats(data) {
  const a=data.analytics,n=data.stats;
  return networkMetrics(data)+
    panel("Signature profile activity",adoption(a))+metrics([["Funded addresses",number(a.funded_addresses),"Addresses with confirmed unspent outputs"],["Unspent outputs",number(a.utxo_count),"Indexed canonical outputs"],["Current reward",`${atoms(n.current_block_reward_atoms)} ATHO`,"Subsidy, excluding fees"],["Protocol year",number(n.blocks_per_year),"Target-cadence blocks"],["Next reward era",number(n.blocks_until_next_era),"Blocks remaining"],["Node uptime",n.node_uptime||"—","This explorer’s full node"]])+
    panel("Block resource limits",details([["Active virtual-byte budget",`${number(n.active_block_limit_vbytes)} vB`],["Maximum virtual-byte budget",`${number(n.max_block_limit_vbytes)} vB`],["Raw block ceiling",bytes(n.max_block_raw_bytes)],["Active signature-work budget",number(n.active_signature_work_budget)],["Hard signature verification ceiling",number(n.max_signature_verification_units)],["Current epoch utilization",n.current_epoch_usage_bps!=null?`${number(n.current_epoch_usage_bps/100)}%`:"—"]]),"","Virtual size, raw bytes and signature work are separate limits; whichever binds first limits a block’s capacity.")+
    panel("Daily ledger activity",table(["Date · UTC","Blocks","Transactions","Fees · ATHO","Raw data"],a.days.slice().reverse().map(day=>[escape(day.day),number(day.blocks),number(day.transactions),atoms(day.fee_atoms),bytes(day.size_bytes)])),"",`History indexed through block ${number(a.height)}. Statistics follow this node, not a census of all users.`);
}

function renderMining(data) {
  const a=data.analytics,n=data.stats,total=a.miner_sample_blocks ?? a.miners.reduce((sum,miner)=>sum+miner.blocks,0);
  const intervals=a.recent_blocks.slice(1).map((block,index)=>({...block,seconds:Math.max(0,block.timestamp-a.recent_blocks[index].timestamp)}));
  return metrics([["Estimated hashrate",n.estimated_hashrate||"—","Derived from recent chain work"],["Difficulty",n.difficulty_display||number(n.difficulty),"Current target"],["Block target",`${n.target_block_time_seconds||35}s`,"Observed times vary"],["Subsidy",`${atoms(n.current_block_reward_atoms)} ATHO`,"Fees are additional"],["Average block time",`${number(n.average_block_time_seconds)}s`,"Recent node observation window"],["Sample",number(total),"Up to the last 1,008 indexed blocks"]])+
    `<div class="ex-grid">${panel("Observed block intervals",chart(intervals,"seconds","Time between indexed blocks","seconds"))}${panel("Block sizes",chart(a.recent_blocks,"vsize","Indexed virtual block sizes","vB"))}</div>`+
    panel("Reward-address distribution",table(["Reward address","Blocks","Share of sample","Rewards · ATHO"],a.miners.map(miner=>[miner.address?link("address",miner.address,short(miner.address,18)):"Non-address reward",number(miner.blocks),`${number(total?miner.blocks/total*100:0)}%`,atoms(miner.reward_atoms)])),"","Reward addresses are not verified pool identities. Address rotation can split one miner across multiple entries.");
}

async function renderNetwork(data) {
  const n=await api("/network/peers"),s=data.status;
  return metrics([["Connected peers",number(n.active_peers),"This node only"],["Inbound",number(n.inbound_peers),"Connections received"],["Outbound",number(n.outbound_peers),"Connections established"],["Known endpoints",number(n.known_nodes),"Not a count of active network nodes"],["Received",bytes(n.bytes_received),"Since node startup"],["Sent",bytes(n.bytes_sent),"Since node startup"]])+
    panel("Full-node status",details([["Network",escape(s.network_name)],["Software",escape(s.node_version)],["Validation",escape(s.chain_validation_status)],["Sync mode",escape(s.sync_mode)],["Verified height",number(s.height)],["Peer target height",number(s.sync_best_height)],["Archive health",s.pruning?.healthy?"Healthy":"Attention required"],["Explorer index",`${number(s.index?.height)} · ${s.index?.ready?"ready":"indexing"}`],["Genesis",`<span class="ex-hash">${escape(config.genesisHash)}</span>`,true],["Tip hash",`<span class="ex-hash">${escape(s.tip_hash)}</span>`,true]]))+panel("A public view, not a network census",`<p class="ex-note" style="padding-top:20px">Peer counts describe the explorer’s own connections. Private wallet and inbound peer IP addresses are not published. Administrative RPC remains local; this site cannot control the node or sign payments.</p>`);
}

function renderAPI() {
  const endpoints=[["/explorer/dashboard","Dashboard snapshot, node status, mempool and indexed analytics"],["/explorer/holders?limit=25&offset=0","Paged confirmed address balances"],["/blocks/latest?limit=10","Recent canonical blocks"],["/block/height/1/summary","Block header, sizes and fees"],["/block/height/1/transactions?limit=25","Paged block transactions"],["/tx/{txid}/summary","Transaction metadata"],["/tx/{txid}/inputs?limit=25","Paged inputs"],["/tx/{txid}/outputs?limit=25","Paged outputs and recipients"],["/tx/{txid}/status","Canonical confirmation status"],["/tx/{txid}/proof","Transaction inclusion proof"],["/address/{address}?limit=25","Confirmed address balance and history"],["/address/{address}/utxos?limit=25","Paged unspent outputs"],["/mempool?limit=25","Pending transactions and fees"],["/network/stats","Supply, difficulty, observed hashrate and policy"],["/network/peers","Aggregated connection health; no wallet IP addresses"]];
  return panel("Public read-only API",`<div class="ex-endpoint"><strong>Base URL</strong><p class="ex-hash">${escape(config.apiBase)}/api/v1${copy(config.apiBase+'/api/v1')}</p>GET requests only · no API key · paged responses · rate limited</div>${endpoints.map(([path,description])=>`<div class="ex-endpoint"><code>GET ${escape(path)}</code><br><span class="ex-muted">${escape(description)}</span></div>`).join("")}<p class="ex-note" style="padding-top:20px">Responses include the network and genesis identity. Clients must check them. This explorer reflects one node’s view; verify headers, proofs and current state for wallet decisions. Wallet, mining and administrative writes are not exposed.</p>`);
}

async function render(view,id,page,data) {
  if(view==="overview") return renderOverview(data);
  if(view==="blocks") {const [result,series]=await Promise.all([api(`/blocks/latest?limit=25&offset=${page*25}`),loadSeries(data)]);return rangeControls(view)+seriesCharts(series,true)+panel("Block history",blockRows(result.blocks)+pager("blocks",page,result.blocks.length===25),"","Canonical blocks, newest first. Times are relative to your device.");}
  if(view==="block") return renderBlock(id,page,data);
  if(view==="tx") return renderTransaction(id,page,data);
  if(view==="address") return renderAddress(id,page);
  if(view==="mempool") return panel("Mempool",mempoolMap(data.mempool,data.stats))+(Number(data.mempool.transaction_count)>0?panel("Pending payments",txRows(data.mempool.transactions)):"");
  if(view==="holders") return renderHolders(page);
  if(view==="transactions") return renderTransactions(page,data);
  if(view==="stats") return rangeControls(view)+seriesCharts(await loadSeries(data))+policyStats(data);
  if(view==="mining") return renderMining(data);
  if(view==="network") return renderNetwork(data);
  return renderAPI();
}

function locationState() {
  const params=new URLSearchParams(location.search), allowed=["overview","blocks","block","tx","address","mempool","holders","stats","mining","network","api","transactions"];
  return {view:allowed.includes(params.get("view"))?params.get("view"):"overview",id:params.get("id") || "",page:Math.min(100000,Math.max(0,Number.parseInt(params.get("page"),10)||0))};
}

async function refresh(force=false) {
  if(document.hidden&&!force) return;
  if(document.querySelector('.ex-chart-dialog[open]')&&!force) return;
  if(document.querySelector('[data-chart-active]')&&!force) return;
  if(loading&&!force) return;
  loading = true;
  const state=locationState(), token=++generation;
  current=state;
  document.getElementById("view-title").textContent=({overview:"Network overview",transactions:"Transactions",blocks:"Blocks",mempool:"Mempool",holders:"Funded addresses",stats:"Statistics",mining:"Mining",network:"Network",api:"API",block:"Block details",tx:"Transaction details",address:"Address"})[state.view];
  const container=document.getElementById("explorer-view");
  container.setAttribute("aria-busy","true");
  document.querySelectorAll("#explorer-nav a").forEach(a=>a.getAttribute("data-view")===state.view?a.setAttribute("aria-current","page"):a.removeAttribute("aria-current"));
  try {
    if(!config.available) {
      container.innerHTML=panel("Mainnet",empty("Mainnet explorer is not connected", "A separate mainnet backend must be configured before mainnet data can be shown."));
      document.querySelector("#connection-status span").textContent="Not configured";
      document.getElementById("network-notice").textContent="Mainnet selected · No testnet data is displayed on this network.";
      document.getElementById("last-updated").textContent="Mainnet backend unavailable";
      document.title="Mainnet | Atho Explorer";
      return;
    }
    if(force) cache.clear();
    // Documentation stays usable even if the node is unavailable.
    if(state.view==="api") {container.innerHTML=renderAPI();container.setAttribute("aria-busy","false");return;}
    // Detail pages need only a lightweight tip, never the full analytics dashboard.
    const detail=['block','tx','address'].includes(state.view);
    const data=detail?{status:await api('/status',6000),analytics:{},stats:{}}:await api("/explorer/dashboard",6000);
    if(!detail)dashboard=data;
    const content=await render(state.view,state.id,state.page,data);
    if(token!==generation) return;
    const viewKey=`${state.view}:${state.id}:${state.page}`;
    const scrolls=container.dataset.viewKey===viewKey?Array.from(container.querySelectorAll('.ex-scroll,.ex-block-track'),node=>node.scrollLeft):[];
    mountContent(container,content,viewKey);
    container.dataset.viewKey=viewKey;
    container.querySelectorAll('.ex-scroll,.ex-block-track').forEach((node,index)=>{if(scrolls[index])node.scrollLeft=scrolls[index];});
    const status=data.status, analytics=data.analytics;
    lastSuccessAt=Date.now();showFreshness(false);
    const live=status.chain_synced&&status.safe_to_serve;
    document.getElementById("connection-status").className=`ex-live ${live?"is-live":""}`;
    document.querySelector("#connection-status span").textContent=live?`Connected · #${number(status.height)}`:`Syncing · #${number(status.height)}`;
    const indexBehind=analytics.height<status.height || (analytics.tip_hash && analytics.tip_hash!==status.tip_hash);
    const oldTip=status.tip_timestamp && Date.now()/1000-status.tip_timestamp>10*(data.stats.target_block_time_seconds||35);
    document.getElementById("network-notice").textContent=`Testnet · Test coins have no monetary value.${!live?" Node syncing; tip may lag peers.":""}${oldTip?` Latest block: ${age(status.tip_timestamp)}.`:""}${indexBehind?` Indexing ${number(Math.max(0,analytics.height))} / ${number(status.height)} · analytics are partial.`:""}${analytics.error?" Analytics temporarily paused.":""}`;
    document.getElementById("network-notice").classList.toggle("is-warning",!live||indexBehind);
    document.getElementById("last-updated").textContent=`Updated ${new Date().toLocaleTimeString()} · refreshes every ${config.refreshMs/1000}s`;
    document.title=`${{overview:"Atho Explorer",transactions:"Transactions",blocks:"Blocks",block:`Block ${state.id}`,tx:"Transaction",address:"Address",mempool:"Mempool",holders:"Funded addresses",stats:"Statistics",mining:"Mining",network:"Network"}[state.view]} | Atho Testnet`;
  } catch(error) {
    if(token!==generation) return;
    const missing=['not_found','history_unavailable','transaction_not_canonical'].includes(error.code);
    if(!missing&&container.dataset.viewKey===`${state.view}:${state.id}:${state.page}`){
      showFreshness(true,error.message);
      document.getElementById('network-notice').textContent=`Update delayed: ${error.message} Displayed data is from the last successful lookup.`;
      document.getElementById('network-notice').classList.add('is-warning');
      return;
    }
    document.getElementById("connection-status").className="ex-live is-offline";
    if(!missing)showFreshness(true,error.message);
    document.querySelector("#connection-status span").textContent=missing?'Record unavailable':'Lookup unavailable';
    delete container.dataset.viewKey;
    container.innerHTML=panel("Explorer connection",`<div class="ex-error"><h2>We couldn’t load this view.</h2><p>${escape(error.name==="TypeError"?"The explorer node could not be reached. Check your connection and try again.":error.message)}</p>${location.hostname==="127.0.0.1"||location.hostname==="localhost"?'<p>Local preview needs its private connection. Run <code>bash scripts/preview_explorer.sh</code> in the website folder and keep that terminal open.</p>':""}<button class="ex-control" data-retry>Try again</button></div>`);
  } finally {if(token===generation){container.setAttribute("aria-busy","false");loading=false;}}
}

let addressPreviewTimer,addressPreviewGeneration=0;
function updateAddressPreview(){
  clearTimeout(addressPreviewTimer);
  const token=++addressPreviewGeneration,input=document.getElementById('search-input'),box=document.getElementById('search-address-check'),value=input.value.trim();
  box.hidden=true;box.replaceChildren();box.classList.remove('is-warning');
  document.getElementById('search-feedback').textContent='';
  if(!config.available||!/^[ATRP][2-9A-HJ-NP-Za-hjkmnp-z]{52}$/.test(value))return;
  const current=()=>token===addressPreviewGeneration&&input.value.trim()===value;
  addressPreviewTimer=setTimeout(async()=>{
    try{
      const result=await api(`/address-check?input=${encodeURIComponent(value)}`,30000);
      if(!current())return;
      if(result.address!==value||typeof result.typo_check!=='string'||!result.typo_check)throw new Error('Address check unavailable. Verify the address before searching.');
      box.innerHTML=`<span>Address check</span><strong>${escape(result.typo_check)}</strong><small>Compare with the sender or recipient.</small>`;
    }catch(error){if(!current())return;box.classList.add('is-warning');box.textContent=error.message;}
    box.hidden=false;
  },250);
}
async function search(event) {
  event.preventDefault();
  const input=document.getElementById("search-input"),value=input.value.trim(),feedback=document.getElementById("search-feedback");
  feedback.textContent="Searching testnet…";
  try {
    if(/^[0-9]{1,12}$/.test(value)) {await api(`/block/height/${value}/summary`);navigate(route("block",value));}
    else if(/^[0-9a-fA-F]{96}$/.test(value)) {
      const hash=value.toLowerCase();
      try{await api(`/tx/${hash}/summary`);navigate(route("tx",hash));}
      catch(txError){if(txError.code!=='not_found')throw txError;await api(`/block/hash/${hash}/summary`);navigate(route("block",hash));}
    } else {
      const result=await api(`/address-check?input=${encodeURIComponent(value)}`);
      if(!result.navigation_allowed)throw new Error("That address does not belong to this network.");
      navigate(route("address",result.address));
    }
    feedback.textContent="";
  }catch(error){feedback.textContent=error.message||"No matching testnet record found.";}
}

function mountContent(container,html,key){
  const template=document.createElement('template');template.innerHTML=html;
  const animate=container.dataset.viewKey===key&&!matchMedia('(prefers-reduced-motion: reduce)').matches,updates=[];
  if(animate)for(const selector of ['.ex-block-track','.ex-transaction-map']){
    const old=container.querySelector(selector),next=template.content.querySelector(selector);if(!old||!next)continue;
    const previous=new Map([...old.children].map(el=>[el.getAttribute('href')||el.className,el]));
    const children=[...next.children].map(el=>{
      const id=el.getAttribute('href')||el.className,existing=previous.get(id);
      if(!existing){updates.push(()=>el.animate([{opacity:0,transform:'translateY(8px)'},{opacity:1,transform:'none'}],{duration:300}));return el;}
      previous.delete(id);const before=existing.getBoundingClientRect(),style=el.getAttribute('style');existing.innerHTML=el.innerHTML;
      for(const attr of ['title','aria-label'])if(el.hasAttribute(attr))existing.setAttribute(attr,el.getAttribute(attr));
      updates.push(()=>{existing.setAttribute('style',style||'');if(selector==='.ex-block-track'){const after=existing.getBoundingClientRect(),dx=before.left-after.left;if(dx)existing.animate([{transform:`translateX(${dx}px)`},{transform:'none'}],{duration:350,easing:'ease-out'});}});return existing;
    });
    if(next.hasAttribute('data-map-mode'))old.dataset.mapMode=next.dataset.mapMode;
    old.replaceChildren(...children);next.replaceWith(old);
  }
  const oldRows=new Set([...container.querySelectorAll('[data-row-key]')].map(el=>el.dataset.rowKey));
  container.replaceChildren(template.content);
  for(const node of container.querySelectorAll('.ex-hash'))if(/^[0-9a-fA-F]{96}$/.test(node.textContent.trim())&&!node.nextElementSibling?.matches('[data-copy]'))node.insertAdjacentHTML('afterend',copy(node.textContent.trim()));
  addChartControls(container);
  if(animate)for(const row of container.querySelectorAll('[data-row-key]'))if(!oldRows.has(row.dataset.rowKey))row.animate([{backgroundColor:'#12426c'},{backgroundColor:'transparent'}],{duration:1000});
  requestAnimationFrame(()=>requestAnimationFrame(()=>updates.forEach(update=>update())));
}
function addChartControls(container){
  setupTimeline(container.querySelector('.ex-block-track'));
  for(const chart of container.querySelectorAll('.ex-chart[data-chart]'))setupInlineScrubber(chart);
  for(const section of container.querySelectorAll('.ex-panel')){
    if(!section.querySelector('.ex-chart,.ex-chart-empty,.ex-donut,.ex-segment,.ex-transaction-map'))continue;
    const head=section.querySelector('.ex-panel-head');
    if(head&&!head.querySelector('[data-expand-chart]'))head.insertAdjacentHTML('beforeend','<button type="button" class="ex-expand ex-expand-icon" data-expand-chart aria-label="Expand chart" title="Expand chart"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5"/></svg></button>');
    const button=head?.querySelector('[data-expand-chart]');
    if(button){const label=`Expand ${section.querySelector('h2').textContent}`;button.setAttribute('aria-label',label);button.title=label;}
  }
}
function setupInlineScrubber(root){
  const model=JSON.parse(root.dataset.chart),points=model.points.filter(p=>p.value!=null&&Number.isFinite(p.value)),plot=root.querySelector('.ex-plot'),svg=plot?.querySelector('svg');
  if(!svg||!points.length||root.dataset.scrubReady)return;
  addChartSummary(root,model);
  root.dataset.scrubReady='true';root.classList.add('ex-scrubbable');
  plot.tabIndex=0;plot.setAttribute('role','group');plot.setAttribute('aria-label',`${model.label}. Slide to inspect values. Left and right select points.`);
  const readout=document.createElement('div');readout.className='ex-scrub-readout';readout.textContent='Slide or move over the chart to inspect values.';readout.setAttribute('aria-live','off');root.append(readout);
  const cursor=document.createElementNS('http://www.w3.org/2000/svg','g');cursor.setAttribute('data-chart-cursor','');cursor.style.pointerEvents='none';
  cursor.innerHTML=`<line y1="16" y2="158" stroke="#a9cbea" stroke-dasharray="3 4" vector-effect="non-scaling-stroke"/><circle r="4" fill="${model.color}" stroke="#fff" vector-effect="non-scaling-stroke"/>`;cursor.setAttribute('hidden','');svg.append(cursor);
  let selected=-1,pointer=null,moved=false,frame=0,lastX=0;
  const max=Math.max(...points.map(p=>p.value))||1;
  function inspect(index){
    index=Math.max(0,Math.min(points.length-1,index));if(index===selected)return;selected=index;
    const point=points[index],x=12+(point.timestamp-model.start)/Math.max(1,model.end-model.start)*576,y=158-point.value/max*142;
    cursor.hidden=false;cursor.removeAttribute('hidden');cursor.querySelector('line').setAttribute('x1',x);cursor.querySelector('line').setAttribute('x2',x);cursor.querySelector('circle').setAttribute('cx',x);cursor.querySelector('circle').setAttribute('cy',y);
    readout.innerHTML=`<span>${escape(new Date(point.timestamp*1000).toLocaleString(undefined,{timeZone:'UTC',dateStyle:'medium',timeStyle:'short'}))} UTC</span><strong>${escape(plotNumber(point.value))} ${escape(model.unit)}</strong>${model.clickable&&point.end>point.timestamp?`<a href="${escape(route('transactions',undefined,{since:point.timestamp,until:point.end}))}">View transactions</a>`:''}`;
  }
  function selectAt(x){
    const rect=svg.getBoundingClientRect(),fraction=Math.max(0,Math.min(1,((x-rect.left)/Math.max(1,rect.width)*600-12)/576)),target=model.start+fraction*(model.end-model.start);
    let lo=0,hi=points.length-1;
    while(lo<hi){const mid=(lo+hi)>>1;if(points[mid].timestamp<target)lo=mid+1;else hi=mid;}
    inspect(lo>0&&target-points[lo-1].timestamp<=points[lo].timestamp-target?lo-1:lo);
  }
  function queue(x){lastX=x;if(!frame)frame=requestAnimationFrame(()=>{frame=0;if(root.isConnected)selectAt(lastX);});}
  plot.addEventListener('pointerdown',event=>{if(event.button!==0||pointer)return;pointer={id:event.pointerId,x:event.clientX};moved=false;root.dataset.chartActive='true';plot.setPointerCapture(event.pointerId);selectAt(event.clientX);});
  plot.addEventListener('pointermove',event=>{if(pointer&&event.pointerId!==pointer.id)return;if(pointer){moved||=Math.abs(event.clientX-pointer.x)>5;queue(event.clientX);}else if(event.pointerType==='mouse')queue(event.clientX);});
  function finish(event){if(pointer?.id!==event.pointerId)return;if(frame){cancelAnimationFrame(frame);frame=0;}if(event.type==='pointerup')selectAt(event.clientX);pointer=null;delete root.dataset.chartActive;if(plot.hasPointerCapture(event.pointerId))plot.releasePointerCapture(event.pointerId);}
  plot.addEventListener('pointerup',finish);plot.addEventListener('pointercancel',finish);plot.addEventListener('lostpointercapture',finish);
  plot.addEventListener('click',event=>{if(moved){event.preventDefault();event.stopPropagation();}},{capture:true});
  plot.addEventListener('keydown',event=>{if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;event.preventDefault();readout.setAttribute('aria-live','polite');inspect(event.key==='Home'?0:event.key==='End'?points.length-1:selected<0?0:selected+(event.key==='ArrowRight'?1:-1));});
}
function expandChart(button){
  document.querySelector('.ex-chart-dialog')?.close();
  const section=button.closest('.ex-panel'),title=section.querySelector('h2').textContent,dialog=document.createElement('dialog');
  dialog.className='ex-chart-dialog';dialog.setAttribute('aria-labelledby','expanded-chart-title');
  dialog.innerHTML=`<div class="ex-dialog-head"><div><h2 id="expanded-chart-title">${escape(title)}</h2><p>Expanded snapshot · ${escape(new Date().toLocaleTimeString())}</p></div><button type="button" class="ex-expand" data-close-chart aria-label="Close expanded chart"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg><span>Close</span></button></div><div class="ex-dialog-content"></div>`;
  const body=dialog.querySelector('.ex-dialog-content'),chart=section.querySelector('.ex-chart,.ex-chart-empty,.ex-donut,.ex-segment,.ex-transaction-map');
  body.append(chart.cloneNode(true));
  for(const node of section.querySelectorAll('.ex-legend,.ex-distribution,.ex-map-caption,.ex-fee-legend,.ex-note'))body.append(node.cloneNode(true));
  if(chart.matches('.ex-chart'))setupChartExplorer(body.querySelector('.ex-chart'));
  dialog.addEventListener('click',event=>{
    if(event.target.closest('[data-close-chart]'))dialog.close();
    else if(event.target===dialog){const rect=dialog.getBoundingClientRect();if(event.clientX<rect.left||event.clientX>rect.right||event.clientY<rect.top||event.clientY>rect.bottom)dialog.close();}
  });
  dialog.addEventListener('close',()=>{document.body.classList.remove('ex-chart-open');dialog.remove();if(button.isConnected)button.focus();else document.getElementById('refresh-button')?.focus();},{once:true});
  document.body.append(dialog);document.body.classList.add('ex-chart-open');dialog.showModal();
}
function setupChartExplorer(root){
  const model=JSON.parse(root.dataset.chart),full=Math.max(1,model.end-model.start),points=model.points.filter(p=>p.value!=null&&Number.isFinite(p.value));
  let start=model.start,end=model.end,selected=null,drag=null,pinch=null,panMode=false,frame=0,lastX=0;
  root.classList.add('ex-interactive-chart');
  root.innerHTML='<div class="ex-chart-tools"><div><button type="button" data-zoom="in" aria-label="Zoom in" title="Zoom in">+</button><button type="button" data-zoom="out" aria-label="Zoom out" title="Zoom out">−</button><button type="button" data-zoom="reset">Reset</button><span data-zoom-level>1×</span></div><p>Scroll or pinch to zoom · drag to pan · tap a point</p></div><div class="ex-chart-stage" tabindex="0" role="group" aria-label="Interactive chart. Left and right select points. Plus and minus zoom. Home resets."></div><div class="ex-chart-readout" aria-live="polite"><span>Move over the chart or tap to inspect a value.</span></div>';
  const stage=root.querySelector('.ex-chart-stage'),readout=root.querySelector('.ex-chart-readout'),pointers=new Map();
  root.querySelector('.ex-chart-tools p').textContent='Slide to inspect · scroll or pinch to zoom · choose Pan to move the zoomed view';
  root.querySelector('.ex-chart-tools>div').insertAdjacentHTML('beforeend','<button type="button" data-pan-chart aria-pressed="false">Pan</button>');
  root.querySelector('[data-pan-chart]').addEventListener('click',event=>{panMode=!panMode;event.currentTarget.setAttribute('aria-pressed',String(panMode));stage.classList.toggle('is-panning',panMode);});
  const fraction=clientX=>{const rect=(stage.querySelector('svg')||stage).getBoundingClientRect();return Math.max(0,Math.min(1,((clientX-rect.left)/Math.max(1,rect.width)*600-12)/576));};
  const visible=()=>points.filter(p=>p.timestamp>=start&&p.timestamp<=end);
  function inspect(point){
    if(!point||(point===selected&&stage.querySelector('[data-chart-cursor]')))return;selected=point;
    const shown=visible(),max=Math.max(1e-300,...shown.map(p=>p.value)),x=12+(point.timestamp-start)/(end-start)*576,y=158-point.value/max*142;
    stage.querySelector('[data-chart-cursor]')?.remove();
    if(point.timestamp>=start&&point.timestamp<=end){const cursor=document.createElementNS('http://www.w3.org/2000/svg','g');cursor.setAttribute('data-chart-cursor','');cursor.innerHTML=`<line x1="${x}" x2="${x}" y1="16" y2="158" stroke="#a9cbea" stroke-dasharray="3 4" vector-effect="non-scaling-stroke"/><circle cx="${x}" cy="${y}" r="4" fill="${model.color}" stroke="#fff" vector-effect="non-scaling-stroke"/>`;stage.querySelector('svg')?.append(cursor);}
    readout.innerHTML=`<div><span>${escape(new Date(point.timestamp*1000).toLocaleString(undefined,{timeZone:'UTC',dateStyle:'medium',timeStyle:'short'}))} UTC</span><strong>${escape(plotNumber(point.value))} <small>${escape(model.unit)}</small></strong></div>${model.clickable&&point.end>point.timestamp?`<a class="ex-control" href="${escape(route('transactions',undefined,{since:point.timestamp,until:point.end}))}">View transactions</a>`:''}`;
  }
  function selectAt(clientX){const target=start+fraction(clientX)*(end-start),shown=visible();if(shown.length)inspect(shown.reduce((a,b)=>Math.abs(a.timestamp-target)<=Math.abs(b.timestamp-target)?a:b));}
  function queueSelect(x){lastX=x;if(!frame)frame=requestAnimationFrame(()=>{frame=0;if(root.isConnected)selectAt(lastX);});}
  function draw(){
    const shown=model.points.filter(p=>p.timestamp>=start&&p.timestamp<=end);
    stage.innerHTML=chart(shown,'value',model.label,model.unit,model.color,{start,end});
    const inner=stage.querySelector('.ex-chart');if(inner?.dataset.chart)addChartSummary(inner,JSON.parse(inner.dataset.chart));
    stage.querySelector('.ex-chart')?.removeAttribute('data-chart');
    root.querySelector('[data-zoom-level]').textContent=`${number(full/(end-start))}×`;
    root.querySelector('[data-zoom="out"]').disabled=end-start>=full-.01;
    root.querySelector('[data-zoom="in"]').disabled=end-start<=full/32+.01;
    if(selected)inspect(selected);
  }
  function setWindow(left,span){span=Math.max(full/32,Math.min(full,span));start=Math.max(model.start,Math.min(model.end-span,left));end=start+span;draw();}
  function zoom(factor,anchor=.5){const span=end-start,next=Math.max(full/32,Math.min(full,span*factor));setWindow(start+span*anchor-next*anchor,next);}
  root.querySelector('.ex-chart-tools').addEventListener('click',event=>{const mode=event.target.closest('[data-zoom]')?.dataset.zoom;if(mode==='reset')setWindow(model.start,full);else if(mode)zoom(mode==='in'?.5:2);});
  stage.addEventListener('wheel',event=>{event.preventDefault();const delta=event.deltaY*(event.deltaMode===1?16:event.deltaMode===2?stage.clientHeight:1);if(event.shiftKey)setWindow(start+delta/500*(end-start),end-start);else zoom(Math.exp(Math.max(-1,Math.min(1,delta*.002))),fraction(event.clientX));selectAt(event.clientX);},{passive:false});
  stage.addEventListener('pointerdown',event=>{
    if(event.button!==0)return;stage.focus({preventScroll:true});stage.setPointerCapture(event.pointerId);pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});
    drag={x:event.clientX,start,span:end-start,moved:false};
    if(!panMode)selectAt(event.clientX);
    if(pointers.size===2){const [a,b]=[...pointers.values()];pinch={distance:Math.max(1,Math.hypot(a.x-b.x,a.y-b.y)),start,span:end-start,anchor:fraction((a.x+b.x)/2)};}
  });
  stage.addEventListener('pointermove',event=>{
    if(!pointers.has(event.pointerId)){if(event.pointerType==='mouse')queueSelect(event.clientX);return;}
    pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});
    if(pointers.size===2&&pinch){const [a,b]=[...pointers.values()],distance=Math.max(1,Math.hypot(a.x-b.x,a.y-b.y)),span=Math.max(full/32,Math.min(full,pinch.span*pinch.distance/distance));setWindow(pinch.start+pinch.span*pinch.anchor-span*pinch.anchor,span);if(drag)drag.moved=true;}
    else if(drag){if(!panMode)queueSelect(event.clientX);if(Math.abs(event.clientX-drag.x)>6){drag.moved=true;if(panMode&&drag.span<full)setWindow(drag.start-(event.clientX-drag.x)/Math.max(1,(stage.querySelector('svg')||stage).getBoundingClientRect().width)*drag.span,drag.span);}}
  });
  function finish(event){const tap=event.type==='pointerup'&&pointers.size===1&&drag&&!drag.moved&&!pinch;pointers.delete(event.pointerId);if(tap)selectAt(event.clientX);if(pointers.size===0){drag=null;pinch=null;}else if(pointers.size===1){const point=[...pointers.values()][0];drag={x:point.x,start,span:end-start,moved:true};pinch=null;}}
  stage.addEventListener('pointerup',finish);stage.addEventListener('pointercancel',finish);
  stage.addEventListener('keydown',event=>{
    if(['+','=','-','Home','ArrowLeft','ArrowRight'].includes(event.key))event.preventDefault();
    if(event.key==='+'||event.key==='=')zoom(.5);else if(event.key==='-')zoom(2);else if(event.key==='Home')setWindow(model.start,full);
    else if(event.key==='ArrowLeft'||event.key==='ArrowRight'){const shown=visible(),index=selected?shown.indexOf(selected):-1;inspect(shown[Math.max(0,Math.min(shown.length-1,index+(event.key==='ArrowRight'?1:-1)))]);}
  });
  draw();
}
function navigate(href) {document.querySelector('.ex-chart-dialog')?.close();const url=new URL(href,location.href);if(config.network!=="testnet")url.searchParams.set("network",config.network);history.pushState({},"",url);refresh(true);window.scrollTo({top:0,behavior:"auto"});}
function addChartSummary(root,model){
  if(root.querySelector(':scope>.ex-chart-summary'))return;
  const date=stamp=>new Date(stamp*1000).toLocaleDateString(undefined,{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});
  root.insertAdjacentHTML('afterbegin',`<div class="ex-chart-summary"><span title="Arithmetic mean of observed ${model.kind==='bin'?'bins':'points'} in the displayed range. Missing values excluded; observed zeroes included. Partial bins are not extrapolated.">Avg <strong>${model.average==null?'—':escape(plotNumber(model.average))} ${escape(model.unit)}</strong> / ${model.kind||'observation'}</span><span>${escape(date(model.start))} – ${escape(date(model.end))} · UTC</span></div>`);
}
function showFreshness(stale,reason=''){
  const banner=document.getElementById('data-freshness');if(!banner)return;
  banner.hidden=!stale;
  if(stale){
    banner.innerHTML=`<div><strong>${lastSuccessAt?'Stale data — live updates interrupted':'Live data unavailable'}</strong><p>${lastSuccessAt?`Last loaded ${escape(new Date(lastSuccessAt).toLocaleString())}. Figures may be out of date. `:''}${escape(reason)} Automatic retry is enabled.</p></div><button type="button" class="ex-control" data-retry>Retry now</button>`;
    document.getElementById('connection-status').className='ex-live is-offline';document.querySelector('#connection-status span').textContent='Updates interrupted';
  }
  document.querySelectorAll('[data-share-milestone]').forEach(button=>button.disabled=stale);
  document.querySelector('.ex-health')?.classList.toggle('is-stale',stale);
}
function setupTimeline(track){
  if(!track||track.dataset.dragReady)return;track.dataset.dragReady='true';track.tabIndex=0;track.setAttribute('role','region');track.setAttribute('aria-label','Latest blocks. Swipe, drag or use left and right keys to scroll.');
  let drag=null,moved=false;
  track.addEventListener('pointerdown',event=>{if(event.pointerType!=='mouse'||event.button!==0)return;drag={id:event.pointerId,x:event.clientX,left:track.scrollLeft};moved=false;});
  track.addEventListener('pointermove',event=>{if(!drag||event.pointerId!==drag.id)return;const dx=event.clientX-drag.x;if(Math.abs(dx)>5){moved=true;if(!track.hasPointerCapture(event.pointerId))track.setPointerCapture(event.pointerId);track.classList.add('is-dragging');track.dataset.chartActive='true';track.scrollLeft=drag.left-dx;}});
  function finish(event){if(!drag||event.pointerId!==drag.id)return;drag=null;track.classList.remove('is-dragging');delete track.dataset.chartActive;if(track.hasPointerCapture(event.pointerId))track.releasePointerCapture(event.pointerId);}
  track.addEventListener('pointerup',finish);track.addEventListener('pointercancel',finish);track.addEventListener('lostpointercapture',finish);
  track.addEventListener('dragstart',event=>event.preventDefault());
  track.addEventListener('click',event=>{if(moved){event.preventDefault();event.stopPropagation();}},{capture:true});
  track.addEventListener('keydown',event=>{if(event.target!==track||!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;event.preventDefault();const left=event.key==='Home'?0:event.key==='End'?track.scrollWidth:track.scrollLeft+(event.key==='ArrowRight'?1:-1)*180;track.scrollTo({left,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});});
}
async function shareMilestone(button){
  if(!dashboard||button.disabled)return;
  const milestone=Number(button.dataset.shareMilestone),height=Number(dashboard.status.height);
  if(!Number.isSafeInteger(milestone)||milestone<1||milestone>height)return;
  const observed=new Date(lastSuccessAt||Date.now()),url=`https://atho.io/explore/?view=block&id=${milestone}`,title=`Atho Testnet · Block #${number(milestone)} reached`;
  const dialog=document.createElement('dialog');dialog.className='ex-chart-dialog ex-milestone-dialog';dialog.setAttribute('aria-label','Share network milestone');
  dialog.innerHTML='<div class="ex-dialog-head"><h2>Share network milestone</h2><button type="button" class="ex-control" data-close-milestone>Close</button></div><div class="ex-milestone-body"><canvas width="1200" height="630" role="img" aria-label="Dated Atho testnet block milestone graphic"></canvas><p>This image is a dated snapshot. Test coins have no monetary value.</p><div class="ex-actions"><button type="button" class="ex-control" data-milestone-share>Share</button><button type="button" class="ex-control" data-milestone-download>Download image</button><button type="button" class="ex-control" data-milestone-link>Copy link</button></div></div>';
  const canvas=dialog.querySelector('canvas'),ctx=canvas.getContext('2d');
  const gradient=ctx.createLinearGradient(0,0,1200,630);gradient.addColorStop(0,'#03070e');gradient.addColorStop(1,'#082840');ctx.fillStyle=gradient;ctx.fillRect(0,0,1200,630);
  ctx.strokeStyle='#15374e';ctx.lineWidth=1;for(let x=750;x<1200;x+=36){ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,630);ctx.stroke();}
  ctx.fillStyle='#008dff';ctx.fillRect(64,180,56,5);ctx.font='bold 32px Arial';ctx.fillStyle='#edf7ff';ctx.fillText('ATHO / EXPLORER',64,92);
  ctx.font='22px Arial';ctx.fillStyle='#7abff0';ctx.fillText('NETWORK MILESTONE · TESTNET',64,151);
  ctx.fillStyle='#fff';ctx.font='bold 76px Arial';ctx.fillText(`Block #${number(milestone)}`,64,290);ctx.font='34px Arial';ctx.fillStyle='#bbddf4';ctx.fillText('reached on Atho Testnet',64,348);
  ctx.font='24px Arial';ctx.fillStyle='#b2c9dc';ctx.fillText(`Observed at height ${number(height)}`,64,424);ctx.fillText(observed.toISOString().replace('T',' ').slice(0,19)+' UTC',64,466);
  ctx.font='20px Arial';ctx.fillStyle='#93acc1';ctx.fillText('Dated snapshot · Test coins have no monetary value',64,550);ctx.fillStyle='#70bfff';ctx.fillText('atho.io/explore',64,590);
  ctx.strokeStyle='#268dd3';ctx.lineWidth=2;for(let i=0;i<3;i++){ctx.strokeRect(945+i*30,216-i*28,116,116);}
  let snapshotBlob=null;
  for(const action of dialog.querySelectorAll('[data-milestone-share],[data-milestone-download]'))action.disabled=true;
  canvas.toBlob(blob=>{snapshotBlob=blob;if(blob)for(const action of dialog.querySelectorAll('[data-milestone-share],[data-milestone-download]'))action.disabled=false;},'image/png');
  dialog.addEventListener('close',()=>{document.body.classList.remove('ex-chart-open');dialog.remove();if(button.isConnected)button.focus();},{once:true});
  dialog.querySelector('[data-close-milestone]').addEventListener('click',()=>dialog.close());
  dialog.addEventListener('click',async event=>{
    const action=event.target.closest('[data-milestone-share],[data-milestone-download],[data-milestone-link]');if(!action)return;
    action.disabled=true;
    try{
      if(action.hasAttribute('data-milestone-link')){await navigator.clipboard.writeText(url);toast('Milestone link copied');return;}
      const blob=snapshotBlob;if(!blob)throw new Error('Image could not be created.');
      if(action.hasAttribute('data-milestone-download')){
        const objectURL=URL.createObjectURL(blob),link=document.createElement('a');link.href=objectURL;link.download=`atho-testnet-block-${milestone}.png`;link.click();setTimeout(()=>URL.revokeObjectURL(objectURL),1000);return;
      }
      const file=new File([blob],`atho-testnet-block-${milestone}.png`,{type:'image/png'});
      if(navigator.canShare?.({files:[file]}))await navigator.share({title,text:`${title}. Snapshot ${observed.toISOString()}. ${url}`,files:[file]});
      else if(navigator.share)await navigator.share({title,text:`${title}. Snapshot ${observed.toISOString()}.`,url});
      else{await navigator.clipboard.writeText(url);toast('Link copied. Use Download image to save the graphic.');}
    }catch(error){if(error.name!=='AbortError')toast('Sharing unavailable. Try Download image or Copy link.');}finally{action.disabled=false;}
  });
  document.body.append(dialog);document.body.classList.add('ex-chart-open');dialog.showModal();
}
function toast(message){const node=document.getElementById("explorer-toast");node.textContent=message;node.hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>node.hidden=true,2200);}

if(typeof document!=="undefined") {
  const networkSelect=document.getElementById("network-select");
  networkSelect.value=config.network;
  networkSelect.addEventListener("change",()=>{location.href=`?view=overview&network=${networkSelect.value}`;});
  document.getElementById("explorer-search")?.addEventListener("submit",search);
  document.getElementById('search-input')?.addEventListener('input',updateAddressPreview);
  document.getElementById("refresh-button")?.addEventListener("click",()=>refresh(true));
  document.addEventListener("click",async event=>{
    const anchor=event.target.closest('a[href^="?view="]');
    if(anchor&&!event.ctrlKey&&!event.metaKey&&!event.shiftKey){event.preventDefault();if(anchor.getAttribute("aria-disabled")!=="true")navigate(anchor.getAttribute("href"));return;}
    const button=event.target.closest("button");if(!button)return;
    if(button.hasAttribute('data-share-milestone'))return shareMilestone(button);
    if(button.hasAttribute('data-timeline-scroll')){const track=document.querySelector('.ex-block-track');track?.scrollBy({left:Number(button.dataset.timelineScroll)*track.clientWidth*.75,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});return;}
    if(button.hasAttribute('data-map-scale')){
      const mode=button.dataset.mapScale;if(!['fit','block'].includes(mode)||!dashboard)return;
      mempoolScale=mode;
      const wrapper=button.closest('.ex-mempool-dashboard'),template=document.createElement('template');
      template.innerHTML=mempoolMap(dashboard.mempool,dashboard.stats);wrapper.replaceWith(template.content);
      document.querySelector(`.ex-mempool-dashboard [data-map-scale="${mode}"]`)?.focus();return;
    }
    if(button.hasAttribute("data-expand-chart"))return expandChart(button);
    if(button.hasAttribute("data-retry"))return refresh(true);
    if(button.hasAttribute("data-copy")){try{await navigator.clipboard.writeText(button.dataset.copy);toast("Copied to clipboard");}catch{toast("Copy unavailable; select and copy the text.");}}
    if(button.hasAttribute("data-json")){button.disabled=true;try{const value=await api(button.dataset.json);const pre=document.createElement("pre");pre.className="ex-code";pre.textContent=JSON.stringify(value,null,2);button.closest(".ex-panel").append(pre);button.remove();}catch(error){toast(error.message);button.disabled=false;}}
  });
  window.addEventListener("popstate",()=>refresh(true));
  window.addEventListener('offline',()=>showFreshness(true,'Your internet connection is offline.'));
  window.addEventListener('online',()=>refresh(true));
  document.addEventListener("visibilitychange",()=>{if(!document.hidden)refresh();});
  setInterval(()=>{if(config.available&&current?.view!=='api'&&lastSuccessAt&&Date.now()-lastSuccessAt>30000&&!document.hidden&&!document.querySelector('.ex-chart-dialog[open]'))showFreshness(true,'No successful update in the last 30 seconds.');refresh();},config.refreshMs);
  refresh();
}
