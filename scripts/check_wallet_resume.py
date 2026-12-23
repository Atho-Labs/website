#!/usr/bin/env python3
"""Worker control-flow fixture: interrupted header sync and responsive public QR.

The engine and network below are synthetic. They cannot create or sign payments;
canonical header validation is covered separately by the native Rust tests.
"""
import json
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright

GENESIS='cd'*48
TIP='ab'*48
ADDRESS='T'+'2'*52
ENGINE=r'''
export default async function init(){}
export class Engine{
  constructor(){this.height=0;this.candidate=0;}
  free(){}
  call(op,encoded){const d=JSON.parse(encoded),pub={id:'resume-fixture',name:'Synthetic fixture',network:'testnet',addresses:[{address:'T'+'2'.repeat(52),profile:'lattice',kind:'receive',index:0},null],next:[[1,0],[0,0]],scanTo:[[1,0],[0,0]]};let r;
    if(op==='config')r={genesis:'cd'.repeat(48)};
    else if(op==='restore'||op==='mark_used')r={public:pub,envelope:{metadata:{id:pub.id,network:'testnet'}}};
    else if(op==='tip')r={height:this.height,hash:this.height===600?'ab'.repeat(48):'cd'.repeat(48),timestamp:Math.floor(Date.now()/1000)};
    else if(op==='headers_begin'){this.candidate=d.reset?0:this.height;r={from:this.candidate};}
    else if(op==='headers_append'){for(const raw of d.headers){const n=parseInt(raw,16);if(n!==this.candidate+1)throw new Error('Skipped verified prefix');this.candidate=n;}r={ok:true};}
    else if(op==='headers_finish'){if(this.candidate!==600)throw new Error('Incomplete candidate');this.height=600;r={height:600,hash:'ab'.repeat(48),timestamp:Math.floor(Date.now()/1000),work:'10'};}
    else if(op==='derive')r={addresses:pub.addresses.filter(Boolean)};
    else if(op==='inventory')r={available:'100000000',confirmed:'600000000',immature:'300000000'};
    else if(op==='seal')r={envelope:{metadata:{id:pub.id,network:'testnet'}}};
    else if(op==='qr')r={svg:'<svg xmlns="http://www.w3.org/2000/svg"></svg>'};
    else throw new Error('Unsupported fixture operation');
    return JSON.stringify(r);
  }
}
'''

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    context=browser.new_context()
    context.route('**/webwallet/assets/engine/atho_web_wallet.js',lambda r:r.fulfill(content_type='text/javascript',body=ENGINE))
    failures=[3]
    def reply(route):
        parts=urlsplit(route.request.url);path=parts.path.split('/v1',1)[1];status=200
        if path=='/network':data={'genesis_hash':GENESIS}
        elif path=='/status':data={'chain_synced':True,'api':{'wallet_enabled':True}}
        elif path=='/capabilities':data={k:True for k in ['wallet_sync_snapshot','transaction_merkle_proofs','canonical_header_batches','transaction_broadcast']}
        elif path=='/tip':data={'height':600,'hash':TIP}
        elif path=='/headers':
            query=parse_qs(parts.query);start=int(query['from'][0]);count=int(query['count'][0])
            if start==513 and failures[0]:
                failures[0]-=1
                return route.fulfill(status=503,content_type='application/json',body=json.dumps({'success':False,'error':{'code':'network_unavailable'}}))
            data={'headers':[{'height':n,'raw_header_hex':format(n,'x').zfill(662)} for n in range(start,start+count)]}
        elif path=='/wallet/sync':data={'snapshot':{'tip_hash':TIP,'height':600,'mempool_fingerprint':'00'*32},'utxos':[],'activity':[{'txid':'ef'*48,'amount_atoms':'200000000','kind':'received','pending':True,'confirmations':0}], 'pagination':{'next_result_cursor':None}}
        else:raise AssertionError('Unexpected fixture route')
        route.fulfill(status=status,content_type='application/json',body=json.dumps({'success':True,'network_id':'atho-testnet','genesis_hash':GENESIS,'data':data}))
    context.route('**/wallet-api/**',reply)
    page=context.new_page();page.goto('http://127.0.0.1:8083/webwallet/')
    result=page.evaluate('''async()=>{
      const worker=new Worker('/webwallet/assets/worker.mjs',{type:'module'}),pending=new Map();let id=0,progress;
      worker.onmessage=({data:m})=>{if(m.progress){progress?.();progress=null;return;}const p=pending.get(m.id);if(!p)return;pending.delete(m.id);m.error?p.reject(m.error):p.resolve(m.result);};
      const request=(op,data={})=>new Promise((resolve,reject)=>{const seq=++id;pending.set(seq,{resolve,reject});worker.postMessage({id:seq,op,data});});
      try{
        await request('init',{network:'testnet'});await request('restore',{phrase:'synthetic non-secret fixture',password:'fixture-only'});
        const began=new Promise(resolve=>progress=resolve);
        const interrupted=request('sync').then(()=>{throw new Error('Expected fixture outage');},e=>e);
        await began;
        const qr=await request('qr',{text:'public-fixture'});
        if(!qr.svg)throw new Error('Public QR was blocked by background sync');
        const error=await interrupted;if(error.code!=='network_unavailable')throw new Error('Unexpected fixture failure');
        const snapshot=await request('sync');
        if(snapshot.tip.height!==600||snapshot.stale||!snapshot.relay)throw new Error('Header prefix was not resumed correctly');
        if(snapshot.available!=='100000000'||snapshot.pending!=='700000000')throw new Error('Pending must include unconfirmed and verified waiting funds, without counting immature funds twice');
        await request('shutdown');return true;
      }finally{worker.terminate();}
    }''')
    assert result
    context.close();browser.close()
    print('PASS (synthetic worker fixture): interrupted verified-header prefix resumes; public QR remains responsive while syncing; verified completion enables relay.')
