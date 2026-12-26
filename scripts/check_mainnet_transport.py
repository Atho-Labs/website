#!/usr/bin/env python3
"""Hosted mainnet failover fixtures, no real endpoints, funds or user profile."""
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FILES = {'/webwallet/assets/network.mjs', '/assets/js/mainnet-network.mjs'}

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path='/opt/google/chrome/chrome', headless=True)
    page = browser.new_page()
    def route(request):
        path = urlsplit(request.request.url).path
        if path in FILES:
            request.fulfill(status=200, content_type='text/javascript', body=(ROOT / path.lstrip('/')).read_text())
        else:
            request.fulfill(status=200, content_type='text/html', body='<!doctype html><title>Local transport fixtures</title>')
    page.route('https://atho.io/**', route)
    page.goto('https://atho.io/')
    result = page.evaluate('''async()=>{
      const {createWalletTransport}=await import('/webwallet/assets/network.mjs');
      const genesis='a'.repeat(96),passed=[];
      const ok=(data={ok:true})=>new Response(JSON.stringify({success:true,network_id:'atho-mainnet',genesis_hash:genesis,data}));
      const check=(value,name)=>{if(!value)throw new Error(name);passed.push(name);};
      let urls=[];
      let api=createWalletTransport({network:'mainnet',genesis,sleep:async()=>{},fetcher:async url=>{
        urls.push(url);if(url.includes('74-208-219-116'))throw new TypeError('fixture disconnect');return ok();
      }});
      await api('/network');await api('/capabilities');
      check(urls.length===3&&urls[1].includes('74-208-148-79')&&urls[2].includes('74-208-148-79'),'safe reads fail over and keep the healthy endpoint');
      urls=[];api=createWalletTransport({network:'mainnet',genesis,sleep:async()=>{},fetcher:async url=>{
        urls.push(url);return ok({height:4,timestamp:urls.length===1?1:Math.floor(Date.now()/1000)});
      }});
      await api('/tip');check(urls.length===2,'delayed ordinary tips fail over before use');
      let calls=0;api=createWalletTransport({network:'mainnet',genesis,sleep:async()=>{},fetcher:async()=>{calls++;return ok({height:0,timestamp:1});}});
      await api('/tip');check(calls===1,'genesis waiting for activation is not a stale ordinary tip');
      calls=0;api=createWalletTransport({network:'testnet',genesis,fetcher:async()=>{calls++;return ok();}});
      try{await api('/tip');throw new Error('accepted public testnet');}catch(error){check(error.code==='testnet_offline'&&calls===0,'offline testnet never queries mainnet');}
      calls=0;api=createWalletTransport({network:'mainnet',genesis,sleep:async()=>{},fetcher:async()=>{calls++;throw new TypeError('fixture disconnect');}});
      try{await api('/tx/broadcast',{raw_tx_hex:'00'});throw new Error('accepted uncertain send');}catch(error){check(error.code==='broadcast_outcome_unknown'&&calls===1,'uncertain broadcasts are never replayed across backups');}
      calls=0;api=createWalletTransport({network:'mainnet',genesis,fetcher:async()=>{calls++;return new Response(JSON.stringify({success:true,network_id:'atho-testnet',genesis_hash:genesis,data:{}}));}});
      try{await api('/tip');throw new Error('accepted wrong identity');}catch(error){check(error.code==='network_identity_mismatch'&&calls===1,'wrong network fails closed');}
      return passed;
    }''')
    browser.close()
print('PASS: ' + '; '.join(result))
