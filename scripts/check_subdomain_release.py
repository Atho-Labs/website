#!/usr/bin/env python3
"""Check app host migration in disposable browsers; no real wallets or sends."""
import argparse
import json
import mimetypes
from pathlib import Path
from urllib.parse import urlsplit,unquote
from playwright.sync_api import sync_playwright,expect

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--quick',action='store_true',help='Check one viewport to limit workstation resources')
parser.add_argument('--bundle',type=Path,help='Intercept only website assets from a local built release; APIs remain read-only HTTPS')
args=parser.parse_args()
HOSTS={'atho.io','www.atho.io','explorer.atho.io','webwallet.atho.io'}
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True,args=['--renderer-process-limit=2','--js-flags=--max-old-space-size=192'])
 def context():
  ctx=browser.new_context()
  if args.bundle:
   root=args.bundle.resolve()
   wallet_policy=(root/'_headers').read_text().split('/webwallet/*\n',1)[1].split('\n\n',1)[0]
   def asset(route):
    u=urlsplit(route.request.url)
    if u.hostname not in HOSTS:return route.continue_()
    name=unquote(u.path)
    if name=='/' and u.hostname in {'explorer.atho.io','webwallet.atho.io'}:name='/'+('explore' if u.hostname=='explorer.atho.io' else 'webwallet')+'/'
    if u.hostname=='explorer.atho.io' and name in {'/network','/network/'}:name='/explore/network/'
    path=(root/name.lstrip('/')).resolve()
    if not path.is_relative_to(root):return route.fulfill(status=404,body='Not found')
    if path.is_dir():path=path/'index.html'
    if not path.exists() and not path.suffix:path=path.with_suffix('.html')
    if not path.is_file():return route.fulfill(status=404,body='Not found')
    headers={'Content-Type':mimetypes.guess_type(path.name)[0] or 'application/octet-stream'}
    if u.hostname=='webwallet.atho.io' or u.path.startswith('/webwallet/'):
     for line in wallet_policy.splitlines():
      if ': ' in line and not line.strip().startswith('! '):
       k,v=line.strip().split(': ',1);headers[k]=v
    route.fulfill(status=200,body=path.read_bytes(),headers=headers)
   ctx.route('**/*',asset)
  return ctx
 ctx=context();page=ctx.new_page();page.set_default_timeout(45000)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('https://atho.io/');expect(page.locator('.simple-hero')).to_be_visible()
 for width in ((390,) if args.quick else (390,1440)):
  page.set_viewport_size({'width':width,'height':900})
  page.goto('https://explorer.atho.io/');expect(page.locator('#connection-status')).to_contain_text('Connected')
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  page.goto('https://explorer.atho.io/network/');expect(page.locator('#connection-status')).to_contain_text('Connected')
  page.goto('https://webwallet.atho.io/');expect(page.get_by_role('button',name='Create wallet',exact=True)).to_be_visible()
  expect(page.get_by_role('link',name='Open wallets saved at atho.io')).to_be_visible()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
  tip=page.evaluate("""async()=>{const {createWalletTransport}=await import('/webwallet/assets/network.mjs');const {MAINNET_GENESIS}=await import('/assets/js/mainnet-network.mjs');return await createWalletTransport({network:'mainnet',genesis:MAINNET_GENESIS})('/tip')}""")
  assert isinstance(tip['height'],int)
  page.screenshot(path=f'/tmp/atho-subdomain-wallet-{width}.png')
  print(f'PASS: {width}px Explorer/network, wallet startup and read-only wallet API',flush=True)
 page.goto('https://atho.io/webwallet/?network=mainnet#receive')
 page.wait_for_url('https://webwallet.atho.io/?network=mainnet#receive')
 expect(page.get_by_role('button',name='Create wallet',exact=True)).to_be_visible()
 page.goto('https://explorer.atho.io/webwallet/?network=mainnet#receive')
 page.wait_for_url('https://webwallet.atho.io/?network=mainnet#receive')
 expect(page.get_by_role('button',name='Create wallet',exact=True)).to_be_visible()
 assert not errors,errors
 ctx.close()
 # Isolated dummy metadata exercises both-network inventory without generating
 # keys, funding a wallet, accessing the operator profile or broadcasting.
 for legacy_host,network in (('atho.io','mainnet'),('atho.io','testnet'),('explorer.atho.io','mainnet')):
  ctx=context();page=ctx.new_page();page.set_default_timeout(45000)
  page.goto('https://'+legacy_host+'/webwallet/?legacy=1')
  expect(page.get_by_role('button',name='Create wallet',exact=True)).to_be_visible()
  fixture={'metadata':{'id':'subdomain-fixture','name':'Disposable migration fixture','network':network}}
  page.evaluate("""value=>new Promise((resolve,reject)=>{const r=indexedDB.open('atho-web-wallet-v1',1);r.onerror=()=>reject(r.error);r.onsuccess=()=>{const db=r.result;const tx=db.transaction('vaults','readwrite');tx.objectStore('vaults').put(value,'subdomain-fixture');tx.oncomplete=()=>{db.close();resolve()};tx.onerror=()=>reject(tx.error)}})""",fixture)
  page.goto('https://'+legacy_host+'/webwallet/')
  expect(page.get_by_role('link',name='Open the new web wallet')).to_be_visible()
  assert urlsplit(page.url).hostname==legacy_host
  if network=='mainnet':expect(page.get_by_role('button',name='Unlock wallet',exact=True)).to_be_visible()
  stored=page.evaluate("""()=>new Promise((resolve,reject)=>{const r=indexedDB.open('atho-web-wallet-v1',1);r.onsuccess=()=>{const db=r.result;const get=db.transaction('vaults').objectStore('vaults').get('subdomain-fixture');get.onsuccess=()=>{db.close();resolve(get.result)};get.onerror=()=>reject(get.error)}})""")
  assert stored==fixture
  page.goto('https://webwallet.atho.io/')
  expect(page.get_by_role('button',name='Create wallet',exact=True)).to_be_visible()
  print('PASS: '+legacy_host+' '+network+' metadata retained; new origin has independent storage',flush=True)
  ctx.close()
 browser.close()
print('PASS: migration, HTTPS hostnames and public read-only API. No real wallet, key or transaction used.')
