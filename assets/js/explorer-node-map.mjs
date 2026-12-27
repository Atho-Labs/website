// Self-hosted geometry and server-side geolocation; no tiles or visitor tracking.
import {captureViewport,restoreViewport} from './explorer-scroll.mjs?v=1';
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const names=new Intl.DisplayNames(['en'],{type:'region'});
const name=code=>{try{return names.of(code)||code;}catch{return code;}};
let worldPromise,snapshotPromise,sampledAt=0,lastSnapshot,selected=null,mapSequence=0,retryAfter=0,clockStarted=false;
const value=n=>Number.isSafeInteger(n)&&n>=0?n.toLocaleString('en-US'):'—';
const fact=(label,n)=>`<div><dt>${esc(label)}</dt><dd>${value(n)}</dd></div>`;
export function nodeMapPanel(detailed=false){return `<section class="ex-panel ex-node-panel" data-map-detail="${detailed?'network':'overview'}"><div class="ex-panel-head"><div><h2>Atho around the world</h2><p>Peer geography · 60s refresh</p></div><button type="button" class="ex-control" data-expand-node-map>Expand map</button></div><div class="ex-node-map" aria-label="Atho network geography"><p class="ex-note" role="status">Loading the observed network map…</p></div></section>`;}
function startClock(api){
  if(clockStarted)return;clockStarted=true;
  const tick=()=>{
    if(document.hidden)return;
    const panel=document.querySelector('.ex-node-panel');if(!panel)return;
    const remaining=Math.max(0,Math.ceil((Math.max(sampledAt+60000,retryAfter)-Date.now())/1000));
    for(const label of document.querySelectorAll('[data-node-refresh]'))label.textContent=remaining?`Next check in ${remaining}s`:'Checking for an update…';
    if(remaining===0){setupNodeMaps(panel,api);const dialog=document.querySelector('.ex-node-dialog');if(dialog)setupNodeMaps(dialog,api);}
  };
  setInterval(tick,1000);
  document.addEventListener('visibilitychange',tick);
}
function validate(d){
  if(!d||!['single_observer','observer_union'].includes(d.scope)||!Number.isSafeInteger(d.observed_at)||d.observed_at<0||d.observed_at>Date.now()/1000+120||!Number.isSafeInteger(d.unique_public_ips)||d.unique_public_ips<0||d.unique_public_ips>16384||!Number.isSafeInteger(d.unknown_ips)||d.unknown_ips<0||!Array.isArray(d.countries)||d.countries.length>260)throw Error('Invalid geography snapshot');
  if(d.scope==='observer_union'&&(!Number.isSafeInteger(d.observers_available)||!Number.isSafeInteger(d.observers_expected)||d.observers_available<1||d.observers_available>d.observers_expected||d.observers_expected>4))throw Error('Invalid observer coverage');
  const codes=new Set();let total=d.unknown_ips;
  for(const r of d.countries){if(!/^[A-Z]{2}$/.test(r.code)||codes.has(r.code)||!Number.isSafeInteger(r.count)||r.count<1)throw Error('Invalid country count');codes.add(r.code);total+=r.count;}
  if(total!==d.unique_public_ips)throw Error('Inconsistent geography totals');return d;
}
export async function setupNodeMaps(container,api){
  const root=container.querySelector('.ex-node-map');if(!root)return;
  startClock(api);
  try{
    if(Date.now()<retryAfter)throw Error('Geography retry cooldown');
    worldPromise ||= fetch('/assets/media/node-world.json?v=1',{credentials:'omit',referrerPolicy:'no-referrer'}).then(r=>{if(!r.ok)throw Error('Map unavailable');return r.json();}).catch(e=>{worldPromise=null;throw e;});
    // This module already coalesces and caches the snapshot. A second 60s API
    // cache can race this deadline by milliseconds and skip a whole refresh.
    if(!snapshotPromise||Date.now()-sampledAt>=60000){sampledAt=Date.now();snapshotPromise=api('/explorer/node-map',0).then(validate).then(d=>(lastSnapshot=d)).catch(e=>{snapshotPromise=null;retryAfter=Date.now()+60000;throw e;});}
    const [w,d]=await Promise.all([worldPromise,snapshotPromise]);if(root.isConnected)paint(root,w,d,false);
  }catch{
    if(!root.isConnected)return;
    if(lastSnapshot&&worldPromise){try{const w=await worldPromise;if(root.isConnected)paint(root,w,lastSnapshot,true);return;}catch{}}
    root.innerHTML='<div class="ex-node-unavailable"><strong>Node geography is temporarily unavailable</strong><p>The observer could not be reached. This does not mean there are no nodes. Blocks and transactions continue to load independently.</p></div>'+credits();
  }
}
function credits(){return `<div class="ex-node-credits"><span>Map: <a href="https://www.naturalearthdata.com/about/terms-of-use/" target="_blank" rel="noopener noreferrer">Natural Earth</a> · Public domain</span><span><a href="https://db-ip.com" target="_blank" rel="noopener noreferrer">IP Geolocation by DB-IP</a> · <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a></span></div>`;}
function paint(root,world,d,failed){
  const signature=JSON.stringify(d)+':'+String(failed||Date.now()/1000-d.observed_at>120);
  if(root.dataset.snapshot===signature)return;
  const viewport=root.closest('.ex-node-dialog')?null:captureViewport();
  root.dataset.snapshot=signature;
  const priorZoom=root._mapView;
  const focus=document.activeElement,focused=root.contains(focus)?{country:focus.dataset.mapCountry,zoom:focus.dataset.nodeZoom,svg:focus.matches('.ex-node-world')}:null;
  const counts=new Map(d.countries.map(c=>[c.code,c.count])),countries=[...d.countries].sort((a,b)=>b.count-a.count||a.code.localeCompare(b.code)),max=Math.max(1,...countries.map(c=>c.count));
  const stale=failed||Date.now()/1000-d.observed_at>120,edition=/^\d{4}-\d{2}$/.test(d.database_edition||'')?d.database_edition:null;
  const coverage=d.scope==='observer_union'?`${d.observers_available} / ${d.observers_expected} observers`:'1 observer';
  const oldDB=edition&&Date.now()-Date.parse(edition+'-01T00:00:00Z')>63*86400000;
  const shapes=world.countries.map(c=>{const n=counts.get(c.code)||0;return `<path class="ex-node-land${n?' has-peers':''}" d="${esc(c.path)}" data-map-country="${esc(c.code)}" style="--node-intensity:${n?(.2+.6*n/max).toFixed(2):0}"${n?' tabindex="0" role="button"':''} aria-label="${esc(c.name)}: ${n} observed public IPs"><title>${esc(c.name)} · ${n} observed public IPs</title></path>`;}).join('');
  const pins=world.countries.filter((c,i,all)=>counts.has(c.code)&&all.findIndex(other=>other.code===c.code)===i).map(c=>{const n=counts.get(c.code),r=5+Math.sqrt(n/max)*8;return `<g class="ex-node-pin" data-map-country="${esc(c.code)}" aria-hidden="true"><circle class="ex-node-halo" cx="${c.x}" cy="${c.y}" r="${r+5}"/><circle cx="${c.x}" cy="${c.y}" r="${r}"/><text x="${c.x}" y="${c.y+3.5}">${n}</text></g>`;}).join('');
  root.innerHTML=`<div class="ex-node-compact-summary"><span><strong>${value(d.unique_public_ips)}</strong> observed peers</span><span>${countries.length} countries</span></div><div class="ex-node-stats"><div><strong>${value(d.unique_public_ips)}</strong><span>Observed peers</span><small>Unique public IPs</small></div><div><strong>${value(d.ready_connections)}</strong><span>Peer connections</span><small>Across reporting observers</small></div><div><strong>${countries.length}</strong><span>Located countries</span><small>${d.unknown_ips} unlocated public IPs</small></div><div class="ex-node-sample"><strong>${stale?'Observation delayed':coverage}</strong><span>Sampled ${esc(new Date(d.observed_at*1000).toLocaleTimeString())}</span><small data-node-refresh aria-hidden="true">Checks every 60 seconds</small></div></div>
    ${d.scope==='observer_union'&&d.observers_available<d.observers_expected?'<p class="ex-node-warning" role="status">Partial coverage: some observers are unavailable. Counts include only the observers that answered.</p>':''}
    ${stale?'<p class="ex-node-warning" role="status">Last successful observation, not a live count. A fresh snapshot is currently unavailable.</p>':''}
    ${!d.geolocation_available?'<p class="ex-node-warning" role="status">The country database is unavailable. Public IPs are counted, but no locations are assumed.</p>':''}
    ${oldDB?'<p class="ex-node-warning">The geolocation database is over two months old. Country estimates may be less accurate.</p>':''}
    <div class="ex-node-layout"><div class="ex-node-canvas"><div class="ex-node-map-label"><span class="ex-node-key"></span>Observed connections <span>Country-level estimates</span></div><svg class="ex-node-world" viewBox="0 15 900 410" role="group" aria-label="World map. Select a highlighted country or use the country list. Zoom controls below." tabindex="0"><defs><pattern id="node-map-grid" width="75" height="75" patternUnits="userSpaceOnUse"><path d="M75 0H0V75" fill="none" stroke="#142d44" stroke-width=".6"/></pattern><radialGradient id="node-map-ocean"><stop stop-color="#102a43"/><stop offset="1" stop-color="#07121f"/></radialGradient></defs><rect width="900" height="450" fill="url(#node-map-ocean)"/><rect width="900" height="450" fill="url(#node-map-grid)"/>${shapes}${pins}</svg><div class="ex-node-tools" role="group" aria-label="Map zoom controls"><button type="button" data-node-zoom="in" aria-label="Zoom in on world map">+</button><button type="button" data-node-zoom="out" aria-label="Zoom out of world map">−</button><button type="button" data-node-zoom="reset">Reset</button><span data-node-zoom-label></span></div></div>
    <aside class="ex-node-sidebar"><h3>Where peers connect</h3><p>Public IPs, not people or total nodes.</p><div class="ex-node-country-list" role="group" aria-label="Observed countries">${countries.length?countries.map(c=>`<button type="button" data-map-country="${c.code}"><span>${esc(name(c.code))}</span><strong>${c.count}</strong><i style="width:${100*c.count/max}%"></i></button>`).join(''):'<p>No country locations available in this observation.</p>'}</div><div class="ex-node-selection" role="status"></div><a class="ex-node-contribute" href="/public-node">Help the network: open your node</a></aside></div>
    ${root.closest('[data-map-detail]')?.dataset.mapDetail==='network'?networkDetail(d):'<div class="ex-node-overview-link"><div class="ex-node-compact-selection" role="status"></div><p>Public IPs · approximate countries, not a network census.</p><a href="/explore/network/">Detailed network view <span aria-hidden="true">→</span></a></div>'}
    <div class="ex-node-method"><p><strong>A view into the network, not a census.</strong> ${d.scope==='observer_union'?'Explorer observers combine their handshake-ready peers, deduplicated across observers by public IP.':'One explorer observer counts its handshake-ready peers, deduplicated by public IP.'} The connection total counts links across observers, so the same peer can contribute several connections. Neither number is an exact network-wide node total.</p><details><summary>Coverage, accuracy &amp; privacy</summary><p>Multiple nodes behind one public IP count once; a node with multiple public IPs may count more than once. VPNs, proxies and hosting can place a node in another country. Countries are approximate; markers use country label points, not physical node locations. An observed connection does not prove inbound reachability. Observers are counted only if another observer sees them as connected peers. Private, reserved and invalid addresses are excluded (${Number(d.excluded_connections)||0} connections across this sample). Unlocated IPs stay in the total. Countries without a marker have no located peers in this sample—not necessarily no nodes. Small territories missing from this map scale remain in the country list.</p><p>Checked every 60 seconds while visible, including expanded maps. Hidden tabs pause checks and catch up when reopened. Observations are not perfectly simultaneous; connections can change between samples. Lookups happen on the server; peer IPs and node identifiers are not published. Cross-observer deduplication uses daily rotating keyed tokens exchanged only between authenticated servers, never in this public feed. Your browser does not contact geolocation or tile services.${edition?` DB-IP Lite edition: ${edition}.`:''} Boundaries are illustrative and do not express a position on disputed territories.</p></details></div>${credits()}`;
  // Scope SVG paint servers independently for inline and expanded maps.
  const id=++mapSequence;
  for(const el of root.querySelectorAll('[id]'))el.id+='-'+id;
  for(const el of root.querySelectorAll('[fill^="url(#"]'))el.setAttribute('fill',el.getAttribute('fill').replace(')',`-${id})`));
  bind(root,world,d,priorZoom);
  if(focused){const target=focused.country?root.querySelector(`button[data-map-country="${focused.country}"],path[data-map-country="${focused.country}"]`):focused.zoom?root.querySelector(`[data-node-zoom="${focused.zoom}"]`):focused.svg?root.querySelector('.ex-node-world'):null;target?.focus({preventScroll:true});}
  restoreViewport(viewport);
}
function networkDetail(d){
  const available=d.observers_available||1,expected=d.observers_expected||1;
  return `<section class="ex-node-deep" aria-label="Network connection insights"><div class="ex-node-deep-head"><div><h3>Connection insights</h3><p>Observed now · refreshed once a minute</p></div><a href="/explore/network/">Network share link</a></div><dl class="ex-node-facts">${fact('Unique IPv4 peers',d.ipv4_peers)}${fact('Unique IPv6 peers',d.ipv6_peers)}${fact('Inbound connections',d.inbound_connections)}${fact('Outbound connections',d.outbound_connections)}${fact('Direction not reported',d.unknown_direction_connections)}${fact('Unlocated public IPs',d.unknown_ips)}</dl><p>${available} of ${expected} observers reporting. Inbound/outbound describe connections at the observers, not a test of whether each peer accepts inbound traffic. ${d.details_complete===false?'Some observers have not supplied detailed statistics; unavailable values are shown as dashes.':''}</p><div class="ex-node-table-scroll" tabindex="0" role="region" aria-label="Country connection breakdown"><table class="ex-node-table"><thead><tr><th scope="col">Country</th><th scope="col">Peers / IPs</th><th scope="col">Share</th><th scope="col">IPv4</th><th scope="col">IPv6</th><th scope="col">Connections</th><th scope="col">Observers</th></tr></thead><tbody>${d.countries.slice().sort((a,b)=>b.count-a.count).map(c=>`<tr><th scope="row"><button type="button" data-map-country="${c.code}">${esc(name(c.code))}</button></th><td>${c.count}</td><td>${d.unique_public_ips?(100*c.count/d.unique_public_ips).toFixed(1):'0'}%</td><td>${value(c.ipv4)}</td><td>${value(c.ipv6)}</td><td>${value(c.connections)}</td><td>${value(c.observers)} / ${available}</td></tr>`).join('')}</tbody></table></div></section>`;
}
function bind(root,world,d,priorZoom){
  // Repainting after a new sample must not accumulate delegated click handlers.
  root._mapEvents?.abort();root._mapEvents=new AbortController();const events={signal:root._mapEvents.signal};
  const svg=root.querySelector('.ex-node-world'),readout=root.querySelector('.ex-node-selection');let {zoom=1,cx=450,cy=220}=priorZoom||{},drag=null,moved=false;
  function display(){const w=900/zoom,h=410/zoom;cx=Math.max(w/2,Math.min(900-w/2,cx));cy=Math.max(15+h/2,Math.min(425-h/2,cy));svg.setAttribute('viewBox',`${cx-w/2} ${cy-h/2} ${w} ${h}`);svg.style.touchAction=zoom>1?'none':'pan-y';root.querySelector('[data-node-zoom-label]').textContent=`${zoom}× · ${zoom>1?'drag to pan':'tap a country'}`;root.querySelector('[data-node-zoom="out"]').disabled=zoom===1;root.querySelector('[data-node-zoom="in"]').disabled=zoom===4;root._mapView={zoom,cx,cy};}
  function select(code){
    selected=code;const row=d.countries.find(c=>c.code===code),n=row?.count||0,share=d.unique_public_ips?100*n/d.unique_public_ips:0,region=world.countries.find(c=>c.code===code)?.region;
    const compact=root.querySelector('.ex-node-compact-selection');if(compact)compact.textContent=`${name(code)} · ${n} observed public ${n===1?'IP':'IPs'}`;
    readout.innerHTML=`<div class="ex-node-country-heading"><strong>${esc(name(code))}</strong><small>${esc(region||code)} · approximate location</small></div><span>${n} observed public ${n===1?'IP':'IPs'} · ${share.toFixed(1)}% of this sample</span><div class="ex-node-share-bar" aria-hidden="true"><i style="width:${share}%"></i></div><dl class="ex-node-facts">${fact('IPv4 peers',row?.ipv4)}${fact('IPv6 peers',row?.ipv6)}${fact('Connections',row?.connections)}${fact('Observers',row?.observers)}</dl><p class="ex-node-country-note">${n?'Connections may include repeat sightings across observers.':'No located peers in this sample; this does not mean no nodes exist here.'}</p>`;
    for(const el of root.querySelectorAll('[data-map-country]')){el.classList.toggle('is-selected',el.dataset.mapCountry===code);if(el.tagName==='BUTTON')el.setAttribute('aria-pressed',String(el.dataset.mapCountry===code));}
  }
  root.addEventListener('click',e=>{const c=e.target.closest('[data-map-country]');if(c&&(!moved||!svg.contains(c)))select(c.dataset.mapCountry);const a=e.target.closest('[data-node-zoom]')?.dataset.nodeZoom;if(a){if(a==='in'&&zoom===1){const place=world.countries.find(c=>c.code===selected);if(place){cx=place.x;cy=place.y;}}zoom=a==='reset'?1:Math.max(1,Math.min(4,zoom+(a==='in'?1:-1)));if(a==='reset'){cx=450;cy=220;}display();}},events);
  svg.addEventListener('keydown',e=>{const c=e.target.dataset.mapCountry;if(c&&['Enter',' '].includes(e.key)){e.preventDefault();select(c);}if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key)&&zoom>1){e.preventDefault();cx+=e.key==='ArrowRight'?40:e.key==='ArrowLeft'?-40:0;cy+=e.key==='ArrowDown'?30:e.key==='ArrowUp'?-30:0;display();}});
  svg.addEventListener('pointerdown',e=>{moved=false;if(zoom===1||e.button!==0)return;drag={x:e.clientX,y:e.clientY,cx,cy};svg.setPointerCapture(e.pointerId);});
  svg.addEventListener('pointermove',e=>{if(!drag)return;const dx=e.clientX-drag.x,dy=e.clientY-drag.y;moved ||= Math.abs(dx)+Math.abs(dy)>5;cx=drag.cx-dx*900/zoom/svg.clientWidth;cy=drag.cy-dy*410/zoom/svg.clientHeight;display();});
  // Pointer capture retargets a zoomed tap to the SVG. Hit-test the original
  // country on release, while ensuring a drag never selects an accidental peer.
  svg.addEventListener('pointerup',e=>{if(drag&&!moved){const target=document.elementFromPoint(e.clientX,e.clientY)?.closest('[data-map-country]');if(target&&svg.contains(target))select(target.dataset.mapCountry);}drag=null;});
  for(const event of ['pointercancel','lostpointercapture'])svg.addEventListener(event,()=>{drag=null;});
  if(selected||d.countries.length)select(selected||d.countries.slice().sort((a,b)=>b.count-a.count)[0].code);else readout.textContent='No country selected. Tap a country to inspect this observation.';
  display();
  const expand=root.closest('.ex-panel')?.querySelector('[data-expand-node-map]');if(expand)expand.onclick=()=>{
    const dialog=document.createElement('dialog');dialog.className='ex-node-dialog';dialog.dataset.mapDetail=root.closest('[data-map-detail]')?.dataset.mapDetail||'overview';dialog.setAttribute('aria-labelledby','node-map-dialog-title');dialog.innerHTML='<div class="ex-node-dialog-head"><div><h2 id="node-map-dialog-title">Atho around the world</h2><p>Updates every minute · no individual IPs published</p></div><button type="button" class="ex-control" data-close-node-map>Close map</button></div><div class="ex-node-map"></div>';document.body.append(dialog);paint(dialog.querySelector('.ex-node-map'),world,lastSnapshot||d,Date.now()/1000-(lastSnapshot||d).observed_at>120);dialog.querySelector('[data-close-node-map]').onclick=()=>dialog.close();dialog.addEventListener('close',()=>{dialog.remove();document.body.classList.remove('ex-node-map-open');if(expand.isConnected)expand.focus();},{once:true});document.body.classList.add('ex-node-map-open');dialog.showModal();
  };
}
