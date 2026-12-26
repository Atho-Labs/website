// Secrets, canonical signing and vault keys live only in this dedicated worker.
// No telemetry, remote scripts, server key derivation, or automatic approvals.
import init, { Engine } from './engine/atho_web_wallet.js';
import {createWalletTransport} from './network.mjs';
import {WalletStorage,storageError} from './storage.mjs';
import {checkPaymentInputs,paymentKnown,deliverPayment} from './payment-network.mjs';

let engine, config, selected, active = false, pub, prepared, snapshot, busy = false;
let headers = [], knownAddresses = new Map(), derivedTo=[[0,0],[0,0]], pendingActivation;
const storage=new WalletStorage();
let releaseSession, sessionLock, sessionStarted=false;
let transport;
let sendFailures=0,sendRetryAt=0;
function authorizedCore(op,data){
  if(!pub?.sendProtected)return core(op,data);
  if(Date.now()<sendRetryAt)fail(`Please wait ${Math.ceil((sendRetryAt-Date.now())/1000)} seconds before retrying the send passphrase.`,'send_cooldown');
  if(!data.send_password)fail('Enter the separate send passphrase.','send_passphrase_required');
  try{const result=core(op,data);sendFailures=0;sendRetryAt=0;return result;}
  catch(error){if(String(error).includes('Wrong send passphrase')){sendFailures=Math.min(6,sendFailures+1);sendRetryAt=Date.now()+Math.min(300000,10000*2**(sendFailures-1));fail('Wrong send passphrase or damaged signing payload. No wallet data was deleted. Wait before retrying.','send_passphrase_wrong');}throw error;}
  finally{data.send_password='';}
}
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const progress = (stage, done, total) => postMessage({progress: {stage, done, total}});
const core = (op, data = {}) => JSON.parse(engine.call(op, JSON.stringify(data)));
const chunks = (rows, size) => Array.from({length: Math.ceil(rows.length / size)}, (_, i) => rows.slice(i * size, (i + 1) * size));
function fail(message, code = 'wallet_error') { const e = new Error(message); e.code = code; throw e; }

async function acquireSession() {
  if(releaseSession)return;
  if(!navigator.locks)fail('This browser lacks safe cross-tab wallet locks. Please use a current Chrome, Firefox, Edge or Safari.');
  await new Promise((resolve,reject)=>{
    sessionLock=navigator.locks.request('atho-webwallet-signing-v1',{mode:'exclusive',ifAvailable:true},async lock=>{
      if(!lock){reject(new Error('An Atho wallet is already unlocked in another tab. Lock it there first.'));return;}
      await new Promise(release=>{releaseSession=release;resolve();});
    }).catch(reject);
  });
}

const db=()=>storage.open();
const read=(store,key)=>storage.read(store,key);
async function allVaults() {
  const handle = await db();
  return new Promise((resolve, reject) => { const request = handle.transaction('vaults').objectStore('vaults').getAll(); request.onsuccess = () => resolve(request.result.map(e => e.metadata)); request.onerror = () => reject(new Error('Could not read saved wallets.')); });
}
const write=(store,key,value,mustExist=false)=>storage.write(store,key,value,mustExist);
async function saveSigned(result) {
  await storage.savePayment(pub.id,result.envelope,result.outbox);
}
async function remove(store,key) {
  const handle=await db(); await new Promise((resolve,reject)=>{const tx=handle.transaction(store,'readwrite');tx.objectStore(store).delete(key);tx.oncomplete=resolve;tx.onabort=tx.onerror=()=>reject(new Error('Could not update browser storage.'));});
}
async function persist() { const e=core('seal').envelope; await write('vaults',e.metadata.id,e,true); return e; }
async function cacheProof(key,proof){
  const handle=await db();const size=new TextEncoder().encode(JSON.stringify(proof)).length;
  if(size>2*1024*1024)return;
  await new Promise((resolve,reject)=>{const tx=handle.transaction('proofs','readwrite'),store=tx.objectStore('proofs');store.put({proof,size,used:Date.now()},key);const request=store.openCursor();let bytes=0;const entries=[];request.onsuccess=()=>{const c=request.result;if(c){if(!Number.isSafeInteger(c.value.size)||c.value.size<0||c.value.size>2*1024*1024)c.delete();else{bytes+=c.value.size;entries.push({key:c.key,size:c.value.size,used:c.value.used||0});}c.continue();}else{entries.sort((a,b)=>a.used-b.used);while(bytes>8*1024*1024||entries.length>128){const old=entries.shift();bytes-=old.size;store.delete(old.key);}}};tx.oncomplete=resolve;tx.onabort=tx.onerror=()=>reject(new Error('Could not update the public proof cache.'));});
}

async function api(path,body){
  try{return await transport(path,body);}catch(error){
    if(error.code==='testnet_offline')fail('Public testnet is currently offline. Run a private testnet with Atho-Core.','testnet_offline');
    if(error.code==='stale_network_data')fail('The available endpoints report delayed blocks. Sending is paused until fresh verified data is available.','stale_network_data');
    const message=friendly(error.code);fail(typeof message==='string'?message:'The network request failed safely. Saved payments are retained.',error.code);
  }
}
function friendly(code) {return ({gateway_not_configured:'This preview server has no wallet gateway. Restart runweb.py, or open the wallet preview on port 8083.',invalid_response:'The wallet gateway returned invalid data. Your keys and saved balance are unchanged.',network_not_configured:'This network is not connected yet. You can manage a local wallet, but sending is unavailable.',wallet_api_disabled:'Transaction relay is disabled on this endpoint.',node_not_synced:'The endpoint is still synchronizing. Please wait.',stale_wallet_snapshot:'The network changed during the scan. Retrying a fresh snapshot.',rate_limited:'The endpoint is busy. Please wait a moment.',network_unavailable:'The network endpoint is unavailable.',not_found:'The requested transaction was not found.'})[code]||'The wallet connection was interrupted. Reconnecting safely; saved payments are retained.';}

async function identity() {
  const [network,status,capabilities] = await Promise.all([api('/network'),api('/status'),api('/capabilities')]);
  if(network.genesis_hash!==config.genesis)fail('Wrong genesis identity.');
  if(!capabilities.wallet_sync_snapshot||!capabilities.transaction_merkle_proofs||!capabilities.canonical_header_batches)fail('This endpoint does not support verified light-wallet synchronization.');
  if(!status.chain_synced)fail('The endpoint is still synchronizing. Sending is paused.');
  return {status,capabilities};
}
async function syncHeaders() {
  const target=await api('/tip');
  if(!Number.isSafeInteger(target.height)||target.height<0||target.height>=250000)fail('Network header range exceeds browser limits.');
  if(headers.length){const verified=core('tip');if(verified.height===target.height&&verified.hash===target.hash)return verified;}
  if(!headers.length) {
    const cached=await read('headers',selected);
    if(cached&&Array.isArray(cached)&&cached.length<=target.height&&cached.every(s=>typeof s==='string'&&s.length===662))headers=cached;
    core('headers_begin',{reset:true});
    try {for(const batch of chunks(headers,512)) core('headers_append',{headers:batch,now:Math.floor(Date.now()/1000)});}catch{headers=[];core('headers_begin',{reset:true});}
  } else {
    const local=core('tip');
    if(target.height<local.height)fail('Endpoint is behind the last verified chain. Sending is paused.');
    if(target.height===local.height&&target.hash!==local.hash){headers=[];core('headers_begin',{reset:true});}
    else if(headers.length!==local.height){
      // An interrupted download has a verified-but-uncommitted prefix. Replay
      // it before resuming; do not skip headers that the candidate no longer has.
      core('headers_begin',{reset:true});
      try{for(const batch of chunks(headers,512))core('headers_append',{headers:batch,now:Math.floor(Date.now()/1000)});}
      catch(error){headers=[];await remove('headers',selected);throw error;}
    }else core('headers_begin',{reset:false});
  }
  const prefix=headers.length;
  let from=prefix+1;
  while(from<=target.height) {
    const data=await api(`/headers?from=${from}&count=${Math.min(512,target.height-from+1)}`);
    const rows=data.headers;
    if(!Array.isArray(rows)||!rows.length||rows.length>512||rows[0].height!==from)fail('Incomplete header response.');
    const raw=rows.map(h=>h.raw_header_hex);
    try{core('headers_append',{headers:raw,now:Math.floor(Date.now()/1000)});}catch(error){headers=[];await remove('headers',selected);throw error;}
    headers.push(...raw);from+=rows.length;
    progress('Verifying headers',Math.min(from-1,target.height),target.height);
  }
  let verified;
  try{verified=core('headers_finish',{tip:target.hash});}catch(error){headers=[];await remove('headers',selected);throw error;}
  await write('headers',selected,headers);
  return verified;
}

async function deriveTo(ranges) {
  for(let p=0;p<2;p++)for(let k=0;k<2;k++){
    if(!pub.addresses[p])continue;
    if(!Number.isInteger(ranges[p][k])||ranges[p][k]<0||ranges[p][k]>5000)fail('Invalid address recovery range.');
    for(let start=derivedTo[p][k];start<ranges[p][k];start+=8){
      const batch=core('derive',{profile:p,kind:k,start,count:Math.min(8,ranges[p][k]-start)}).addresses;
      for(const a of batch)knownAddresses.set(a.address,a);
      derivedTo[p][k]=start+batch.length;
      progress('Discovering addresses',start+batch.length,ranges[p][k]);
      await sleep(0);
    }
  }
}
async function scan(tip,ranges) {
  const addresses=[...knownAddresses.values()].filter(a=>a.index<ranges[a.profile==='lattice'?0:1][a.kind==='receive'?0:1]).map(a=>a.address);
  const utxos=new Map(),history=new Map(),used=new Set();let fingerprint;
  for(const [batchIndex,batch] of chunks(addresses,64).entries()){
    let cursor=0;
    do {
      const request={addresses:batch,min_confirmations:6,address_limit:batch.length,result_limit:128,result_cursor:cursor,expected_tip_hash:tip.hash};
      if(fingerprint)request.expected_mempool_fingerprint=fingerprint;
      const data=await api('/wallet/sync',request);
      if(data.snapshot?.tip_hash!==tip.hash||data.snapshot.height!==tip.height||fingerprint&&data.snapshot.mempool_fingerprint!==fingerprint)fail('Wallet scan snapshot changed.','stale_wallet_snapshot');
      fingerprint=data.snapshot.mempool_fingerprint;
      if(!/^[0-9a-f]{64}$/.test(fingerprint||''))fail('Invalid wallet snapshot fingerprint.');
      for(const address of data.used_addresses||[])if(batch.includes(address))used.add(address);else fail('Unrequested address in wallet scan.');
      for(const u of data.utxos||[]){if(!knownAddresses.has(u.address))fail('Unexpected owner in wallet scan.');const key=`${u.txid}:${u.vout}`;if(utxos.has(key))fail('Duplicate outpoint in wallet scan.');utxos.set(key,u);}
      for(const row of data.activity||[]){
        if(!/^[0-9a-f]{96}$/.test(row.txid)||!/^[-]?[0-9]{1,40}$/.test(row.amount_atoms||''))fail('Invalid indexed activity.');
        if(!['sent','received','mined'].includes(row.kind)||typeof row.pending!=='boolean'||!Number.isSafeInteger(row.confirmations)||row.confirmations<0)fail('Invalid indexed activity status.');
        row.fee_atoms=typeof row.fee_atoms==='string'&&/^[0-9]{1,20}$/.test(row.fee_atoms)?row.fee_atoms:Number.isSafeInteger(row.fee_atoms)&&row.fee_atoms>=0?String(row.fee_atoms):null;
        if(!Number.isSafeInteger(row.timestamp_unix)||row.timestamp_unix<0||row.timestamp_unix>32503680000)row.timestamp_unix=null;
        for(const key of ['wallet_addresses','external_output_addresses'])row[key]=Array.isArray(row[key])?row[key].filter(a=>typeof a==='string'&&a.length===53).slice(0,256):[];
        const old=history.get(row.txid);
        if(old){if(old.batches.has(batchIndex))continue;old.batches.add(batchIndex);old.amount_atoms=(BigInt(old.amount_atoms)+BigInt(row.amount_atoms)).toString();old.kind=BigInt(old.amount_atoms)<0n?'sent':old.kind==='mined'?'mined':'received';old.wallet_addresses=[...new Set([...(old.wallet_addresses||[]),...(row.wallet_addresses||[])])];old.external_output_addresses=[...new Set([...(old.external_output_addresses||[]),...(row.external_output_addresses||[])])];}
        else history.set(row.txid,{...row,batches:new Set([batchIndex])});
      }
      if(utxos.size>4096||history.size>4096)fail('Wallet inventory exceeds browser limits. Use a native wallet.');
      const next=data.pagination?.next_result_cursor;
      if(next!=null&&(!Number.isSafeInteger(next)||next<=cursor||next>100000))fail('Invalid wallet scan pagination.');
      cursor=next;
    }while(cursor!=null);
    progress('Scanning wallet',Math.min((batchIndex+1)*64,addresses.length),addresses.length);
  }
  const activity=[...history.values()].map(row=>{row.external_output_addresses=row.external_output_addresses.filter(a=>!knownAddresses.has(a));row.self_transfer=row.kind==='sent'&&!row.external_output_addresses.length;return row;});
  return {utxos:[...utxos.values()],history:activity.sort((a,b)=>(b.timestamp_unix||0)-(a.timestamp_unix||0)).slice(0,100),used:[...used],fingerprint};
}
async function sync(recoveryLimit) {
  if(!active)fail('Unlock the wallet first.');
  if(await read('outbox',pub.id))prepared=null;
  progress('Connecting',0,1);
  const {status,capabilities}=await identity();
  const tip=await syncHeaders();
  // The zero-issuance genesis can wait for activation without being an outage.
  // Ordinary chain tips retain the existing freshness gate for sending.
  const stale=tip.height>0&&tip.timestamp+600<Date.now()/1000;
  let ranges=pub.scanTo.map((row,p)=>row.map((n,k)=>Math.max(n,pub.next[p][k])));
  if(recoveryLimit){if(![100,200,500,1000,5000].includes(recoveryLimit))fail('Choose a supported recovery range.');ranges=[[recoveryLimit,recoveryLimit],[recoveryLimit,recoveryLimit]];}
  ranges=ranges.map(r=>r.map(n=>Math.min(5000,n)));
  let result;
  for(let discovery=0;discovery<32;discovery++){
    await deriveTo(ranges);result=await scan(tip,ranges);
    if(recoveryLimit)break;
    const expanded=ranges.map(row=>row.slice());
    for(const address of result.used){const a=knownAddresses.get(address);const p=a.profile==='lattice'?0:1;const k=a.kind==='receive'?0:1;expanded[p][k]=Math.min(5000,Math.max(expanded[p][k],a.index+6));}
    if(JSON.stringify(expanded)===JSON.stringify(ranges))break;
    ranges=expanded;
    if(discovery===31)fail('More wallet discovery is needed. Run a bounded recovery scan.');
  }
  const usage=core('mark_used',{addresses:result.used});pub=usage.public;
  const confirmed=result.utxos.filter(u=>Number.isSafeInteger(u.created_height)&&u.created_height<=tip.height);
  for(const [index,u]of confirmed.entries()){
    if(!/^[0-9a-f]{96}$/.test(u.txid))fail('Invalid output transaction ID.');
    if(!core('proof_known',{txid:u.txid}).known){
      const key=`${selected}:${u.txid}`;let proof=(await read('proofs',key))?.proof;
      if(proof){try{core('proof',{txid:u.txid,proof});}catch{proof=null;await remove('proofs',key);}}
      if(!proof){proof=await api(`/tx/${u.txid}/proof`);core('proof',{txid:u.txid,proof});await cacheProof(key,proof);}
    }
    progress('Verifying received outputs',index+1,confirmed.length);
  }
  const balances=core('inventory',{tip:tip.hash,utxos:confirmed});
  const unconfirmed=result.history.filter(t=>t.pending&&t.kind==='received').reduce((a,t)=>a+BigInt(t.amount_atoms||'0'),0n);
  // Confirmed does not imply spendable: six-confirmation policy and coinbase
  // maturity still apply. Include these verified locked funds in Pending.
  const waiting=BigInt(balances.confirmed||balances.available)-BigInt(balances.available);
  if(waiting<0n)fail('Verified balance totals are inconsistent.');
  const pending=unconfirmed+waiting;
  await persist();
  snapshot={...balances,pending:pending.toString(),history:result.history,tip,public:pub,stale,warning:stale?`Wallet verified through block #${tip.height.toLocaleString()}. The network tip is ${Math.floor((Date.now()/1000-tip.timestamp)/60)} minutes old; sending is paused until fresh blocks arrive.`:'',relay:!stale&&capabilities.transaction_broadcast===true&&status.api?.wallet_enabled===true,scanned:knownAddresses.size,scanRanges:ranges,updated:Date.now(),outbox:!!await read('outbox',pub.id)};
  return snapshot;
}

async function checkInputs(review) {
  if(!snapshot||snapshot.tip.hash!==review.tip)fail('Review this payment again.','review_expired');
  const height=snapshot.tip.height,ancestor=headers[height-1];
  await checkPaymentInputs(review,{api,verifyTip:async()=>{
    await identity();const tip=await syncHeaders();
    // Normal extensions are allowed; reorgs must get a new wallet review.
    if(tip.height<height||headers[height-1]!==ancestor)fail('The reviewed chain reorganized. Sync and review again.','review_expired');
    return tip.hash;
  }});
}
async function broadcast(bundle) {
  return deliverPayment(bundle,{api,progress,complete:async()=>{await remove('outbox',pub.id);snapshot=null;prepared=null;}});
}

async function operate(op,data) {
  if(op==='init'){
    if(!globalThis.isSecureContext||!globalThis.crypto?.getRandomValues)fail('Use HTTPS or localhost in a browser with secure randomness.');
    await init();selected=data.network;engine=new Engine(selected);config=core('config');transport=createWalletTransport({network:selected,genesis:config.genesis});await db();return {config,vaults:await allVaults()};
  }
  if(!engine)fail('Wallet engine is not ready.');
  if(op==='list')return allVaults();
  if(op==='create'||op==='restore'){
    await acquireSession();
    const result=core(op,data);data.password='';data.phrase='';data.passphrase='';
    sessionStarted=true;
    if(op==='restore'){pendingActivation=result;await write('vaults',result.public.id,result.envelope);pub=result.public;active=true;pendingActivation=null;}
    return result;
  }
  if(op==='confirm_backup'){
    const result=pendingActivation||core('confirm_backup',data);pendingActivation=result;
    await write('vaults',result.public.id,result.envelope);pub=result.public;active=true;pendingActivation=null;return result;
  }
  if(op==='unlock'){
    await acquireSession();
    const e=await read('vaults',data.id);if(!e)fail('Saved wallet was not found.');
    pub=core('unlock',{password:data.password,envelope:e});data.password='';active=true;sessionStarted=true;return pub;
  }
  if(op==='import_backup'){
    await acquireSession();
    if(typeof data.text!=='string'||data.text.length>9*1024*1024)fail('Invalid backup file size.');
    let e;try{e=JSON.parse(data.text);}catch{fail('Invalid encrypted wallet backup.');}
    if(e?.metadata?.id&&await read('vaults',e.metadata.id))fail('This wallet is already saved. Unlock it instead; importing an older backup must not overwrite its counters or pending payments.');
    pub=core('unlock',{password:data.password,envelope:e});data.password='';data.text='';
    await write('vaults',pub.id,e);active=true;sessionStarted=true;return pub;
  }
  if(!active)fail('Wallet is locked.');
  // Never resurrect a wallet after its site data was deliberately removed.
  if(!await read('vaults',pub.id))throw storageError(true);
  if(op==='sync'||op==='recover'){
    if(prepared)fail('Finish or cancel the payment review before syncing.');
    if(op==='recover'&&pub.sendProtected){authorizedCore('discover',data);await persist();}
    for(let attempt=0;attempt<2;attempt++){try{return await sync(op==='recover'?data.limit:null);}catch(error){if(attempt||error.code!=='stale_wallet_snapshot')throw error;await sleep(500);}}
  }
  if(op==='prepare'){
    if(await read('outbox',pub.id))fail('Reconcile the saved payment before creating another.');
    if(!snapshot||!snapshot.relay||Date.now()-snapshot.updated>90000)fail('A fresh verified wallet and enabled relay are required. Sync first.');
    prepared=authorizedCore('prepare',{...data,now:Math.floor(Date.now()/1000)});return prepared;
  }
  if(op==='approve'){
    if(!prepared||prepared.id!==data.id)fail('Review this payment again.');
    await checkInputs(prepared);
    progress('Signing locally',0,prepared.parts);
    const signed=authorizedCore('sign',{id:data.id,send_password:data.send_password});data.send_password='';
    await saveSigned(signed);prepared=null;
    try{return await broadcast(signed.bundle);}catch(error){error.code='payment_saved';throw error;}
  }
  if(op==='resume'){
    const e=await read('outbox',pub.id);if(!e)fail('There is no saved pending payment.');
    await identity();const bundle=authorizedCore('open_outbox',{envelope:e,send_password:data.send_password});data.send_password='';return broadcast(bundle);
  }
  if(op==='reconcile'){
    const e=await read('outbox',pub.id);if(!e)return {complete:true,txids:[]};
    await identity();const bundle=authorizedCore('open_outbox',{envelope:e,send_password:data.send_password});data.send_password='';
    let known=0;for(const part of bundle.parts)if(await paymentKnown(part,api))known++;
    const complete=known===bundle.parts.length;
    if(complete){await remove('outbox',pub.id);snapshot=null;prepared=null;}
    return {complete,known,total:bundle.parts.length,txids:bundle.parts.map(part=>part.txid)};
  }
  if(op==='cancel_draft'){prepared=null;return core(op);}
  if(op==='pending_status')return {pending:!!await read('outbox',pub.id)};
  if(op==='generate'){const result=authorizedCore(op,data);await write('vaults',pub.id,result.envelope,true);pub=core('public');return result.address;}
  if(op==='backup')return read('vaults',pub.id);
  if(op==='reveal')return authorizedCore('reveal',data);
  if(op==='configure_send'){
    if(prepared||await read('outbox',pub.id))fail('Finish the payment review or reconcile the saved payment before changing send protection.');
    const result=pub.sendProtected?authorizedCore(op,data):core(op,data);
    await write('vaults',pub.id,result.envelope,true);pub=result.public;snapshot=null;knownAddresses.clear();derivedTo=[[0,0],[0,0]];return pub;
  }
  if(op==='change_password'){
    if(await read('outbox',pub.id))fail('Reconcile the saved payment before changing the vault password.');
    const result=authorizedCore(op,data);
    await write('vaults',pub.id,result.envelope,true);
    return {ok:true};
  }
  if(op==='forget'){
    core('authenticate',{password:data.password});
    if(await read('outbox',pub.id))fail('A payment is still pending. Reconcile it before removing the wallet.');
    await remove('vaults',pub.id);active=false;sessionStarted=false;engine?.free();engine=null;pub=null;prepared=null;snapshot=null;knownAddresses.clear();derivedTo=[[0,0],[0,0]];releaseSession?.();releaseSession=null;return {ok:true};
  }
  if(op==='derive'&&pub.sendProtected&&data.send_password){const result=authorizedCore(op,data);await persist();return result;}
  if(['derive','validate_address','payment_uri','parse_uri','qr','public'].includes(op))return core(op,data);
  fail('Unsupported wallet action.');
}

onmessage = async ({data:message}) => {
  const {id,op,data={}}=message;
  // Release explicitly before the UI replaces this worker. Termination alone can
  // leave a just-closed session's Web Lock pending during a network switch.
  if(op==='shutdown'){active=false;releaseSession?.();releaseSession=null;await sessionLock;postMessage({id,result:{ok:true}});return;}
  if(busy){
    // Pure public formatting operations can run while a sync awaits I/O. JS and
    // WASM remain single-threaded; neither signing nor secret access is allowed.
    if(active&&['qr','payment_uri','parse_uri','validate_address'].includes(op)){
      try{postMessage({id,result:core(op,data)});}catch{postMessage({id,error:{message:'Could not format this public payment request.',code:'wallet_error'}});}return;
    }
    postMessage({id,error:{message:'The wallet is busy. Please wait for the current operation.',code:'wallet_busy'}});return;
  }
  busy=true;
  try{const result=await operate(op,data);postMessage({id,result});}
  catch(error){
    if(['wallet_storage_lost','wallet_storage_unavailable'].includes(error.code)&&active){active=false;sessionStarted=false;engine?.free();engine=null;pub=null;prepared=null;snapshot=null;knownAddresses.clear();derivedTo=[[0,0],[0,0]];}
    // A failed import/persist must not leave a half-open signer that prevents a
    // safe retry. No signed payment exists in these onboarding operations.
    if(!active&&['create','restore','unlock','import_backup'].includes(op)){
      engine?.free();engine=new Engine(selected);pub=null;pendingActivation=null;
      sessionStarted=false;knownAddresses.clear();derivedTo=[[0,0],[0,0]];
    }
    if(!sessionStarted){releaseSession?.();releaseSession=null;}
    postMessage({id,error:{message:typeof error==='string'?error:error.message||'Wallet operation failed safely.',code:error.code||'wallet_error'}});
  }
  finally{busy=false;for(const key of ['password','old','phrase','passphrase','text','send_password','new_send_password'])if(typeof data[key]==='string')data[key]='';}
};
