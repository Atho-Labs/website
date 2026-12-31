import {MAINNET_API_ORIGINS} from '../../assets/js/mainnet-network.mjs';
// Fixed HTTPS endpoints. Never automatically replay an uncertain broadcast.
export function createWalletTransport({network,genesis,fetcher=fetch,sleep=ms=>new Promise(r=>setTimeout(r,ms)),random=Math.random}){
  const hosted=typeof location!=='undefined'&&['atho.io','www.atho.io','webwallet.atho.io'].includes(location.hostname);
  const gateways=hosted?MAINNET_API_ORIGINS.map(origin=>`${origin}/wallet-api`):['/wallet-api'];
  let preferred=0;
  const retryable=new Set(['rate_limited','http_429','gateway_busy','network_unavailable','connection_interrupted','node_not_synced','stale_network_data','http_502','http_503','http_504']);
  return async function request(path,body){
    if(hosted&&network==='testnet')throw Object.assign(new Error('Public testnet is offline. Run a private testnet from Atho-Core.'),{code:'testnet_offline'});
    const broadcast=path==='/tx/broadcast';
    const signed=broadcast||path==='/tx/test-accept';
    const seconds=signed?Math.min(90,15+Math.floor((body?.raw_tx_hex?.length||0)/2/4096))+12:18;
    const attempts=Math.max(3,gateways.length),start=preferred;
    for(let attempt=0;attempt<attempts;attempt++){
      const endpoint=(start+attempt)%gateways.length,gateway=gateways[endpoint];
      const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),seconds*1000);
      try{
        const response=await fetcher(`${gateway}/${network}/v1${path}`,{method:body?'POST':'GET',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined,signal:controller.signal,cache:'no-store',credentials:'omit',referrerPolicy:'no-referrer',redirect:'error'});
        if(response.headers.get('Content-Type')?.includes('text/html'))throw Object.assign(new Error('Wallet gateway did not return API data.'),{code:response.status>=500?(broadcast?'broadcast_outcome_unknown':`http_${response.status}`):'gateway_not_configured'});
        const declared=Number(response.headers.get('Content-Length'));
        if(declared>2*1024*1024){await response.body?.cancel();throw Object.assign(new Error('Network response exceeds safe limits.'),{code:'response_too_large'});}
        if(!response.body)throw Object.assign(new Error('Empty network response.'),{code:'invalid_response'});
        const reader=response.body.getReader(),parts=[];let total=0;
        for(;;){const {done,value}=await reader.read();if(done)break;total+=value.length;if(total>2*1024*1024){await reader.cancel();throw Object.assign(new Error('Network response exceeds safe limits.'),{code:'response_too_large'});}parts.push(value);}
        const bytes=new Uint8Array(total);let offset=0;for(const part of parts){bytes.set(part,offset);offset+=part.length;}
        let value;try{value=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));}catch{throw Object.assign(new Error('Invalid network response.'),{code:'invalid_response'});}
        if(!value||typeof value!=='object'||Array.isArray(value))throw Object.assign(new Error('Invalid network response.'),{code:'invalid_response'});
        if(!response.ok||value.success!==true){const code=typeof value.error==='string'?value.error:value.error?.code;throw Object.assign(new Error('Network request failed.'),{code:typeof code==='string'&&/^[a-z][a-z0-9_]{0,79}$/.test(code)?code:`http_${response.status}`});}
        if(value.genesis_hash!==genesis||value.network_id!==`atho-${network}`)throw Object.assign(new Error('Network identity mismatch. Sending is disabled.'),{code:'network_identity_mismatch'});
        if(!value.data||typeof value.data!=='object'||Array.isArray(value.data))throw Object.assign(new Error('Invalid response data.'),{code:'invalid_response'});
        if((path==='/tip'||path==='/status')&&value.data.height>0){
          const timestamp=path==='/tip'?value.data.timestamp:value.data.tip_timestamp;
          if(Number.isFinite(timestamp)&&timestamp+600<Date.now()/1000)throw Object.assign(new Error('Endpoint blocks are delayed.'),{code:'stale_network_data'});
        }
        preferred=endpoint;
        return value.data;
      }catch(error){
        const code=typeof error.code==='string'?error.code:'connection_interrupted';
        if(!broadcast&&retryable.has(code)&&attempt<attempts-1){clearTimeout(timer);const backoff=Math.max(code==='rate_limited'||code==='http_429'?1000:0,250*2**attempt);await sleep(backoff+Math.floor(random()*150));continue;}
        if(broadcast&&typeof error.code!=='string')throw Object.assign(new Error('Broadcast outcome is unknown. Check the saved payment before retrying.'),{code:'broadcast_outcome_unknown'});
        throw Object.assign(new Error(code==='network_identity_mismatch'?'Network identity mismatch. Sending is disabled.':'Network connection is unavailable. Your saved payment and verified balance are retained.'),{code});
      }finally{clearTimeout(timer);}
    }
  };
}
