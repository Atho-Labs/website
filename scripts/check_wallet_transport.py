#!/usr/bin/env python3
"""Browser transport regression fixtures; no secrets, real peers or sends."""
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    page=browser.new_page()
    page.goto('http://127.0.0.1:8083/webwallet/')
    result=page.evaluate('''async()=>{
      const {createWalletTransport}=await import('/webwallet/assets/network.mjs');
      const genesis='ab'.repeat(48),ok=()=>new Response(JSON.stringify({success:true,network_id:'atho-testnet',genesis_hash:genesis,data:{ok:true}}));
      const passed=[];
      const assert=(v,name)=>{if(!v)throw new Error(name);passed.push(name);};
      let misconfiguredCalls=0;
      const missing=createWalletTransport({network:'testnet',genesis,fetcher:async()=>{misconfiguredCalls++;return new Response('<html>Not found</html>',{status:404,headers:{'Content-Type':'text/html'}});}});
      try{await missing('/status');throw new Error('Accepted a static HTML error page');}catch(e){assert(e.code==='gateway_not_configured'&&misconfiguredCalls===1,'missing gateway is identified without futile retries');}
      let calls=0,waits=[];
      let api=createWalletTransport({network:'testnet',genesis,sleep:async ms=>waits.push(ms),random:()=>0,fetcher:async(url,options)=>{
        calls++;assert(url.startsWith('/wallet-api/testnet/v1/'),'same-origin network scope');
        if(calls<3)throw new TypeError('fixture disconnect');return ok();
      }});
      await api('/status');assert(calls===3&&waits.join(',')==='250,500','bounded read retries and backoff');
      calls=0;api=createWalletTransport({network:'testnet',genesis,sleep:async()=>{},fetcher:async()=>{calls++;throw new DOMException('fixture timeout','AbortError');}});
      try{await api('/status');throw new Error('accepted failed read');}catch(e){assert(e.code==='connection_interrupted'&&calls===3,'abort is retryable and bounded');}
      calls=0;api=createWalletTransport({network:'testnet',genesis,sleep:async()=>{},fetcher:async()=>{calls++;throw new TypeError('fixture disconnect');}});
      try{await api('/tx/broadcast',{raw_tx_hex:'00'});throw new Error('accepted ambiguous send');}catch(e){assert(e.code==='broadcast_outcome_unknown'&&calls===1,'ambiguous broadcast is not repeated');}
      calls=0;api=createWalletTransport({network:'testnet',genesis,sleep:async()=>{},fetcher:async()=>{calls++;return new Response(JSON.stringify({success:true,network_id:'atho-mainnet',genesis_hash:genesis,data:{}}));}});
      try{await api('/status');throw new Error('accepted wrong network');}catch(e){assert(e.code==='network_identity_mismatch'&&calls===1,'wrong network fails closed without retry');}
      calls=0;api=createWalletTransport({network:'testnet',genesis,sleep:async()=>{},fetcher:async()=>{calls++;return new Response('null');}});
      try{await api('/status');throw new Error('accepted invalid envelope');}catch(e){assert(e.code==='invalid_response'&&calls===1,'invalid JSON shape is not a transient error');}
      calls=0;api=createWalletTransport({network:'testnet',genesis,sleep:async()=>{},fetcher:async()=>{calls++;return new Response(JSON.stringify({success:false,error:{code:'gateway_busy'}}),{status:503});}});
      try{await api('/wallet/sync',{addresses:['public-test-fixture']});throw new Error('accepted outage');}catch(e){assert(calls===3,'read-only POST retries remain bounded');}
      calls=0;api=createWalletTransport({network:'testnet',genesis,fetcher:async()=>{calls++;return new Response(new Uint8Array(2*1024*1024+1));}});
      try{await api('/headers');throw new Error('accepted oversized response');}catch(e){assert(e.code==='response_too_large'&&calls===1,'oversized responses fail closed');}
      calls=0;let canceled=0;
      api=createWalletTransport({network:'testnet',genesis,fetcher:async()=>{calls++;return new Response(new ReadableStream({cancel(){canceled++;}}),{headers:{'Content-Length':String(2*1024*1024+1)}});}});
      try{await api('/status');throw new Error('accepted advertised oversize');}catch(e){assert(e.code==='response_too_large'&&calls===1&&canceled===1,'advertised oversized body is canceled before reading');}
      for(const data of [null,[],42,'wrong-shape']){
        api=createWalletTransport({network:'testnet',genesis,fetcher:async()=>new Response(JSON.stringify({success:true,network_id:'atho-testnet',genesis_hash:genesis,data}))});
        try{await api('/status');throw new Error('accepted malformed data');}catch(e){assert(e.code==='invalid_response','malformed success data fails closed');}
      }
      api=createWalletTransport({network:'testnet',genesis,fetcher:async()=>new Response(JSON.stringify({success:false,error:'not_found'}),{status:404})});
      try{await api('/tx/'+'0'.repeat(96)+'/status');throw new Error('accepted missing transaction');}catch(e){assert(e.code==='not_found','native string errors keep saved-payment recovery working');}
      calls=0;waits=[];
      api=createWalletTransport({network:'testnet',genesis,random:()=>0,sleep:async ms=>waits.push(ms),fetcher:async()=>{calls++;return new Response(JSON.stringify({success:false,error:{code:'rate_limited'}}),{status:429});}});
      try{await api('/status');throw new Error('accepted throttled request');}catch(e){assert(calls===3&&waits.every(ms=>ms>=1000),'rate limits wait for the gateway window instead of rapid retry storms');}
      return [...new Set(passed)];
    }''')
    browser.close()
    print('PASS:', '; '.join(result))
