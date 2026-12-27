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
    sample=dict(scope='observer_union',observed_at=int(time.time()),unique_public_ips=29,unknown_ips=1,countries=[dict(code='US',count=17),dict(code='DE',count=7),dict(code='AU',count=4)],database_edition='2026-12',geolocation_available=True,excluded_connections=2,refresh_seconds=60,observers_available=4,observers_expected=4)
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
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
                assert page.locator('.ex-node-panel').evaluate('n=>n.nextElementSibling.querySelector("h2").textContent')=='Mempool'
                page.locator('.ex-node-country-list button[data-map-country="DE"]').click()
                expect(page.locator('.ex-node-selection strong')).to_have_text('Germany')
                expect(page.locator('.ex-node-selection span')).to_contain_text('7 observed')
                page.locator('[data-node-zoom="in"]').click()
                expect(page.locator('[data-node-zoom-label]')).to_contain_text('2×')
                if width==390:
                    calls=state['requests']
                    page.wait_for_timeout(8500)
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
                page.goto(base+'/explore/?view=network',wait_until='networkidle')
                expect(page.locator('.ex-node-world')).to_be_visible()
                assert not errors,errors
                page.close();print(f'PASS overview + network, country selection, zoom, dialog, focus: {width}px')
            for label,updates in [('empty',dict(unique_public_ips=0,unknown_ips=0,countries=[])),('unknown',dict(unique_public_ips=29,unknown_ips=29,countries=[],geolocation_available=False,database_edition=None)),('partial',dict(observers_available=2)),('stale',dict(observed_at=int(time.time())-300)),('invalid',dict(unique_public_ips=999)),('unavailable',{})]:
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
