#!/usr/bin/env python3
"""Deterministic browser fault injection; never writes to a real node."""
import re
from collections import Counter
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from check_explorer import fixture, GENESIS, TX, ADDRESS


def main():
    faults, calls = {}, Counter()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-dev-shm-usage'])
        page=browser.new_page(viewport={'width':390,'height':900})
        page.route('https://fonts.googleapis.com/**',lambda r:r.abort())
        page.route('https://fonts.gstatic.com/**',lambda r:r.abort())
        def handle(route):
            path=urlsplit(route.request.url).path.removeprefix('/api/v1')
            calls[path]+=1
            errors=faults.get(path,[])
            status=errors.pop(0) if errors else 200
            if status!=200:
                route.fulfill(status=status,json={'success':False,'error':'not_found' if status==404 else 'node_busy'})
                return
            route.fulfill(json={'success':True,'network_id':'atho-mainnet','genesis_hash':GENESIS,'data':fixture(path)})
        page.route(re.compile(r'http://127\.0\.0\.1:8090/api/v1/'),handle)
        # Detail pages remain independent of dashboard analytics/mempool failure.
        faults['/explorer/dashboard']=[503]*20
        for view,identifier in [('tx',TX),('address',ADDRESS),('block','120')]:
            page.goto(f'http://127.0.0.1:8082/explore/?view={view}&id={identifier}')
            page.wait_for_function('document.querySelector("#explorer-view").getAttribute("aria-busy")==="false"')
            assert not page.locator('.ex-error').count()
        assert calls['/explorer/dashboard']==0
        # One bounded retry for a temporary failure; no retry for a genuine 404.
        faults['/status']=[503]
        before=calls['/status']
        assert page.evaluate("async()=>{const m=await import(document.querySelector('script[type=module]').src);return (await m.api('/status?retry=1',0)).height;}")==120
        assert calls['/status']==before+2
        faults['/status']=[404]
        before=calls['/status']
        code=page.evaluate("async()=>{const m=await import(document.querySelector('script[type=module]').src);try{await m.api('/status?missing=1',0)}catch(e){return e.code}}")
        assert code=='not_found' and calls['/status']==before+1
        oversized=[]
        def huge(route):
            oversized.append(1)
            route.fulfill(content_type='application/json',body=' '*(4*1024*1024)+'x')
        page.route('**/api/v1/status?oversize=1',huge)
        code=page.evaluate("async()=>{const m=await import(document.querySelector('script[type=module]').src);try{await m.api('/status?oversize=1',0)}catch(e){return e.code}}")
        assert code=='response_too_large' and len(oversized)==1
        # A failed background refresh keeps its last successful data, marked stale.
        faults['/block/height/120/summary']=[503,503]
        page.evaluate("window.dispatchEvent(new Event('online'))")
        page.get_by_text(re.compile('Update delayed:')).wait_for()
        assert not page.locator('.ex-error').count()
        assert 'last successful lookup' in page.locator('#network-notice').inner_text()
        page.evaluate("window.dispatchEvent(new Event('online'))")
        page.wait_for_function('document.querySelector("#network-notice").textContent.startsWith("Mainnet")')
        # A transient tx lookup must not be misclassified as a block hash.
        unknown='9'*96
        faults['/tx/'+unknown+'/summary']=[503,503]
        page.locator('#search-input').fill(unknown)
        page.locator('#explorer-search').evaluate('(f)=>f.requestSubmit()')
        page.get_by_text('The network data service is busy. Please try again shortly.',exact=True).wait_for()
        assert calls['/block/hash/'+unknown+'/summary']==0
        # Confirmed tx misses do fall back to block search, including uppercase input.
        faults['/tx/'+unknown+'/summary']=[404]
        page.locator('#search-input').fill(unknown.upper())
        page.locator('#explorer-search').evaluate('(f)=>f.requestSubmit()')
        page.wait_for_url(re.compile(r'view=block&(?:network=mainnet&)?id='+unknown))
        assert calls['/block/hash/'+unknown+'/summary']>=1
        browser.close()
    print('PASS: isolated detail lookups, bounded retry, 404 handling, stale recovery and hash fallback.')


if __name__=='__main__':main()
