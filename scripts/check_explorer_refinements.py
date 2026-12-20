#!/usr/bin/env python3
"""Deterministic chart summaries, compact timeline and automatic recovery checks."""
import re
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from check_explorer import fixture, DASHBOARD, BLOCKDATA, GENESIS


def main():
    failures=[]
    DASHBOARD['blocks']=[dict(BLOCKDATA,height=120-i,hash=f'{i:096x}') for i in range(10)]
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
            page.locator('.ex-block-track').wait_for()
            assert not page.locator('.ex-health,.ex-milestone,#refresh-button,#data-freshness,#search-hint').count()
            assert page.locator('#search-input').get_attribute('placeholder')=='Block, TX or address'
            assert page.locator('[data-timeline-scroll] svg').count()==2
            assert all(not text.strip() for text in page.locator('[data-timeline-scroll]').all_text_contents())
            assert page.locator('.ex-chart-summary strong').first.inner_text()=='7 tx'
            assert '/ bin' in page.locator('.ex-chart-summary').first.inner_text()
            assert 'UTC' in page.locator('.ex-chart-summary').first.inner_text()
            track=page.locator('.ex-block-track')
            assert track.evaluate('(e)=>getComputedStyle(e).scrollbarWidth')=='none'
            assert page.locator('.ex-block-tile').first.evaluate('(e)=>getComputedStyle(e,"::after").display')=='block'
            page.get_by_role('button',name='Scroll to older blocks').click()
            page.wait_for_function('document.querySelector(".ex-block-track").scrollLeft>0')
            track.focus();page.keyboard.press('Home');page.wait_for_timeout(400)
            rect=track.bounding_box();x=rect['x']+rect['width']*.8;y=rect['y']+rect['height']*.5
            page.mouse.move(x,y);page.mouse.down();page.mouse.move(rect['x']+rect['width']*.2,y,steps=8);page.mouse.up()
            assert track.evaluate('(e)=>e.scrollLeft')>0
            assert 'view=block' not in page.url,'Dragging must not open a block'
            assert not track.get_attribute('data-chart-active')
            if width==390:page.locator('.ex-chain-section').screenshot(path='/tmp/atho-linked-blocks-mobile.png')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        failures.extend([503,503])
        page.evaluate("window.dispatchEvent(new Event('online'))")
        page.get_by_text(re.compile('Update delayed:')).wait_for()
        assert 'last successful lookup' in page.locator('#network-notice').inner_text()
        assert 'Updates interrupted' in page.locator('#connection-status').inner_text()
        # The eight-second automatic poll recovers without any refresh control.
        page.wait_for_function('document.querySelector("#connection-status").textContent.includes("Connected")',timeout=15000)
        # Missing observations do not become zeroes; explicit zeroes count.
        summary=page.evaluate("""async()=>{
          const {chart}=await import(document.querySelector('script[type=module]').src);
          const e=document.createElement('div');e.innerHTML=chart([{timestamp:1,value:0},{timestamp:2,value:null},{timestamp:3,value:6},{timestamp:4,value:100}],'value','Test','u',undefined,{start:1,end:3});
          return JSON.parse(e.querySelector('[data-chart]').dataset.chart).average;
        }""")
        assert summary==3
        browser.close()
    print('PASS: averages/ranges, linked timeline drag/arrows, removed cards, concise search and automatic recovery.')


if __name__=='__main__':main()
