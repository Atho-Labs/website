"""Disposable-browser checks for the real explorer and isolated geography states."""
import argparse
import functools
import json
from pathlib import Path
import sys
import tempfile
import threading
import time

from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from runweb import CleanURLHandler, ThreadedHTTPServer

GENESIS='000049dbe2985cfffd77f44f96633536f97b2c7a8b125664dd2be4a9e96dfe21651222880fe5d5c45402084c066072a7'

class QuietHandler(CleanURLHandler):
    def log_message(self,*args):pass

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base')
    parser.add_argument('--screenshots',type=Path)
    args=parser.parse_args()
    server=None
    if args.base:base=args.base.rstrip('/')
    else:
        server=ThreadedHTTPServer(('127.0.0.1',0),functools.partial(QuietHandler,directory=str(ROOT)))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        base=f'http://127.0.0.1:{server.server_port}'
    # Deterministic fixtures; this check never contacts a live node or wallet.
    from check_explorer import DASHBOARD
    dashboard={'success':True,'network_id':'atho-mainnet','genesis_hash':GENESIS,'data':DASHBOARD}
    sample=dict(scope='observer_union',observed_at=int(time.time()),unique_public_ips=29,unknown_ips=1,ready_connections=91,ipv4_peers=26,ipv6_peers=3,inbound_connections=70,outbound_connections=19,unknown_direction_connections=2,details_complete=True,countries=[dict(code='US',count=17,ipv4=15,ipv6=2,connections=50,observers=4),dict(code='DE',count=7,ipv4=7,ipv6=0,connections=24,observers=3),dict(code='AU',count=4,ipv4=3,ipv6=1,connections=14,observers=2)],database_edition='2026-12',geolocation_available=True,excluded_connections=2,refresh_seconds=60,observers_available=4,observers_expected=4)
    state={'sample':sample,'failure':False,'requests':0}
    try:
        with sync_playwright() as p,tempfile.TemporaryDirectory(prefix='atho-map-qa-') as temp:
            browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True)
            shots=args.screenshots or Path(temp);shots.mkdir(parents=True,exist_ok=True)
            def route_api(route):
                if route.request.url.split('?')[0].endswith('/explorer/node-map'):
                    state['requests']+=1
                    payload={'success':True,'network_id':'atho-mainnet','genesis_hash':GENESIS,'data':state['sample']}
                    if state['failure']:payload={'success':False,'error':'map_observers_unavailable'}
                    route.fulfill(status=503 if state['failure'] else 200,json=payload,headers={'Access-Control-Allow-Origin':'*'})
                elif route.request.url.split('?')[0].endswith('/explorer/dashboard'):
                    route.fulfill(json=dashboard,headers={'Access-Control-Allow-Origin':'*'})
                else:route.abort()
            for width in (320,390,540,768,1024,1440,1920):
                page=browser.new_page(viewport={'width':width,'height':1000},is_mobile=width<540,has_touch=width<540)
                errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.route('**/api/v1/**',route_api)
                page.goto(base+'/explore/?view=overview',wait_until='networkidle')
                expect(page.locator('.ex-node-world')).to_be_visible()
                expect(page.locator('.ex-node-stats>div').first.locator('strong')).to_have_text('29')
                expect(page.locator('.ex-node-stats>div').nth(1).locator('strong')).to_have_text('91')
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
                assert page.locator('.ex-node-panel').evaluate('n=>n.nextElementSibling.querySelector("h2").textContent')=='Mempool'
                page.locator('.ex-node-country-list button[data-map-country="DE"]').click()
                expect(page.locator('.ex-node-selection strong')).to_have_text('Germany')
                expect(page.locator('.ex-node-selection span')).to_contain_text('7 observed')
                expect(page.locator('.ex-node-selection .ex-node-facts dd')).to_have_text(['7','0','24','3'])
                if width<=900:
                    expect(page.locator('.ex-node-stats')).to_be_hidden()
                    expect(page.locator('.ex-node-selection')).to_be_hidden()
                    expect(page.locator('.ex-node-method')).to_be_hidden()
                    expect(page.locator('.ex-node-compact-summary')).to_be_visible()
                    expect(page.locator('.ex-node-compact-selection')).to_have_text('Germany · 7 observed public IPs')
                    expect(page.get_by_role('link',name='Detailed network view')).to_be_visible()
                page.locator('[data-node-zoom="in"]').click()
                expect(page.locator('[data-node-zoom-label]')).to_contain_text('2×')
                if width==390:
                    calls=state['requests']
                    page.evaluate("scrollTo({top:document.querySelector('.ex-node-panel').offsetTop+80,behavior:'instant'})")
                    page.wait_for_timeout(100)
                    before=page.locator('.ex-node-panel').evaluate('n=>n.getBoundingClientRect().top')
                    page.wait_for_timeout(8500)
                    after=page.locator('.ex-node-panel').evaluate('n=>n.getBoundingClientRect().top')
                    assert abs(after-before)<2,('Dashboard refresh moved map',before,after)
                    expect(page.locator('[data-node-zoom-label]')).to_contain_text('2×')
                    expect(page.locator('[data-node-zoom="in"]')).to_be_focused()
                    assert state['requests']==calls,'Dashboard refresh must not refetch geography or reset its controls'
                page.locator('.ex-node-country-list button[data-map-country="US"]').click()
                page.locator('.ex-node-pin[data-map-country="DE"] circle:not(.ex-node-halo)').click()
                expect(page.locator('.ex-node-selection strong')).to_have_text('Germany')
                page.locator('[data-node-zoom="reset"]').click()
                expect(page.locator('[data-node-zoom-label]')).to_contain_text('1×')
                page.locator('[data-expand-node-map]').click()
                dialog=page.locator('.ex-node-dialog')
                expect(dialog).to_be_visible()
                assert dialog.evaluate('n=>n.scrollWidth<=n.clientWidth+1'),width
                dialog.locator('[data-map-country="AU"]').filter(has=page.locator('span')).click()
                expect(dialog.locator('.ex-node-selection strong')).to_have_text('Australia')
                page.keyboard.press('Escape');expect(dialog).to_have_count(0)
                expect(page.locator('[data-expand-node-map]')).to_be_focused()
                page.locator('.ex-node-panel').screenshot(path=str(shots/f'node-map-{width}.png'))
                page.goto(base+'/explore/network/',wait_until='networkidle')
                expect(page.locator('.ex-node-world')).to_be_visible()
                expect(page.locator('.ex-node-deep')).to_be_visible()
                expect(page.locator('.ex-node-stats')).to_be_visible()
                page.locator('.ex-node-country-list button[data-map-country="DE"]').click()
                expect(page.locator('.ex-node-selection .ex-node-facts')).to_be_visible()
                expect(page.locator('.ex-node-selection .ex-node-facts dd')).to_have_text(['7','0','24','3'])
                expect(page.get_by_role('heading',name='Archive response health')).to_be_visible()
                assert page.locator('meta[property="og:image"]').get_attribute('content').endswith('network-share-card.png?v=1')
                assert page.locator('link[rel="canonical"]').get_attribute('href').endswith('/explore/network/')
                assert not errors,errors
                page.close();print(f'PASS overview + network, country selection, zoom, dialog, focus: {width}px')
            # Reloads wait for the asynchronous map before restoring the viewport.
            # New-view navigation still starts at the top; Back restores that entry.
            for width in (390,768,1440):
                page=browser.new_page(viewport={'width':width,'height':900})
                page.route('**/api/v1/**',route_api)
                page.goto(base+'/explore/?view=overview',wait_until='networkidle')
                expect(page.locator('.ex-node-world')).to_be_visible()
                page.evaluate("scrollTo({top:scrollY+document.querySelector('.ex-node-panel').getBoundingClientRect().top+70,behavior:'instant'})")
                page.wait_for_timeout(150)
                before=page.locator('.ex-node-panel').evaluate('n=>n.getBoundingClientRect().top')
                page.reload(wait_until='networkidle')
                expect(page.locator('.ex-node-world')).to_be_visible()
                page.wait_for_timeout(150)
                after=page.locator('.ex-node-panel').evaluate('n=>n.getBoundingClientRect().top')
                assert abs(after-before)<2,('Reload lost map position',width,before,after)
                # Invoke the same accessible link without Playwright first scrolling
                # it into view, to verify navigation isn't reusing the old offset.
                page.get_by_role('link',name='Detailed network view').evaluate('n=>n.click()')
                expect(page.locator('.ex-node-deep')).to_be_visible()
                assert page.evaluate('scrollY')<2,'New view must start at top'
                page.go_back(wait_until='networkidle')
                expect(page.locator('.ex-node-compact-selection')).to_have_count(1)
                page.wait_for_timeout(150)
                after=page.locator('.ex-node-panel').evaluate('n=>n.getBoundingClientRect().top')
                assert abs(after-before)<2,('Back lost map position',width,before,after)
                if width==390:
                    held=[]
                    def hold_geography(route):
                        if route.request.url.split('?')[0].endswith('/explorer/node-map'):held.append(route)
                        else:route_api(route)
                    page.unroute('**/api/v1/**',route_api)
                    page.route('**/api/v1/**',hold_geography)
                    page.reload(wait_until='domcontentloaded')
                    expect(page.locator('.ex-node-map')).to_be_visible()
                    page.wait_for_timeout(250)
                    assert held,'Geography request should still be waiting'
                    page.mouse.wheel(0,-200)
                    page.wait_for_timeout(100)
                    page.evaluate("scrollTo({top:0,behavior:'instant'})")
                    for request in held:route_api(request)
                    expect(page.locator('.ex-node-world')).to_be_visible()
                    page.wait_for_timeout(150)
                    assert page.evaluate('scrollY')<2,'Late map response must not undo a user scroll'
                page.close();print(f'PASS browser reload, new-view top and Back viewport restoration: {width}px')
            # Real one-minute cadence, including expanded maps, with virtual time.
            page=browser.new_page(viewport={'width':390,'height':1000});page.clock.install();page.route('**/api/v1/**',route_api)
            page.goto(base+'/explore/network/',wait_until='networkidle')
            expect(page.locator('.ex-node-world')).to_be_visible()
            page.locator('[data-expand-node-map]').click()
            calls=state['requests'];state['sample']={**sample,'observed_at':sample['observed_at']+61,'ready_connections':95,'outbound_connections':23}
            page.clock.fast_forward(59000)
            assert state['requests']==calls,'No early map polling'
            page.clock.fast_forward(2000)
            expect(page.locator('.ex-node-dialog .ex-node-stats>div').nth(1).locator('strong')).to_have_text('95')
            assert state['requests']==calls+1,'One coalesced geography fetch per minute for inline and modal'
            page.keyboard.press('Escape')
            expect(page.locator('.ex-node-stats>div').nth(1).locator('strong')).to_have_text('95')
            calls=state['requests']
            page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true})")
            page.clock.fast_forward(61000)
            assert state['requests']==calls,'Hidden tabs must not poll geography'
            state['sample']={**sample,'observed_at':sample['observed_at']+122,'ready_connections':99,'outbound_connections':27}
            page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});document.dispatchEvent(new Event('visibilitychange'))")
            expect(page.locator('.ex-node-stats>div').nth(1).locator('strong')).to_have_text('99')
            assert state['requests']==calls+1,'Visibility return coalesces the map and dashboard catch-up'
            page.close();state['sample']=sample
            print('PASS minute cadence, expanded live updates, hidden-tab pause and visibility catch-up; one shared request')
            # The API cache can be stamped milliseconds after the map cache.
            # Exactly at 60s, the map must bypass that still-young inner cache.
            page=browser.new_page();page.clock.install()
            page.route('**/map-cache-boundary',lambda r:r.fulfill(content_type='text/html',body='<html><body></body></html>'))
            page.goto(base+'/map-cache-boundary')
            page.evaluate('''async sample=>{
                const {nodeMapPanel,setupNodeMaps}=await import('/assets/js/explorer-node-map.mjs?v=5');
                document.body.innerHTML=nodeMapPanel();window.wireCalls=0;
                let cached,at=0;
                const loader=async(path,ttl)=>{
                    if(cached&&Date.now()-at<ttl)return cached;
                    window.wireCalls++;at=Date.now()+2;
                    return cached={...sample,observed_at:Math.floor(Date.now()/1000),ready_connections:90+window.wireCalls};
                };
                await setupNodeMaps(document.body,loader);
            }''',sample)
            expect(page.locator('.ex-node-stats>div').nth(1).locator('strong')).to_have_text('91')
            page.clock.fast_forward(60000)
            expect(page.locator('.ex-node-stats>div').nth(1).locator('strong')).to_have_text('92')
            assert page.evaluate('window.wireCalls')==2
            page.close();print('PASS exact-minute cache boundary with 2ms API-cache skew')
            for label,updates in [('empty',dict(unique_public_ips=0,unknown_ips=0,countries=[])),('unknown',dict(unique_public_ips=29,unknown_ips=29,countries=[],geolocation_available=False,database_edition=None)),('partial',dict(observers_available=2)),('stale',dict(observed_at=int(time.time())-300)),('invalid',dict(unique_public_ips=999)),('unavailable',{}),('older-observer',dict(details_complete=False,ready_connections=None,ipv4_peers=None,ipv6_peers=None))]:
                state['sample']={**sample,**updates};state['failure']=label=='unavailable'
                page=browser.new_page(viewport={'width':390,'height':1000});page.route('**/api/v1/**',route_api)
                page.goto(base+'/explore/?view=overview',wait_until='networkidle')
                if label in ('invalid','unavailable'):expect(page.locator('.ex-node-unavailable')).to_be_visible()
                else:
                    expect(page.locator('.ex-node-world')).to_be_visible()
                    if label in ('unknown','partial','stale'):expect(page.locator('.ex-node-warning')).to_be_visible()
                expect(page.get_by_role('heading',name='Mempool',exact=True)).to_be_visible()
                page.close();print('PASS state:',label)
            browser.close()
    finally:
        if server:server.shutdown();server.server_close()

if __name__=='__main__':main()
