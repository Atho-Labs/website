#!/usr/bin/env python3
"""Deterministic chart summaries, timeline, snapshots and outage UI checks."""
import re
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from check_explorer import fixture, DASHBOARD, BLOCKDATA, GENESIS


def main():
    failures=[]
    DASHBOARD['blocks']=[dict(BLOCKDATA,height=120-i,hash=f'{i:096x}') for i in range(10)]
    DASHBOARD['status']['peer_count']=3
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-dev-shm-usage'])
        page=browser.new_page(has_touch=True)
        page.route('https://fonts.googleapis.com/**',lambda r:r.abort())
        page.route('https://fonts.gstatic.com/**',lambda r:r.abort())
        def handle(route):
            path=urlsplit(route.request.url).path.removeprefix('/api/v1')
            if path=='/explorer/dashboard' and failures:
                failures.pop();route.fulfill(status=503,json={'success':False,'error':'node_busy'});return
            route.fulfill(json={'success':True,'network_id':'atho-testnet','genesis_hash':GENESIS,'data':fixture(path)})
        page.route(re.compile(r'http://127\.0\.0\.1:8090/api/v1/'),handle)
        for width in (320,390,1440):
            page.set_viewport_size({'width':width,'height':900})
            page.goto('http://127.0.0.1:8082/explore/')
            page.locator('.ex-health').wait_for()
            assert '3 connected peers' in page.locator('.ex-health').inner_text()
            assert page.locator('.ex-chart-summary strong').first.inner_text()=='7 tx'
            assert '/ bin' in page.locator('.ex-chart-summary').first.inner_text()
            assert 'UTC' in page.locator('.ex-chart-summary').first.inner_text()
            track=page.locator('.ex-block-track')
            assert track.evaluate('(e)=>getComputedStyle(e).scrollbarWidth')=='none'
            page.get_by_role('button',name='Scroll to older blocks').click()
            page.wait_for_function('document.querySelector(".ex-block-track").scrollLeft>0')
            track.focus();page.keyboard.press('Home');page.wait_for_timeout(400)
            rect=track.bounding_box();x=rect['x']+rect['width']*.8;y=rect['y']+rect['height']*.5
            page.mouse.move(x,y);page.mouse.down();page.mouse.move(rect['x']+rect['width']*.2,y,steps=8);page.mouse.up()
            assert track.evaluate('(e)=>e.scrollLeft')>0
            assert 'view=block' not in page.url,'Dragging must not open a block'
            assert not track.get_attribute('data-chart-active')
            page.get_by_role('button',name='Share milestone',exact=True).click()
            dialog=page.locator('.ex-milestone-dialog')
            if width==390:dialog.screenshot(path='/tmp/atho-milestone-mobile.png')
            assert dialog.locator('canvas').get_attribute('width')=='1200'
            with page.expect_download() as download:dialog.get_by_role('button',name='Download image').click()
            assert download.value.suggested_filename=='atho-testnet-block-100.png'
            assert open(download.value.path(),'rb').read(8)==b'\x89PNG\r\n\x1a\n'
            if width==1440:
                page.evaluate("""()=>{
                  Object.defineProperty(navigator,'canShare',{configurable:true,value:()=>true});
                  Object.defineProperty(navigator,'share',{configurable:true,value:async data=>{window.sharedMilestone={title:data.title,files:data.files?.length,type:data.files?.[0]?.type}}});
                }""")
                dialog.get_by_role('button',name='Share',exact=True).click()
                page.wait_for_function('window.sharedMilestone?.files===1')
                assert page.evaluate('sharedMilestone.type')=='image/png'
                assert 'Testnet' in page.evaluate('sharedMilestone.title')
                page.context.grant_permissions(['clipboard-read','clipboard-write'])
                dialog.get_by_role('button',name='Copy link',exact=True).click()
                page.wait_for_function('navigator.clipboard.readText().then(text=>text.endsWith("view=block&id=100"))')
            dialog.get_by_role('button',name='Close',exact=True).click()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        failures.extend([503,503])
        page.locator('#refresh-button').click()
        page.locator('#data-freshness').wait_for(state='visible')
        assert 'Stale data' in page.locator('#data-freshness').inner_text()
        assert 'Last loaded' in page.locator('#data-freshness').inner_text()
        page.screenshot(path='/tmp/atho-stale-warning.png')
        assert page.get_by_role('button',name='Share milestone',exact=True).is_disabled()
        assert 'Updates interrupted' in page.locator('#connection-status').inner_text()
        page.get_by_role('button',name='Retry now',exact=True).click()
        page.locator('#data-freshness').wait_for(state='hidden')
        assert page.get_by_role('button',name='Share milestone',exact=True).is_enabled()
        assert 'Connected' in page.locator('#connection-status').inner_text()
        # Missing observations do not become zeroes; explicit zeroes count.
        summary=page.evaluate("""async()=>{
          const {chart}=await import(document.querySelector('script[type=module]').src);
          const e=document.createElement('div');e.innerHTML=chart([{timestamp:1,value:0},{timestamp:2,value:null},{timestamp:3,value:6},{timestamp:4,value:100}],'value','Test','u',undefined,{start:1,end:3});
          return JSON.parse(e.querySelector('[data-chart]').dataset.chart).average;
        }""")
        assert summary==3
        browser.close()
    print('PASS: averages/ranges, timeline drag, responsive health, milestone PNG download, stale warning and recovery.')


if __name__=='__main__':main()
