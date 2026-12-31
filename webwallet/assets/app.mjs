import {parseAmount,formatAtoms,decimalAtoms,groupInput} from './amounts.mjs';
import {connectionState,paymentBlockReason} from './wallet-state.mjs';
import {storageProtection,RECOVERY_COPY} from './browser-storage.mjs';
import {createQRScanner} from './qr-scanner.mjs';
import {walletHostDecision} from './host-migration.mjs';

const $=id=>document.getElementById(id);
const app=$('app'),modal=$('modal'),modalBody=$('modal-body');
let worker,sequence=0,generation=0,requests=new Map(),busy=false,quietTask=false,syncTask=false,syncFailures=0,pollTimer,toastTimer,backgroundTimer,lastActivity=Date.now(),hiddenAt=0,qrURL,modalCleanup,syncProgress;
let syncDone,queuedAction=false;
let storageStatus={protected:false,supported:true};
async function checkStorageProtection(request=false){storageStatus=await storageProtection(request);if(state.wallet&&state.page==='settings')renderSettings();return storageStatus;}
const state={network:'mainnet',vaults:[],wallet:null,snapshot:null,error:'',page:'home',welcome:'create',creation:null,send:{amount:'',address:'',inclusive:false,review:null},receiveProfile:0,receiveAddress:null};
// Default to mainnet without migrating or removing saved testnet vaults.
let lockSeconds=300;try{const saved=Number(localStorage.getItem('atho-web-lock-seconds'));if([60,300,900].includes(saved))lockSeconds=saved;}catch{}
let setupActive=false,setupInput;
function clearSetup(){if(setupInput)for(const key of ['phrase','passphrase','password','send_password'])setupInput[key]='';setupInput=null;setupActive=false;}
const events=[];
const EVENT_NAMES=new Set(['engine_ready','wallet_opened','network_changed','sync_verified','sync_paused','operation_failed','payment_accepted','wallet_locked']);
function recordEvent(event){if(!EVENT_NAMES.has(event))return;const item={time:new Date().toISOString(),event,network:state.network};if(events.at(-1)?.event===event&&events.at(-1)?.network===item.network)return;events.push(item);if(events.length>5)events.shift();}
function diagnosticText(){return JSON.stringify({format:'atho-webwallet-diagnostics-v1',version:document.querySelector('meta[name="application-version"]')?.content||'unknown',events:events.slice()},null,2);}
function diagnosticDialog(){openModal('Diagnostic log',el('div',{class:'stack'},el('p',{class:'hint'},'Last five major events in this tab. Review before sharing. No wallet identifiers or secrets are included.'),el('pre',{class:'diagnostic-log'},diagnosticText()),button('Copy log',()=>copyText(diagnosticText()),'','copy'),button('Download log',()=>downloadFile(new Blob([diagnosticText()],{type:'application/json'}),'atho-wallet-diagnostics.json'),'','download')));}

function el(tag,attrs={},...children){const node=document.createElement(tag);for(const[key,value]of Object.entries(attrs)){if(key.startsWith('on'))node.addEventListener(key.slice(2),value);else if(key==='class')node.className=value;else if(key==='value')node.value=value;else if(key==='spellcheck')node.setAttribute(key,String(value));else if(typeof value==='boolean'){if(value)node.setAttribute(key,'');}else if(value!=null)node.setAttribute(key,String(value));}for(const child of children.flat(Infinity)){if(child!=null&&child!==false)node.append(child instanceof Node?child:document.createTextNode(String(child)));}return node;}
function icon(name){const map={send:[['path',{d:'M5 19 19 5M5 5h14v14'}]],receive:[['path',{d:'M19 5 5 19M5 5v14h14'}]],lock:[['rect',{x:5,y:10,width:14,height:11,rx:3}],['path',{d:'M8 10V7a4 4 0 0 1 8 0v3M12 14v3'}]],copy:[['rect',{x:8,y:8,width:12,height:13,rx:2}],['path',{d:'M16 8V4a1 1 0 0 0-1-1H4a1 1 0 0 0-1 1v12a1 1 0 0 0 1 1h4'}]],close:[['path',{d:'m6 6 12 12M18 6 6 18'}]],check:[['path',{d:'m5 12 4 4L19 6'}]],plus:[['path',{d:'M12 5v14M5 12h14'}]],scan:[['path',{d:'M8 3H3v5M16 3h5v5M3 16v5h5M21 16v5h-5M4 12h16'}]],download:[['path',{d:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5'}]],share:[['circle',{cx:18,cy:5,r:3}],['circle',{cx:6,cy:12,r:3}],['circle',{cx:18,cy:19,r:3}],['path',{d:'m8.6 10.5 6.8-4M8.6 13.5l6.8 4'}]],wallet:[['rect',{x:3,y:5,width:18,height:15,rx:3}],['path',{d:'M18 5V3H6a3 3 0 0 0 0 6h15M17 12h4v5h-4a2.5 2.5 0 0 1 0-5Z'}]],shield:[['path',{d:'m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6l8-3Z'}],['path',{d:'m8 12 3 3 5-6'}]],history:[['path',{d:'M4 5v5h5M4.3 9A8 8 0 1 1 4 15M12 7v5l3 2'}]],eye:[['path',{d:'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z'}],['circle',{cx:12,cy:12,r:3}]],backspace:[['path',{d:'m8 5-6 7 6 7h13V5H8Zm4 4 6 6m0-6-6 6'}]],paste:[['rect',{x:5,y:5,width:14,height:16,rx:2}],['rect',{x:9,y:2,width:6,height:5,rx:1}],['path',{d:'M9 12h6M9 16h6'}]]};const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');for(const[tag,attrs]of map[name]||map.wallet){const part=document.createElementNS(svg.namespaceURI,tag);for(const[k,v]of Object.entries(attrs))part.setAttribute(k,String(v));svg.append(part);}return svg;}
const button=(text,action,kind='',symbol)=>el('button',{type:'button',class:kind,onclick:action},symbol?icon(symbol):null,text);
const label=(text,input)=>el('label',{},text,input);
function toast(text){$('notice').textContent=text;$('notice').hidden=false;clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('notice').hidden=true,4500);}
function showProgress(stage='Working locally',done,total){$('progress').hidden=false;$('progress-title').textContent=stage;$('progress-detail').textContent=total?`${Math.min(done,total).toLocaleString()} of ${total.toLocaleString()}`:'Keep this tab open. You can lock to cancel before broadcast.';const meter=$('progress-meter');if(total){meter.max=total;meter.value=Math.min(done,total);}else meter.removeAttribute('value');}
async function task(stage,fn,errorTarget,quiet=false){
  // A periodic read must not reject an otherwise valid user payment action.
  // Wait for that read, then re-check the current wallet/session before work.
  if(busy&&syncTask&&stage!=='Synchronizing wallet'){
    if(queuedAction)return;
    const token=generation,page=state.page;queuedAction=true;
    try{await syncDone;}finally{queuedAction=false;}
    if(token!==generation||page!==state.page)throw Object.assign(new Error('Wallet session closed.'),{code:'session_closed'});
  }
  if(busy){if(errorTarget)errorTarget.textContent='Please wait for the current operation.';return;}
  busy=true;quietTask=quiet;syncTask=stage==='Synchronizing wallet';let finishSync;
  updateRefreshControl();
  if(syncTask)syncDone=new Promise(resolve=>finishSync=resolve);
  if(!quiet)showProgress(stage);
  const controls=quiet||syncTask?[]:[...app.querySelectorAll('button,input,textarea,select')].map(n=>[n,n.disabled]);
  for(const[n]of controls)n.disabled=true;
  try{return await fn();}catch(error){if(error.code!=='session_closed'){recordEvent('operation_failed');if(errorTarget)errorTarget.textContent=error.message;else if(!quiet)toast(error.message);}throw error;}
  finally{busy=false;quietTask=false;syncTask=false;$('progress').hidden=true;for(const[n,disabled]of controls)if(n.isConnected)n.disabled=disabled;updateRefreshControl();finishSync?.();}
}
function call(op,data={}){return new Promise((resolve,reject)=>{if(!worker)return reject(new Error('Wallet engine is not ready.'));const id=++sequence;requests.set(id,{resolve:result=>{if(op==='sync'||op==='recover')recordEvent(result.stale?'sync_paused':'sync_verified');if(op==='approve'||op==='resume')recordEvent('payment_accepted');resolve(result);},reject});worker.postMessage({id,op,data});});}
async function startWorker(){
  if(worker)await Promise.race([call('shutdown').catch(()=>{}),new Promise(resolve=>setTimeout(resolve,400))]);
  generation++;worker?.terminate();for(const request of requests.values()){const e=new Error('Wallet session closed.');e.code='session_closed';request.reject(e);}requests.clear();
  worker=new Worker('/webwallet/assets/worker.mjs',{type:'module',name:'Atho local signer'});
  worker.onmessage=({data})=>{if(data.progress){if(syncTask){syncProgress=data.progress;const detail=app.querySelector('[data-sync-detail]');if(detail&&!state.snapshot)detail.textContent=`${data.progress.stage}${data.progress.total>1?` · ${Math.min(data.progress.done,data.progress.total).toLocaleString()} / ${data.progress.total.toLocaleString()}`:''}`;}if(!quietTask)showProgress(data.progress.stage,data.progress.done,data.progress.total);return;}const request=requests.get(data.id);if(!request)return;requests.delete(data.id);if(data.error){const e=new Error(data.error.message);e.code=data.error.code;request.reject(e);if(state.wallet&&['wallet_storage_lost','wallet_storage_unavailable'].includes(e.code))setTimeout(()=>lock(e.message),0);}else request.resolve(data.result);};
  worker.onerror=()=>{for(const request of requests.values())request.reject(new Error('The local wallet engine stopped. Lock and reopen the wallet.'));requests.clear();};
  const result=await call('init',{network:state.network});state.vaults=result.vaults;$('network').value=state.network;
  $('explorer-link').href=`${['atho.io','www.atho.io','webwallet.atho.io'].includes(location.hostname)?'https://explorer.atho.io/':'/explore/'}?network=${state.network}`;
  $('network-banner').replaceChildren(state.network==='testnet'?'Public testnet is currently offline. ':'Mainnet · Your keys stay on this device.');
  if(state.network==='testnet')$('network-banner').append(el('a',{href:'https://github.com/Atho-Labs/Atho-Core',target:'_blank',rel:'noopener noreferrer'},'Run a private testnet with Atho-Core'));
  $('network-banner').classList.toggle('mainnet',state.network==='mainnet');recordEvent('engine_ready');return result;
}
function closeModal(){if(modal.open)modal.close();modalCleanup?.();modalCleanup=null;modalBody.replaceChildren();}
function openModal(title,content,cleanup){closeModal();$('modal-title').textContent=title;modalBody.replaceChildren(content);modalCleanup=cleanup;modal.showModal();}
$('modal-close').replaceChildren(icon('close'));$('modal-close').onclick=closeModal;modal.addEventListener('cancel',()=>{modalCleanup?.();modalCleanup=null;modalBody.replaceChildren();});
function errorBlock(){return el('div',{class:'form-error',role:'alert'});}
function clearSecrets(){clearSetup();state.savedPayment=false;state.creation=null;state.send={amount:'',address:'',inclusive:false,review:null};state.receiveAddress=null;closeModal();if(qrURL){URL.revokeObjectURL(qrURL);qrURL=null;}}
async function lock(message){recordEvent('wallet_locked');clearTimeout(pollTimer);state.wallet=null;state.snapshot=null;state.error='';clearSecrets();$('lock').hidden=true;$('idle-warning').hidden=true;app.replaceChildren(el('section',{class:'panel loading-state'},el('div',{class:'spinner'}),el('p',{},'Locking your wallet…')));try{await startWorker();welcome();if(message)toast(message);}catch(error){fatal(error.message);}}
$('lock').replaceChildren(icon('lock'));$('lock').onclick=()=>lock('Wallet locked. Encrypted pending payments remain saved.');
function fatal(message){app.replaceChildren(el('section',{class:'panel'},el('h1',{},'Wallet unavailable'),el('p',{class:'muted'},message),button('Try again',()=>boot(),'primary')));}
function security(){openModal('Security & privacy',el('div',{class:'security-copy'},
  el('p',{},el('strong',{},'Your recovery phrase and private keys stay in this browser. '),'Signing runs in a dedicated worker. Saved wallet data is encrypted with Argon2id (64 MiB, 3 passes) and AES-256-GCM. Use a long, unique password; 8 characters is the minimum, not a strength guarantee.'),
  el('p',{},el('strong',{},'A website is not a hardware wallet. '),'Malicious extensions, device malware or a compromised Atho website can steal secrets while you use the wallet. Same-origin pages share a security boundary. Use a verified native or offline wallet for substantial holdings.'),
  el('p',{},el('strong',{},'What is verified: '),'The wallet checks headers from the pinned genesis, proof of work, target changes, parent links and transaction/witness inclusion proofs. A proof does not prove that an output is still unspent. Current unspent state and history completeness depend on the indexed service. Failover improves availability, not independent quorum verification.'),
  el('p',{},el('strong',{},'Mainnet connections: '),'The hosted wallet uses fixed HTTPS gateways backed by validating mainnet nodes. Safe reads can fail over, but uncertain broadcasts are never automatically replayed. No passwords or recovery words are sent. HTTPS certificate checks are never disabled.'),
  el('p',{},RECOVERY_COPY),
  el('p',{},el('strong',{},'Local signing is not air-gapped. '),'Keys are generated and transactions are signed locally, but this is an online website. Browser isolation and encryption cannot protect an unlocked wallet from device malware, malicious extensions or compromised website code. For substantial holdings, use a separately verified native or offline signing workflow.'),
  el('p',{},'The endpoint sees queried public addresses and signed transactions. There are no analytics or third-party scripts in this wallet. Browser memory cannot be guaranteed securely erased.')));}
$('security-link').onclick=security;
$('diagnostics-link').onclick=diagnosticDialog;

function onboardingCard(content){
  const feature=(symbol,title,text)=>el('div',{class:'feature'},icon(symbol),el('div',{},el('strong',{},title),text));
  app.replaceChildren(el('div',{class:'welcome-grid'},el('section',{class:'welcome-copy'},el('div',{class:'eyebrow'},'Atho · Web Wallet Beta'),el('h1',{},'Your keys.',el('br'),el('span',{},'Your Atho.')),el('p',{},'A simpler way to pay. Your wallet, on your device.'),feature('shield','Local by design','No account. No server-held keys.'),feature('wallet','Two profiles, one wallet','Lattice + Hash, together by default.'),feature('lock','Protected in your browser','Encrypted storage and an offline recovery backup.')),el('section',{class:'panel welcome-form'},content)));
}
function avatar(id){
  // Public wallet identifier only; no assets, requests, key material or cache.
  let n=2166136261;for(const c of id)n=Math.imul(n^c.charCodeAt(0),16777619)>>>0;
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 48 48');svg.setAttribute('class','wallet-avatar');svg.setAttribute('aria-hidden','true');
  const palette=['#71c9ff','#bda2ff','#ffcb82','#89d4d0'];
  for(let y=0;y<5;y++)for(let x=0;x<3;x++){n=(Math.imul(n,1664525)+1013904223)>>>0;if(!(n&0x80000000))continue;for(const xx of x===2?[x]:[x,4-x]){const r=document.createElementNS(svg.namespaceURI,'rect');for(const[k,v]of Object.entries({x:9+xx*6,y:9+y*6,width:5,height:5,rx:1,fill:palette[n%4]}))r.setAttribute(k,v);svg.append(r);}}
  return svg;
}
function welcome(mode){
  document.body.classList.remove('wallet-open');
  document.body.classList.remove('wallet-flow');
  clearSetup();
  const vaults=state.vaults.filter(v=>v.network===state.network);
  state.welcome=mode||(vaults.length?'unlock':'start');
  if(state.welcome==='create')return passwordStep({words:12,scope:'both'},false);
  if(state.welcome==='restore')return importWords();
  const content=el('div',{class:'stack'},el('div',{class:'eyebrow'},state.network==='mainnet'?'Mainnet':'Testnet'),el('h2',{},vaults.length?'Welcome back':'Make it yours'));
  if(state.welcome==='unlock'&&vaults.length){
    const choice=el('select',{id:'vault-choice','aria-label':'Saved wallet'},vaults.map(v=>el('option',{value:v.id},v.name)));
    const mark=el('div',{class:'unlock-avatar'},avatar(vaults[0].id));choice.onchange=()=>mark.replaceChildren(avatar(choice.value));
    const password=el('input',{type:'password',name:'password',autocomplete:'current-password',required:true,placeholder:'Your wallet password'}),error=errorBlock();
    const form=el('form',{class:'stack'},mark,label('Saved wallet',choice),label('Password',password),error,el('button',{type:'submit',class:'primary'},'Unlock wallet'));
    form.onsubmit=e=>{e.preventDefault();if(busy)return;const pass=password.value;password.value='';task('Unlocking locally',async()=>activate(await call('unlock',{id:choice.value,password:pass})),error).catch(()=>{});};
    content.append(form,button('Add another wallet',()=>welcome('start'),'link-button'));
  }else{
    content.append(el('p',{class:'muted'},'Start fresh or bring your existing recovery phrase.'),button('Create wallet',()=>welcome('create'),'onboard-choice','plus'),button('Import wallet',()=>welcome('restore'),'onboard-choice','download'),el('p',{class:'hint'},'New wallets use 12 recovery words and both signature profiles. One receive address per profile to start.'));
    if(vaults.length)content.append(button('Back to saved wallets',()=>welcome('unlock'),'link-button'));
  }
  content.append(el('div',{class:'divider'}),button('Import encrypted backup',()=>importBackup(),'link-button'));
  onboardingCard(content);
}
function importWords(){
  setupActive=true;
  const length=el('select',{'aria-label':'Recovery phrase length'},[12,24,48].map(n=>el('option',{value:n},`${n} words`))),scope=el('select',{'aria-label':'Restore profiles'},[['both','Lattice + Hash'],['lattice','Lattice only'],['hash','Hash only']].map(([value,text])=>el('option',{value},text)));
  const grid=el('div',{class:'import-words'}),error=errorBlock();
  function fillGrid(values=[]){grid.replaceChildren(...Array.from({length:Number(length.value)},(_,i)=>label(String(i+1),el('input',{type:'text',name:`word-${i+1}`,'aria-label':`Recovery word ${i+1}`,value:values[i]||'',autocomplete:'off',autocapitalize:'none',spellcheck:false,required:true,maxlength:24}))));}
  length.onchange=()=>fillGrid();fillGrid();
  grid.addEventListener('paste',event=>{const words=event.clipboardData?.getData('text').trim().split(/\s+/);if(!words||words.length<2)return;event.preventDefault();if(![12,24,48].includes(words.length)){error.textContent='Paste a complete 12, 24 or 48-word phrase.';return;}length.value=String(words.length);fillGrid(words);error.textContent='';});
  const passphrase=el('input',{type:'password',autocomplete:'off',maxlength:256,placeholder:'Only if your original wallet used one'});
  const form=el('form',{class:'stack',autocomplete:'off'},el('div',{class:'eyebrow'},'Import · Recovery'),el('h2',{},'Your recovery words'),el('p',{class:'hint'},'Enter each word in order, or paste your complete phrase into the first field.'),label('Phrase length',length),grid,label('Restore profiles',scope),el('details',{},el('summary',{},'Seed passphrase (optional)'),label('Seed passphrase',passphrase),el('p',{class:'hint'},'Not your wallet password. Use only the passphrase used by the original wallet.')),error,el('button',{type:'submit',class:'primary'},'Continue'),button('Back',()=>welcome('start'),'link-button'));
  form.onsubmit=e=>{e.preventDefault();if(busy)return;const words=[...grid.querySelectorAll('input')].map(n=>n.value.trim().toLowerCase());if(words.some(w=>!w||!/^[a-z]+$/.test(w))){error.textContent='Enter one recovery word per field.';return;}const input={phrase:words.join(' '),passphrase:passphrase.value,scope:scope.value};for(const n of grid.querySelectorAll('input'))n.value='';passphrase.value='';passwordStep(input,true);};
  onboardingCard(form);
}
function passwordStep(input,restore){
  setupActive=true;setupInput=input;
  const name=el('input',{type:'text',maxlength:48,autocomplete:'off',placeholder:'My wallet'}),password=el('input',{type:'password',autocomplete:'new-password',minlength:8,maxlength:256,required:true,placeholder:'At least 8 characters'}),repeat=el('input',{type:'password',autocomplete:'new-password',minlength:8,maxlength:256,required:true,placeholder:'Repeat your password'}),ack=el('input',{type:'checkbox',required:true}),error=errorBlock();
  const protect=el('input',{type:'checkbox','aria-label':'Enable separate send passphrase'}),send=el('input',{type:'password',autocomplete:'new-password',minlength:12,maxlength:256}),confirmSend=el('input',{type:'password',autocomplete:'new-password',minlength:12,maxlength:256});
  const protection=el('div',{class:'stack send-protection-fields',hidden:true},label('Send passphrase',send),label('Confirm send passphrase',confirmSend),el('p',{class:'hint'},'Use at least 12 characters, preferably several random words, different from your vault password. It encrypts the signing secret separately. You will enter it to prepare a payment and again to approve signing; new address derivation also requires it. Existing receiving addresses work without it. This is not two-factor authentication. No automatic deletion. Save your recovery phrase offline.'));
  protect.onchange=()=>{protection.hidden=!protect.checked;send.required=confirmSend.required=protect.checked;if(!protect.checked)send.value=confirmSend.value='';};
  const form=el('form',{class:'stack'},el('div',{class:'eyebrow'},restore?'Import · Protection':'Create · Protection'),el('h2',{},'Protect your wallet'),el('p',{class:'hint'},'Your wallet is encrypted and saved in this browser. Clearing site data can remove this copy. Your offline recovery phrase lets you restore it—not your browser history or an Atho account. Use this spending wallet only for small amounts; prefer verified desktop or cold-wallet workflows for substantial holdings.'),label('Wallet name (optional)',name),label('Vault password',password),label('Confirm password',repeat),el('label',{class:'check'},ack,el('span',{},'I have read the ',el('a',{href:'/webwallet/education/',target:'_blank',rel:'noopener noreferrer'},'Web Wallet Education'),' and understand the risks. I am using a private, trusted device and will keep my recovery phrase offline.')),error,el('button',{type:'submit',class:'primary'},restore?'Restore wallet':'Create wallet'),button('Back',()=>{input.phrase='';input.passphrase='';welcome(restore?'restore':'start');},'link-button'));
  form.insertBefore(el('div',{class:'stack'},el('label',{class:'check'},protect,el('span',{},'Add a separate send passphrase (optional)')),protection),ack.closest('label'));
  form.onsubmit=e=>{e.preventDefault();if(busy)return;if(!ack.checked){error.textContent='Read Web Wallet Education and acknowledge the safety guidance before continuing.';return;}if(password.value!==repeat.value){error.textContent='The passwords do not match.';return;}if(protect.checked&&(send.value!==confirmSend.value||send.value===password.value||send.value.length<12)){error.textContent='Use matching send passphrases of at least 12 characters, different from your vault password.';return;}input.name=name.value.trim()||'My wallet';input.password=password.value;input.send_password=protect.checked?send.value:'';password.value=repeat.value=send.value=confirmSend.value='';task(restore?'Restoring locally':'Creating your wallet',async()=>{const result=await call(restore?'restore':'create',input);input.phrase='';input.passphrase='';input.password='';input.send_password='';if(restore)activate(result.public);else{state.creation=result;showBackup();}},error).catch(()=>{}).finally(()=>{input.password=input.send_password='';});};
  onboardingCard(form);
}
function showBackup(){
  const creation=state.creation;if(!creation)return;
  const checked=el('input',{type:'checkbox'}),next=button('I saved my recovery phrase',()=>showBackupQuiz(),'primary full');next.disabled=true;checked.onchange=()=>next.disabled=!checked.checked;
  app.replaceChildren(el('section',{class:'panel flow-panel'},el('div',{class:'eyebrow'},'Your recovery backup'),el('h1',{},'Write these words down'),el('p',{class:'muted'},'Anyone with this phrase can spend your coins. Save it offline, in this exact order. It cannot be recovered by Atho.'),el('div',{class:'notice-card'},'Do not photograph it, email it or enter it into another website.'),el('div',{class:'phrase-grid'},creation.phrase.split(' ').map((word,i)=>el('div',{class:'phrase-word'},el('small',{},i+1),word))),el('label',{class:'check'},checked,el('span',{},'I saved the phrase somewhere private and can recover it.')),el('div',{class:'bottom-action'},next),button('Cancel creation',()=>lock(),'back-button full')));
}
function showBackupQuiz(){
  const questions=state.creation.questions;state.creation.phrase='';
  const answers=new Array(questions.length).fill(null),error=errorBlock(),confirm=button('Secure my wallet',()=>{task('Saving your encrypted wallet',async()=>{const result=await call('confirm_backup',{answers});state.creation=null;activate(result.public);},error).catch(()=>{});},'primary full');confirm.disabled=true;
  const nodes=questions.map((question,i)=>{const choices=el('div',{class:'choices'});for(const word of question.choices){const choice=button(word,()=>{answers[i]=word;for(const child of choices.children)child.classList.remove('selected');choice.classList.add('selected');confirm.disabled=answers.some(a=>!a);});choices.append(choice);}return el('fieldset',{class:'question'},el('legend',{},`Which was word ${question.index+1}?`),choices);});
  app.replaceChildren(el('section',{class:'panel flow-panel'},el('div',{class:'eyebrow'},'Check your backup'),el('h1',{},'A quick recovery check'),el('p',{class:'muted'},'Choose the words from your saved phrase. The wallet is not saved until these are correct.'),nodes,error,confirm,button('Cancel creation',()=>lock(),'back-button full')));
}
async function importBackup(){
  const file=el('input',{type:'file',accept:'.json,application/json',class:'file-input',required:true}),password=el('input',{type:'password',autocomplete:'current-password',required:true,placeholder:'Backup password'}),error=errorBlock();
  const form=el('form',{class:'stack'},el('p',{class:'hint'},'Import an encrypted Atho web-wallet backup for the selected network. Native .datafile files use a different format; restore those with their recovery phrase.'),label('Encrypted backup',file),label('Password',password),error,el('button',{type:'submit',class:'primary'},'Import wallet'));
  form.onsubmit=e=>{e.preventDefault();const selected=file.files[0];if(!selected||selected.size>9*1024*1024){error.textContent='Choose an encrypted web-wallet backup smaller than 9 MiB.';return;}const pass=password.value;password.value='';task('Verifying encrypted backup',async()=>{const pub=await call('import_backup',{text:await selected.text(),password:pass});closeModal();activate(pub);},error).catch(()=>{});};
  openModal('Import encrypted backup',form);
}
function activate(pub){clearSetup();state.savedPayment=false;state.wallet=pub;state.receiveProfile=pub.addresses[0]?0:1;state.error='';state.snapshot=null;state.page='home';$('lock').hidden=false;lastActivity=Date.now();closeModal();recordEvent('wallet_opened');render();app.focus({preventScroll:true});window.scrollTo({top:0,behavior:'instant'});checkStorageProtection(true);const token=generation;setTimeout(async()=>{try{const saved=await call('pending_status');if(token!==generation||state.wallet?.id!==pub.id)return;state.savedPayment=!!saved.pending;if(state.page==='home')render();}catch{}if(token===generation)refresh();},0);}
function connectionStatus(){
  const snapshot=state.snapshot,{label,kind}=connectionState(snapshot,state.error);
  const detail=snapshot?`#${snapshot.tip.height.toLocaleString()}`:'Verifying wallet';
  const control=button(label,connectionDetails,'connection-chip');control.prepend(el('i',{class:'status-dot','aria-hidden':'true'}));control.setAttribute('aria-label',`Connection status: ${label}`);
  const refreshButton=button('',manualRefresh,'icon-button wallet-refresh');const symbol=icon('history');symbol.firstChild.setAttribute('d','M20 11A8 8 0 0 0 6 6L3 9m0-5v5h5M4 13a8 8 0 0 0 14 5l3-3m0 5v-5h-5');refreshButton.append(symbol);refreshButton.setAttribute('aria-label','Refresh wallet');
  const status=el('div',{class:`status-line wallet-connection ${kind}`,role:'status','data-connection-key':`${label}:${kind}:${detail}`},el('div',{class:'connection-summary'},control,el('span',{class:'connection-detail','data-sync-detail':''},detail)),refreshButton);
  updateRefreshControl(status);return status;
}
function updateRefreshControl(root=app){for(const control of root.querySelectorAll('.wallet-refresh')){const reviewing=!!state.send.review||state.page==='recipient';control.disabled=busy||reviewing||!state.wallet;control.setAttribute('aria-busy',String(busy&&syncTask));control.title=reviewing?'Finish or cancel the payment review before refreshing.':busy?'Wallet operation in progress.':'Refresh balances and activity without locking. Browser reload still locks.';}}
function manualRefresh(){if(!state.wallet||guardExpiredSession()||busy||state.send.review||state.page==='recipient')return;refresh();}
function updateConnectionStatus(){if(!state.wallet)return;const old=app.querySelector('.wallet-connection'),next=connectionStatus();if(old&&old.dataset.connectionKey!==next.dataset.connectionKey)old.replaceWith(next);const notice=app.querySelector('[data-send-availability]');if(notice){notice.textContent=paymentBlockReason(state.snapshot,state.error);notice.hidden=!notice.textContent;}const balance=app.querySelector('[data-send-balance]');if(balance)balance.textContent=`${state.snapshot?formatAtoms(state.snapshot.available):'—'} available`;}
function connectionDetails(){const snapshot=state.snapshot,reason=paymentBlockReason(snapshot,state.error);openModal('Wallet connection',el('div',{class:'stack'},el('p',{class:'muted'},state.error||(snapshot?'Headers and wallet outputs verified locally. A synced connection does not necessarily mean funds are available to spend.':'Checking the network and your wallet.')),snapshot?el('dl',{class:'data-list'},dataRow('Verified block',`#${snapshot.tip.height.toLocaleString()}`),dataRow('Last wallet check',new Date(snapshot.updated).toLocaleTimeString()),dataRow('Available balance',`${formatAtoms(snapshot.available)} ATHO`)):null,el('p',{class:'hint'},reason||'Ready to prepare a payment.'),button('Check connection',()=>{closeModal();refresh();},'primary full')));}
function walletTop(){const active=['send','recipient','review','receive'].includes(state.page)?'home':state.page;return el('div',{class:'wallet-top'},el('div',{class:'wallet-context'},button('',()=>walletSwitcher(),'wallet-switch'),connectionStatus()),el('nav',{class:'wallet-nav','aria-label':'Wallet pages'},[['home','Wallet'],['activity','Activity'],['settings','Settings']].map(([page,text])=>{const b=button(text,()=>navigate(page),active===page?'selected':'');if(active===page)b.setAttribute('aria-current','page');return b;})));}
function fillWalletTop(top){const b=top.querySelector('.wallet-switch');b.replaceChildren(avatar(state.wallet.id),el('span',{},state.wallet.name,el('small',{},'Switch wallet')));return top;}
function shell(content){document.body.classList.add('wallet-open');document.body.classList.toggle('wallet-flow',['send','recipient','review','receive'].includes(state.page));app.replaceChildren(fillWalletTop(walletTop()),content);}
function render(){if(!state.wallet){welcome();return;}if(state.page==='send')return renderSend();if(state.page==='recipient')return renderRecipient();if(state.page==='review')return renderReview();if(state.page==='receive')return renderReceive();if(state.page==='settings')return renderSettings();if(state.page==='activity')return shell(el('section',{class:'panel'},activity(true)));return renderHome();}
function navigate(page){if(busy&&!quietTask&&!syncTask)return;if(state.send.review&&page!=='review'){call('cancel_draft').catch(()=>{});state.send.review=null;}state.page=page;render();window.scrollTo({top:0,behavior:'instant'});}
function renderHome(){
  const snapshot=state.snapshot;const send=button('Send',()=>{state.send={amount:'',address:'',inclusive:false,review:null};navigate('send');},'primary','send');
  const balance=el('section',{class:'panel balance-card'},el('div',{class:'balance-label'},snapshot?.stale?'Last verified balance':'Available balance'),el('div',{class:'balance-value'},snapshot?formatAtoms(snapshot.available):'—',el('small',{},'ATHO')),el('div',{class:'balance-details'},el('div',{},'Pending',el('strong',{},snapshot?`${formatAtoms(snapshot.pending)} ATHO`:'—'))),el('div',{class:'wallet-actions'},send,button('Receive',()=>{state.receiveAddress=null;navigate('receive');},'','receive')));
  const status=state.error?el('div',{class:'connection-alert',role:'status'},state.error):null;
  const pending=snapshot?.outbox||state.savedPayment?el('div',{class:'notice-card'},el('strong',{},'A signed payment is saved.'),el('p',{},'Check its status to clear a completed payment, or retry the same signed transaction. Unknown payments stay saved to avoid duplicate sends.'),button('Check / retry saved payment',()=>resumePayment(),'primary'),button('Check status only',()=>reconcilePayment())):null;
  const unavailable=snapshot&&!snapshot.relay&&!snapshot.stale?el('div',{class:'notice-card'},'This endpoint allows wallet reads but does not currently relay transactions. Sending is disabled.'):null;
  shell(el('div',{},balance,status,pending,unavailable,el('section',{class:'panel'},activity(false)),el('p',{class:'recovery-note'},'Local header & inclusion checks. Unspent state and history rely on the indexed service. ',button('Verification details',security,'link-button'))));
}
function activity(full){
  const rows=state.snapshot?.history||[];
  const content=el('div',{},el('div',{class:'section-head'},el('h2',{},'Recent activity'),!full&&rows.length>5?button('View all',()=>navigate('activity'),'link-button'):null));
  if(!rows.length)return content.append(el('div',{class:'empty-state'},el('div',{class:'empty-icon'},icon('history')),el('strong',{},state.snapshot?'Ready for your first payment':'Checking wallet activity'),el('p',{},state.snapshot?'Your incoming and outgoing payments will appear here.':'Recent activity appears after a complete, consistent scan.'))),content;
  const list=el('div',{class:'activity-list'});
  for(const row of rows.slice(0,full?100:5)){
    const sent=row.kind==='sent';const amount=BigInt(row.amount_atoms||'0');const absolute=amount<0n?-amount:amount;const pending=row.pending;
    const copy=el('div',{class:'activity-copy'},el('strong',{},row.self_transfer?'Self transfer':row.kind==='mined'?'Mining reward':sent?'Wallet debit':'Received'),el('small',{},row.timestamp_unix?new Date(row.timestamp_unix*1000).toLocaleString():pending?'Pending':'Indexed activity'));
    const status=pending?'Pending':`${Number(row.confirmations||0)} confirmations`;
    const b=button('',()=>transactionDetail(row),'activity-row');b.replaceChildren(el('span',{class:'activity-icon'},icon(sent?'send':'receive')),copy,el('div',{class:`activity-amount${sent?'':' received'}`},`${sent?'-':'+'}${formatAtoms(absolute)} ATHO${row.self_transfer?' fee':''}`,el('small',{},status)));list.append(b);
  }
  content.append(list);return content;
}
function copyText(text){return navigator.clipboard.writeText(text).then(()=>toast('Copied.')).catch(()=>toast('Copy is unavailable in this browser. Select and copy the full text.'));}
function dataRow(title,value,opts={}){const dd=el('dd',{class:opts.mono?'mono':''},value);if(opts.copy){const b=button('',()=>copyText(String(value)),'icon-button','copy');b.setAttribute('aria-label',`Copy ${title.toLowerCase()}`);dd.append(' ',b);}return el('div',{class:opts.spread?`spread-data${opts.total?' total':''}`:''},el('dt',{},title),dd);}
function transactionDetail(row){const amount=BigInt(row.amount_atoms||'0');openModal('Payment details',el('div',{},el('dl',{class:'data-list'},dataRow('Transaction ID',row.txid,{mono:true,copy:true}),dataRow(row.kind==='sent'?'Wallet debit':'Amount',`${formatAtoms(amount<0n?-amount:amount)} ATHO`),dataRow('Network',state.network==='mainnet'?'Mainnet':'Testnet'),dataRow('Status',row.pending?'Pending':`${row.confirmations||0} confirmations`),dataRow('Network fee',row.fee_atoms!=null?`${formatAtoms(row.fee_atoms)} ATHO`:'Not provided'),dataRow('Addresses',((row.external_output_addresses?.length?row.external_output_addresses:row.wallet_addresses)||[]).join('\n')||'Not provided',{mono:true})),el('p',{class:'hint'},'History is supplied by the indexed endpoint; confirmations are measured against its observed snapshot.'),el('a',{href:`/explore/?network=${state.network}&view=tx&id=${encodeURIComponent(row.txid)}`,target:'_blank',rel:'noopener noreferrer'},'Open in Explorer')));}

function flowHeading(title,back){return el('div',{class:'flow-heading'},button('Back',back,'back-button'),el('h1',{},title),el('span',{class:'chip'},state.network==='mainnet'?'Mainnet':'Testnet'));}
function sendAction(title,action,errorTarget,submitLabel='Continue'){
  if(!state.wallet?.sendProtected)return task(title,()=>action({}),errorTarget);
  return new Promise((resolve,reject)=>{
    let submitting=false,settled=false;
    const password=el('input',{type:'password',autocomplete:'off',minlength:12,maxlength:256,required:true}),error=errorBlock();
    const form=el('form',{class:'stack'},el('p',{class:'hint'},'Your signing secret has its own encryption layer. This passphrase is used only for this operation and is not saved in the session. No wallet data is automatically deleted.'),label('Send passphrase',password),error,el('button',{type:'submit',class:'primary full'},submitLabel));
    form.onsubmit=e=>{e.preventDefault();if(submitting||busy&&!syncTask)return;const credentials={send_password:password.value};password.value='';submitting=true;
      task(title,()=>{if(!form.isConnected)throw Object.assign(new Error('Authorization canceled.'),{code:'session_closed'});return action(credentials);},error).then(result=>{settled=true;if(form.isConnected)closeModal();resolve(result);}).catch(reason=>{
        if(['payment_saved','review_expired','session_closed'].includes(reason.code)){settled=true;if(form.isConnected)closeModal();reject(reason);}
      }).finally(()=>{credentials.send_password='';submitting=false;});
    };
    openModal(title,form,()=>{password.value='';if(!submitting&&!settled){settled=true;reject(Object.assign(new Error('Send authorization canceled.'),{code:'session_closed'}));}});
  });
}
function renderSend(){
  const error=errorBlock();const amount=el('input',{class:'amount-input',type:'text',inputmode:'none',autocomplete:'off','aria-label':'Amount in ATHO',placeholder:'0',maxlength:30,value:groupInput(state.send.amount)});
  const availability=el('p',{class:'send-availability',role:'status','data-send-availability':''},paymentBlockReason(state.snapshot,state.error));availability.hidden=!availability.textContent;
  function update(value){let raw=value.replaceAll(',','');if(raw.startsWith('.'))raw='0'+raw;if(!/^\d{0,12}(?:\.\d{0,8})?$/.test(raw)){amount.value=groupInput(state.send.amount);return;}state.send.amount=raw;amount.value=groupInput(raw);amount.classList.toggle('amount-compact',amount.value.length>8);amount.classList.toggle('amount-tiny',amount.value.length>16);}
  update(state.send.amount);
  amount.oninput=()=>update(amount.value);amount.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();next();}};
  const max=button('Max',()=>{if(!state.snapshot)return;update(decimalAtoms(state.snapshot.available));state.send.inclusive=true;inclusive.checked=true;});
  const inclusive=el('input',{type:'checkbox',checked:state.send.inclusive,onchange:e=>state.send.inclusive=e.target.checked});
  const keys=el('div',{class:'keypad','aria-label':'Amount keypad'});for(const key of ['1','2','3','4','5','6','7','8','9','.','0','delete'])keys.append(button(key==='delete'?'':key,()=>update(key==='delete'?state.send.amount.slice(0,-1):state.send.amount==='0'&&key!=='.'?key:state.send.amount+key),'',key==='delete'?'backspace':null));keys.lastChild.setAttribute('aria-label','Delete last digit');
  function next(){try{const reason=paymentBlockReason(state.snapshot,state.error);if(reason)throw new Error(reason);const atoms=parseAmount(state.send.amount);if(atoms>BigInt(state.snapshot.available))throw new Error('Amount exceeds your available balance.');state.send.atoms=atoms.toString();navigate('recipient');}catch(e){error.textContent=e.message;}}
  const panel=el('section',{class:'panel flow-panel'},flowHeading('Amount',()=>navigate('home')),el('div',{class:'amount-wrap'},el('div',{class:'coin-label'},'ATHO'),amount,el('div',{class:'available-bubble'},el('span',{'data-send-balance':''},`${state.snapshot?formatAtoms(state.snapshot.available):'—'} available`),max)),availability,keys,el('label',{class:'check'},inclusive,el('span',{},'Include the network fee in this amount')),el('p',{class:'amount-note'},'Automatically uses Lattice and Hash funds as needed.'),error,button('Continue',next,'primary full'));
  shell(panel);
}
function renderRecipient(){
  const error=errorBlock(),input=el('textarea',{class:'recipient-input',placeholder:'Paste an Atho address or payment request','aria-label':'Recipient address',autocomplete:'off',autocapitalize:'none',spellcheck:false,maxlength:2048,value:state.send.address});
  const check=el('div',{class:'address-check',hidden:true,role:'status'});let validation;
  async function validate(){const value=input.value.trim();state.send.address=value;if(!value){check.hidden=true;return;}try{let address=value;if(value.startsWith('atho:')){const uri=await call('parse_uri',{uri:value});address=uri.address;if(uri.amount&&uri.amount!==state.send.atoms){error.textContent='This request contains a different amount. Return to Amount and review it before proceeding.';return;}}const result=await call('validate_address',{address});state.send.address=result.address;check.textContent=`Address check · ${result.check}`;check.hidden=false;error.textContent='';}catch(e){check.hidden=true;error.textContent=e.message;}}
  input.oninput=()=>{clearTimeout(validation);validation=setTimeout(()=>{if(!busy)validate();},450);};
  const paste=button('Paste',async()=>{try{input.value=await navigator.clipboard.readText();await validate();}catch{error.textContent='Use your browser’s Paste command in the address field.';}},'','paste');
  const scan=button('Scan',()=>scanQR(input,validate),'','scan');
  let openingReview=false;
  const review=button('Review payment',async()=>{
    if(openingReview)return;const reason=paymentBlockReason(state.snapshot,state.error);if(reason){error.textContent=reason;return;}
    if(!input.value.trim()){error.textContent='Enter a recipient address.';return;}
    openingReview=true;const token=generation;
    try{
      if(state.wallet.sendProtected){await validate();if(error.textContent||state.page!=='recipient'||token!==generation)return;}
      await sendAction('Preparing your payment',async credentials=>{const block=paymentBlockReason(state.snapshot,state.error);if(block)throw new Error(block);await validate();if(error.textContent)throw new Error(error.textContent);const result=await call('prepare',{address:state.send.address,amount:state.send.atoms,inclusive:state.send.inclusive,...credentials});state.send.review=result;state.page='review';render();},error,'Prepare payment');
    }catch{}finally{openingReview=false;}
  },'primary full');
  shell(el('section',{class:'panel flow-panel'},flowHeading('Recipient',()=>navigate('send')),el('p',{class:'muted'},'Enter the full destination address.'),el('div',{class:'stack'},label('Address',input),el('div',{class:'recipient-tools'},paste,scan),check,error,review),el('p',{class:'hint'},'The address, amount, exact fee and total debit are shown before anything is signed.')));
  if(state.send.address)setTimeout(()=>{if(!busy)validate();},0);
}
function renderReview(){
  const r=state.send.review;if(!r)return navigate('recipient');
  const error=errorBlock();const approve=button('Approve & send',()=>{sendAction('Checking inputs',async credentials=>{const result=await call('approve',{id:r.id,...credentials});state.savedPayment=false;state.send={amount:'',address:'',inclusive:false,review:null};state.page='home';state.snapshot=null;render();success(result);scheduleRefresh(1000);},error,'Approve & send').catch(async e=>{if(e.code==='session_closed')return;if(e.code==='payment_saved'){state.savedPayment=true;state.send.review=null;state.page='home';if(state.snapshot)state.snapshot.outbox=true;state.error='Payment outcome needs checking. Retry the saved payment, not a new one.';render();}else if(e.code==='review_expired'){await call('cancel_draft').catch(()=>{});state.send.review=null;state.page='recipient';render();await refresh();toast('Inputs were refreshed. Review the payment again.');}});},'primary full');
  shell(el('section',{class:'panel flow-panel'},flowHeading('Review payment',()=>{call('cancel_draft').catch(()=>{});state.send.review=null;navigate('recipient');}),el('div',{class:'review-amount'},`${formatAtoms(r.received)} ATHO`,el('small',{},'Recipient receives')),el('dl',{class:'data-list'},dataRow('Recipient',r.recipient,{mono:true}),dataRow('Address check',r.check,{mono:true}),dataRow('Network',r.network==='mainnet'?'Mainnet':'Testnet',{spread:true}),dataRow('Network fee',`${formatAtoms(r.fee,{fixed:true})} ATHO`,{spread:true}),dataRow('Total debit',`${formatAtoms(r.debit,{fixed:true})} ATHO`,{spread:true,total:true}),r.parts>1?dataRow('Network transactions',`${r.parts} parts · one payment total`,{spread:true}):null),r.parts>1?el('p',{class:'hint'},'This payment uses multiple independent transactions. They are not atomic; interrupted broadcasts can complete partially. Saved signed bytes allow safe reconciliation.'):null,el('div',{class:'bottom-action stack'},error,approve),el('p',{class:'status-copy'},'Signing happens locally. No private key is sent to the endpoint.')));
}
function success(result){const copies=el('div',{},result.txids.map(txid=>el('div',{class:'tx-copy'},el('code',{},txid),(()=>{const b=button('',()=>copyText(txid),'icon-button','copy');b.setAttribute('aria-label','Copy transaction ID');return b;})())));openModal('Payment sent',el('div',{class:'success-body'},el('div',{class:'success-mark'},icon('check')),el('h2',{},'Payment sent'),el('p',{class:'muted'},'Accepted by the endpoint. Waiting for network confirmations.'),copies,button('Done',closeModal,'primary full')));}
function resumePayment(){sendAction('Checking saved payment',async credentials=>{const result=await call('resume',credentials);state.savedPayment=false;state.send.review=null;state.snapshot=null;state.error='';state.page='home';render();success(result);scheduleRefresh(1000);}).catch(()=>{});}
function reconcilePayment(){sendAction('Checking saved payment status',async credentials=>{const result=await call('reconcile',credentials);if(result.complete){state.savedPayment=false;state.snapshot=null;state.error='';render();toast('Saved payment reconciled. Updating your balance.');scheduleRefresh(0);}else toast(`${result.known} of ${result.total} parts found. The payment stays saved; retry the saved payment, not a new send.`);}).catch(()=>{});}

async function renderReceive(){
  const current=(state.receiveGeneration||0)+1;state.receiveGeneration=current;
  const profile=state.receiveProfile,initial=state.wallet.addresses[profile];
  if(!state.receiveAddress||state.receiveAddress.profile!==(profile===0?'lattice':'hash'))state.receiveAddress=initial;
  const address=state.receiveAddress,error=errorBlock(),image=el('img',{alt:'Atho receive address QR code',width:320,height:320}),qrFrame=el('div',{class:'qr-frame'},image),requestAmount=el('input',{type:'text',inputmode:'decimal',placeholder:'Optional amount in ATHO','aria-label':'Requested amount',autocomplete:'off'});
  let text=address.address,svgText;
  async function updateQR(){try{let amount=null;if(requestAmount.value.trim())amount=parseAmount(requestAmount.value.trim()).toString();const result=amount?await call('payment_uri',{address:address.address,amount}):null;text=result?.uri||address.address;const qr=await call('qr',{text});svgText=qr.svg;if(qrURL)URL.revokeObjectURL(qrURL);qrURL=URL.createObjectURL(new Blob([qr.svg],{type:'image/svg+xml'}));if(state.page==='receive'&&state.receiveGeneration===current)image.src=qrURL;error.textContent='';}catch(e){error.textContent=e.message;}}
  requestAmount.onchange=()=>{if(!busy)updateQR();};
  const tabs=el('div',{class:'segmented'},['Lattice','Hash'].map((name,i)=>state.wallet.addresses[i]?button(name,()=>{state.receiveProfile=i;state.receiveAddress=null;renderReceive();},profile===i?'selected':''):null));
  const copy=button('Copy address',()=>copyText(address.address),'','copy');
  const save=button('Save QR',async()=>{if(!svgText)return;await downloadQR(svgText,address.address);},'','download');
  const share=button('Share',async()=>{try{if(navigator.share)await navigator.share({title:'Atho payment address',text});else{await copyText(text);toast('Payment request copied. You can also save and share the QR image.');}}catch(e){if(e.name!=='AbortError')toast('Sharing is unavailable. Copy the address or save its QR instead.');}},'','share');
  const selectIndex=el('input',{type:'number',min:0,max:4999,value:address.index,'aria-label':'Receive address index'});
  const lookup=button('Look up index',()=>{const index=Number(selectIndex.value);if(!Number.isInteger(index)||index<0||index>4999){error.textContent='Choose index 0 to 4999. This does not generate or reserve a new address.';return;}sendAction('Looking up public address',async credentials=>{const result=await call('derive',{profile,kind:0,start:index,count:1,...credentials});state.receiveAddress=result.addresses[0];renderReceive();},error).catch(()=>{});});
  const generate=button('New address',()=>{sendAction('Creating a fresh address',async credentials=>{state.receiveAddress=await call('generate',{profile,...credentials});state.wallet=await call('public');renderReceive();},error).catch(()=>{});},'','plus');
  const panel=el('section',{class:'panel flow-panel receive-panel'},flowHeading('Receive',()=>navigate('home')),tabs,qrFrame,el('div',{class:'receive-meta'},`${profile===0?'Lattice':'Hash'} · Receive index ${address.index}`),el('div',{class:'address-display mono'},address.address),el('div',{class:'receive-tools'},copy,save,share),el('div',{class:'address-check'},`Address check · ${address.check}`),el('details',{},el('summary',{},'Request an amount'),label('Amount (optional)',requestAmount)),el('details',{},el('summary',{},'Address controls'),el('div',{class:'stack'},generate,label('Look up a recovery index',selectIndex),lookup,el('p',{class:'hint'},'New addresses stop at index 99. Looking up an older recovery index does not expand the generation allowance.'))),error,el('p',{class:'hint'},'Share only this public address or QR. Never share your recovery phrase.'));
  shell(panel);await updateQR();
}
function downloadFile(blob,filename){const url=URL.createObjectURL(blob),a=el('a',{href:url,download:filename});document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),5000);}
async function downloadQR(svg,address){const image=new Image(),url=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));try{image.src=url;await image.decode();const canvas=document.createElement('canvas');canvas.width=canvas.height=1200;const ctx=canvas.getContext('2d');ctx.imageSmoothingEnabled=false;ctx.fillStyle='#fff';ctx.fillRect(0,0,1200,1200);ctx.drawImage(image,0,0,1200,1200);const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));if(!blob)throw new Error('Could not save QR.');downloadFile(blob,`atho-${state.network}-${address.slice(0,10)}.png`);}catch(e){toast(e.message);}finally{URL.revokeObjectURL(url);}}
async function scanQR(input,validate){
  const token=generation,walletId=state.wallet?.id,amount=state.send.atoms;
  const video=el('video',{class:'camera-video',autoplay:true,playsinline:true,muted:true,hidden:true}),error=errorBlock();let closed=false,accepting=false;
  const current=()=>!closed&&!document.hidden&&token===generation&&walletId===state.wallet?.id&&state.page==='recipient'&&input.isConnected;
  const scanner=createQRScanner(video,async text=>{
    if(!current()||accepting)return;accepting=true;
    try{
      let address=text;
      if(text.startsWith('atho:')){const uri=await call('parse_uri',{uri:text});address=uri.address;if(uri.amount&&uri.amount!==amount)throw new Error('This request contains a different amount. Return to Amount and review it before proceeding.');}
      const result=await call('validate_address',{address});
      if(!current())return;
      // QR data can only fill a validated recipient. Review and approval remain manual.
      input.value=result.address;closeModal();await validate();
    }finally{accepting=false;}
  },message=>{if(current())error.textContent=message;});
  const file=el('input',{type:'file',accept:'image/png,image/jpeg,image/webp','aria-label':'Choose QR image'});
  file.onchange=()=>{error.textContent='';scanner.image(file.files?.[0]);file.value='';};
  openModal('Scan a payment QR',el('div',{class:'stack'},el('p',{class:'hint'},'Camera permission is only used to scan a payment QR code. Frames and selected images stay in this browser; nothing is uploaded. Scanning never approves or sends a payment.'),video,button('Use camera',()=>{error.textContent='';scanner.start();},'primary full','scan'),label('Or choose a QR image',file),el('p',{class:'hint'},'Keep one QR in view. You can always paste the address instead.'),error),()=>{closed=true;scanner.close();});
}

function renderSettings(){
  const row=(title,text,control)=>el('div',{class:'setting-row'},el('div',{},el('strong',{},title),el('p',{},text)),control);
  const lockSelect=el('select',{'aria-label':'Automatic lock time'},[[60,'1 minute'],[300,'5 minutes'],[900,'15 minutes']].map(([n,text])=>el('option',{value:n,selected:lockSeconds===n},text)));lockSelect.onchange=()=>{lockSeconds=Number(lockSelect.value);try{localStorage.setItem('atho-web-lock-seconds',String(lockSeconds));}catch{}lastActivity=Date.now();};
  const recovery=button(state.wallet.sendProtected?'Unlock address discovery':'Scan',()=>recoveryDialog());
  const backup=button('Download',()=>task('Preparing encrypted backup',async()=>{const e=await call('backup');downloadFile(new Blob([JSON.stringify(e,null,2)],{type:'application/json'}),`atho-web-${state.network}-${state.wallet.id.slice(0,8)}.json`);}).catch(()=>{}));
  const first=el('section',{class:'panel'},el('h2',{},'Security & recovery'),row('Automatic lock','Locks after inactivity. Background tabs lock after one minute.',lockSelect),row('Encrypted backup',state.wallet.sendProtected?'Viewing requires the vault password; signing/revealing also requires the send passphrase. Keep both separately.':'Keep a separate copy. The vault password is required to restore it.',backup),row('Recovery phrase','Requires your vault password and, if enabled, the separate send passphrase. Reveal only in private.',button('Reveal',()=>passwordDialog('Reveal recovery phrase',async (password,credentials)=>{const result=await call('reveal',{password,...credentials});openModal('Recovery phrase',el('div',{},el('div',{class:'notice-card'},'Anyone with these words can spend your coins. Keep them offline.'),el('div',{class:'phrase-grid'},result.phrase.split(' ').map((w,i)=>el('div',{class:'phrase-word'},el('small',{},i+1),w))),button('Hide phrase',closeModal,'primary full')));}))),row('Vault password','Re-encrypts this browser’s wallet. Existing backup files keep their old password.',button('Change',()=>changePasswordDialog())));
  const snapshot=state.snapshot;
  const second=el('section',{class:'panel'},el('h2',{},'Wallet & connection'),row('Address recovery','Generation is capped at 99. Scan farther to find older funds, up to index 4999.',recovery),el('p',{class:'setting-copy'},snapshot?`${snapshot.scanned.toLocaleString()} public addresses inspected. Balances cover the scanned ranges, not undiscovered higher-index funds.`:'A complete scan is required before a balance is shown.'),row('Network',`${state.network==='mainnet'?'Mainnet':'Testnet'} · Separate encrypted wallet scope`,button('Switch',()=>$('network').focus())),row('Verification','Headers and inclusion proofs are checked locally. Unspent-state completeness relies on the endpoint.',button('Details',security)),row('This browser','Removing a wallet deletes only its local encrypted copy, not coins on the network.',button('Remove',()=>removeWalletDialog(),'danger')));
  const diagnostics=el('section',{class:'panel'},el('h2',{},'Diagnostics'),el('p',{class:'hint'},'Only the last five major events, in memory. No words, passwords, names, addresses, amounts, transaction IDs, URLs or raw errors.'),button('View diagnostic log',diagnosticDialog,'','history'));
  const protection=storageStatus.protected?'Protected against automatic eviction where supported. Clearing site data can still remove it.':storageStatus.supported?'Standard browser storage. Request persistence to reduce automatic eviction.':'Persistent-storage controls are unavailable in this browser. Keep your offline recovery phrase.';
  const storageCard=el('section',{class:'panel storage-panel'},el('h2',{},'Your browser & recovery'),el('p',{class:'hint','data-storage-protection':''},protection),!storageStatus.protected&&storageStatus.supported?button('Protect browser storage',()=>checkStorageProtection(true),'full'):null,el('details',{},el('summary',{},'Your wallet. Your keys.'),el('p',{class:'hint'},RECOVERY_COPY)),el('p',{class:'hint'},'Encryption protects the saved copy. It is not a backup and does not make this website air-gapped.'),button('Security details',security,'link-button'),el('a',{href:'/docs#web-wallet',target:'_blank',rel:'noopener noreferrer'},'Wallet documentation'));
  const sendProtection=el('section',{class:'panel'},el('h2',{},'Send protection'),el('p',{},state.wallet.sendProtected?'Separate encryption enabled':'Optional separate send passphrase'),el('p',{class:'hint'},'Protect signing with a separate strong passphrase. No automatic wallet deletion.'),el('details',{},el('summary',{},'How send protection works'),el('p',{class:'hint'},'A separate strong passphrase encrypts the signing secret inside the browser vault. Normal unlock allows viewing and existing receiving addresses. Preparation, signing, new addresses and extended discovery need the send passphrase. It is not two-factor authentication and cannot protect against a compromised site or device.'),el('p',{class:'hint'},'No automatic wipe. Incorrect attempts have a best-effort 10-second doubling cooldown, capped at five minutes, within this worker session. Reloading resets that cooldown, but does not remove the encryption.')),button(state.wallet.sendProtected?'Manage send protection':'Set up send protection',sendProtectionDialog,'full'));
  const support=el('section',{class:'panel'},el('h2',{},'Education & support'),el('p',{class:'hint'},'Use a small spending balance. Read the safety guide before relying on this browser wallet. Never share recovery words, passwords or signing secrets.'),el('p',{},el('a',{href:'/webwallet/education/',target:'_blank',rel:'noopener noreferrer'},'Web Wallet Education')),el('a',{href:'/contact',target:'_blank',rel:'noopener noreferrer'},'Contact Atho'));
  shell(el('div',{class:'settings-grid'},first,sendProtection,storageCard,second,diagnostics,support));
}
function passwordDialog(title,action){
  const password=el('input',{type:'password',autocomplete:'current-password',required:true,placeholder:'Your vault password'}),send=el('input',{type:'password',autocomplete:'off',required:!!state.wallet.sendProtected,minlength:12}),error=errorBlock();
  const form=el('form',{class:'stack'},label('Password',password),state.wallet.sendProtected?label('Send passphrase',send):null,error,el('button',{type:'submit',class:'primary'},'Continue'));
  form.onsubmit=e=>{e.preventDefault();if(busy&&!syncTask){error.textContent='Please wait for the current operation.';return;}const value=password.value,credentials={send_password:send.value};password.value=send.value='';
    task('Verifying password',()=>{if(!form.isConnected)throw Object.assign(new Error('Authorization canceled.'),{code:'session_closed'});return action(value,credentials);},error).catch(()=>{}).finally(()=>credentials.send_password='');
  };openModal(title,form,()=>{password.value=send.value='';});
}
function changePasswordDialog(){
  const old=el('input',{type:'password',autocomplete:'current-password',required:true}),password=el('input',{type:'password',autocomplete:'new-password',minlength:8,required:true}),repeat=el('input',{type:'password',autocomplete:'new-password',minlength:8,required:true}),send=el('input',{type:'password',autocomplete:'off',required:!!state.wallet.sendProtected,minlength:12}),error=errorBlock();
  const form=el('form',{class:'stack'},label('Current password',old),state.wallet.sendProtected?label('Send passphrase',send):null,label('New password',password),label('Confirm new password',repeat),error,el('button',{type:'submit',class:'primary'},'Change password'));
  form.onsubmit=e=>{e.preventDefault();if(busy&&!syncTask){error.textContent='Please wait for the current operation.';return;}if(password.value!==repeat.value){error.textContent='The passwords do not match.';return;}const input={old:old.value,password:password.value,send_password:send.value};old.value=password.value=repeat.value=send.value='';
    task('Re-encrypting wallet',async()=>{if(!form.isConnected)throw Object.assign(new Error('Authorization canceled.'),{code:'session_closed'});await call('change_password',input);closeModal();toast('Password changed. Download a fresh encrypted backup.');},error).catch(()=>{}).finally(()=>input.old=input.password=input.send_password='');
  };openModal('Change vault password',form,()=>{old.value=password.value=repeat.value=send.value='';});
}
function sendProtectionDialog(){
  const protectedWallet=!!state.wallet.sendProtected,password=el('input',{type:'password',autocomplete:'current-password',required:true}),current=el('input',{type:'password',autocomplete:'off',required:protectedWallet,minlength:12,maxlength:256}),next=el('input',{type:'password',autocomplete:'new-password',required:true,minlength:12,maxlength:256}),repeat=el('input',{type:'password',autocomplete:'new-password',required:true,minlength:12,maxlength:256}),ack=el('input',{type:'checkbox',required:true}),error=errorBlock();
  const mode=el('select',{'aria-label':'Send protection action'},el('option',{value:'enable'},protectedWallet?'Change send passphrase':'Enable send protection'),protectedWallet?el('option',{value:'disable'},'Turn off separate send protection'):null),fields=el('div',{class:'stack'},label('New send passphrase',next),label('Confirm send passphrase',repeat));
  mode.onchange=()=>{const off=mode.value==='disable';fields.hidden=off;next.required=repeat.required=!off;if(off)next.value=repeat.value='';};
  const form=el('form',{class:'stack'},el('p',{class:'hint'},'Two local encryption layers: your vault password opens viewing; a separate passphrase opens the signing secret only for an authorized operation. Use at least 12 characters, preferably several random words. Protected sends ask for preparation and again for approval. This is not 2FA.'),label('Action',mode),label('Vault password',password),protectedWallet?label('Current send passphrase',current):null,fields,el('p',{class:'hint'},'No automatic wipe. Forgotten send passphrases require recovery from your offline mnemonic (and original seed passphrase, if any). Existing backups keep their previous protection. Download a fresh backup after changing this setting.'),el('label',{class:'check'},ack,el('span',{},'I have saved my recovery phrase offline and understand the backup requirements.')),error,el('button',{type:'submit',class:'primary full'},'Save send protection'));
  form.onsubmit=e=>{e.preventDefault();if(busy&&!syncTask){error.textContent='Please wait for the current operation.';return;}if(mode.value!=='disable'&&(next.value!==repeat.value||next.value===password.value)){error.textContent='Use matching send passphrases, different from the vault password.';return;}const input={password:password.value,send_password:current.value,new_send_password:mode.value==='disable'?'':next.value};password.value=current.value=next.value=repeat.value='';task('Updating signing encryption',async()=>{if(!form.isConnected)throw Object.assign(new Error('Authorization canceled.'),{code:'session_closed'});state.wallet=await call('configure_send',input);state.snapshot=null;closeModal();renderSettings();scheduleRefresh(0);toast('Send protection updated. Download a fresh encrypted backup.');},error).catch(()=>{}).finally(()=>{input.password=input.send_password=input.new_send_password='';});};
  openModal('Send protection',form,()=>{password.value=current.value=next.value=repeat.value='';});
}
function recoveryDialog(){const limit=el('select',{'aria-label':'Recovery scan range'},[100,200,500,1000,5000].map(n=>el('option',{value:n},`Index 0–${n-1}`))),error=errorBlock();openModal('Find older wallet funds',el('div',{class:'stack'},el('p',{class:'muted'},'Inspect the selected range on both receive and change branches, for both profiles. This can take time on Hash wallets. It does not create new addresses or raise the index-99 generation cap. Protected wallets need their send passphrase to derive additional public addresses.'),label('Scan through',limit),el('p',{class:'hint'},'Queries reveal a group of public addresses to the endpoint. No recovery words or private keys leave your browser.'),error,button('Start recovery scan',()=>{const number=Number(limit.value);closeModal();sendAction('Starting recovery scan',async credentials=>{const result=await call('recover',{limit:number,...credentials});state.snapshot=result;state.wallet=result.public;state.error='';render();toast('Recovery scan complete. The displayed balance covers the scanned ranges.');}).catch(e=>{if(e.code!=='session_closed'){state.error=e.message;render();}});},'primary')));}
function removeWalletDialog(){const confirmation=el('input',{type:'text',autocomplete:'off',placeholder:'Type REMOVE',required:true}),password=el('input',{type:'password',autocomplete:'current-password',required:true}),error=errorBlock();const form=el('form',{class:'stack'},el('p',{class:'muted'},'This removes the local encrypted wallet from this browser. Your coins remain on the network. You must have your recovery phrase or an encrypted backup.'),label('Confirmation',confirmation),label('Vault password',password),error,el('button',{type:'submit',class:'danger'},'Remove local wallet'));form.onsubmit=e=>{e.preventDefault();if(confirmation.value!=='REMOVE'){error.textContent='Type REMOVE to confirm.';return;}const pass=password.value;password.value='';task('Removing local wallet',async()=>{await call('forget',{password:pass});await lock('Local encrypted wallet removed.');},error).catch(()=>{});};openModal('Remove this wallet',form);}
async function walletSwitcher(){
  const token=generation;
  try{
    const vaults=await call('list');
    if(token!==generation||!state.wallet)return;
    state.vaults=vaults;
    const currentId=state.wallet.id,list=el('div',{class:'wallet-list'});
    for(const v of vaults.filter(v=>v.network===state.network)){
      const selected=v.id===currentId;
      const b=button('',()=>{
        if(selected){closeModal();return;}
        lock().then(()=>{welcome('unlock');const choice=$('vault-choice');if(choice){choice.value=v.id;choice.dispatchEvent(new Event('change'));}});
      },selected?'active-wallet':'');
      // Native replaceChildren stringifies null instead of omitting it.
      b.replaceChildren(avatar(v.id),el('span',{class:'wallet-list-name'},v.name,el('small',{},v.network==='mainnet'?'Mainnet':'Testnet')),...(selected?[el('span',{class:'chip'},'Open')]:[]));
      list.append(b);
    }
    const add=button('Add a wallet',()=>lock().then(()=>welcome('start')),'onboard-choice wallet-add-choice','plus');
    add.setAttribute('aria-label','Add wallet');add.title='Create or import a wallet';list.append(add);
    openModal('Your wallets',list);
  }catch(e){if(token===generation)toast(e.message);}
}

function scheduleRefresh(delay=8000){clearTimeout(pollTimer);pollTimer=setTimeout(()=>{if(!state.wallet)return;if(busy||modal.open||document.hidden||navigator.onLine===false||state.send.review||state.page==='recipient'||state.page==='review'){scheduleRefresh();return;}refresh();},delay);}
async function refresh(){if(!state.wallet||busy||state.send.review)return;const token=generation;try{await task('Synchronizing wallet',async()=>{const snapshot=await call('sync');if(token!==generation||!state.wallet)return;syncFailures=0;state.snapshot=snapshot;state.wallet=snapshot.public;state.error=snapshot.warning||'';if(['home','activity','settings'].includes(state.page))render();else updateConnectionStatus();},null,!!state.snapshot);}catch(error){if(token!==generation)return;syncFailures=Math.min(4,syncFailures+1);state.error=error.message;if(['home','activity','settings'].includes(state.page))render();else updateConnectionStatus();}finally{if(token===generation)scheduleRefresh(syncFailures?Math.min(30000,2500*2**syncFailures)+Math.floor(Math.random()*500):8000);}}
setInterval(()=>{if(state.wallet&&!document.hidden)updateConnectionStatus();},15000);
$('network').onchange=event=>{const next=event.target.value;if(next===state.network)return;event.target.value=state.network;const switchNow=()=>{state.network=next;try{localStorage.setItem('atho-web-network',next);}catch{}lock();};if(state.wallet||state.creation)openModal('Switch network?',el('div',{class:'stack'},el('p',{class:'muted'},'The current wallet will lock. Drafts and visible balances are cleared. Each network uses its own encrypted wallet scope. Saved signed payments remain available on their original network.'),button(`Switch to ${next==='mainnet'?'Mainnet':'Testnet'}`,switchNow,'primary'),button('Cancel',closeModal)));else switchNow();};
function guardExpiredSession(){const now=Date.now();if((state.wallet||state.creation||setupActive)&&(now-lastActivity>=lockSeconds*1000||(hiddenAt&&now-hiddenAt>=60000)||now<lastActivity-1000)){lock('Wallet locked after inactivity. Your encrypted wallet remains saved in this browser.');return true;}return false;}
for(const event of ['pointerdown','keydown','wheel','touchstart'])window.addEventListener(event,e=>{if(guardExpiredSession()){e.stopImmediatePropagation();if(e.cancelable&&['pointerdown','keydown'].includes(e.type))e.preventDefault();return;}lastActivity=Date.now();$('idle-warning').hidden=true;},{capture:true,passive:['wheel','touchstart'].includes(event)});
window.addEventListener('focus',()=>guardExpiredSession());
setInterval(()=>{if(!state.wallet&&!state.creation&&!setupActive)return;const remaining=lockSeconds-Math.floor((Date.now()-lastActivity)/1000);if(remaining<=0){lock('Wallet locked after inactivity. Saved payment state was preserved.');return;}if(remaining<=30){$('idle-warning').textContent=`Wallet locks in ${remaining}s. Interact to keep it open.`;$('idle-warning').hidden=false;}},1000);
document.addEventListener('visibilitychange',()=>{clearTimeout(backgroundTimer);if(document.hidden){hiddenAt=Date.now();backgroundTimer=setTimeout(()=>{if(document.hidden&&(state.wallet||state.creation||setupActive))lock('Wallet locked while this tab was in the background.');},60000);}else{if(hiddenAt&&Date.now()-hiddenAt>=60000&&(state.wallet||state.creation||setupActive))lock('Wallet locked while this tab was in the background.');else if(state.wallet){updateConnectionStatus();scheduleRefresh(0);}hiddenAt=0;}});
window.addEventListener('pagehide',()=>{worker?.terminate();clearSecrets();});
window.addEventListener('pageshow',event=>{if(event.persisted)lock('Wallet locked after navigation.');});
window.addEventListener('offline',()=>{state.error='You are offline. Sending is paused.';if(state.wallet&&state.page==='home')renderHome();});window.addEventListener('online',()=>{if(state.wallet)refresh();});
function updateKeyboardLayout(){const view=window.visualViewport,editing=document.activeElement?.matches('input:not([type=checkbox]),textarea,select');document.body.classList.toggle('keyboard-open',!!view&&!!editing&&innerWidth<=720&&view.height<innerHeight*.75);}
window.visualViewport?.addEventListener('resize',updateKeyboardLayout,{passive:true});document.addEventListener('focusin',updateKeyboardLayout);document.addEventListener('focusout',()=>setTimeout(updateKeyboardLayout,0));
async function boot(){try{
  await startWorker();
  const migration=walletHostDecision({hostname:location.hostname,search:location.search,hash:location.hash,vaults:state.vaults});
  if(migration?.redirect){location.replace(migration.redirect);return;}
  if(migration?.message){const notice=el('aside',{class:'network-banner',role:'note'},migration.message,' ',el('a',{href:migration.href},migration.label));if(migration.otherHref)notice.append(' · ',el('a',{href:migration.otherHref},migration.otherLabel));$('network-banner').after(notice);}
  welcome();
}catch(error){fatal(error.message);}}
boot();
