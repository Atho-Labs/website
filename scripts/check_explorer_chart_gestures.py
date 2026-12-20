#!/usr/bin/env python3
"""Real touch gesture, bounded zoom and semantic-color browser regressions."""
import re
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from check_explorer import fixture, GENESIS, SERIES


def main():
    template=SERIES['points'][0]
    SERIES['points']=[dict(template,timestamp=SERIES['start']+i*3600,end=min(SERIES['end'],SERIES['start']+(i+1)*3600),transactions=i%17) for i in range(169)]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-dev-shm-usage'])
        for width in (320,390,430):
            page=browser.new_page(viewport={'width':width,'height':900},has_touch=True,is_mobile=True)
            page.route('https://fonts.googleapis.com/**',lambda r:r.abort())
            page.route('https://fonts.gstatic.com/**',lambda r:r.abort())
            page.route(re.compile(r'http://127\.0\.0\.1:8090/api/v1/'),lambda r:r.fulfill(json={'success':True,'network_id':'atho-testnet','genesis_hash':GENESIS,'data':fixture(urlsplit(r.request.url).path.removeprefix('/api/v1'))}))
            page.goto('http://127.0.0.1:8082/explore/?view=stats')
            page.locator('[data-expand-chart]').first.click()
            dialog=page.locator('.ex-chart-dialog');stage=dialog.locator('.ex-chart-stage');cdp=page.context.new_cdp_session(page)
            def pinch(first,last,shift=0):
                rect=stage.locator('svg').bounding_box();x=rect['x']+rect['width']/2;y=rect['y']+rect['height']/2
                def points(spread,offset):return [dict(x=x-rect['width']*spread/2+offset,y=y,id=1),dict(x=x+rect['width']*spread/2+offset,y=y,id=2)]
                cdp.send('Input.dispatchTouchEvent',dict(type='touchStart',touchPoints=points(first,0)))
                for step in range(1,7):
                    cdp.send('Input.dispatchTouchEvent',dict(type='touchMove',touchPoints=points(first+(last-first)*step/6,rect['width']*shift*step/6)))
                    page.wait_for_timeout(18)
                cdp.send('Input.dispatchTouchEvent',dict(type='touchEnd',touchPoints=[]))
            pinch(.25,.65)
            zoom=float(dialog.locator('[data-zoom-level]').inner_text().replace('×',''))
            assert 1<zoom<3,'A single pinch must zoom gradually, not jump to the limit'
            before=float(stage.get_attribute('data-range-start'))
            pinch(.35,.35,shift=-.1)
            assert float(stage.get_attribute('data-range-start'))>before,'Two fingers must pan the zoomed time range'
            assert abs(float(dialog.locator('[data-zoom-level]').inner_text().replace('×',''))-zoom)<.03
            pinch(.65,.25)
            assert float(dialog.locator('[data-zoom-level]').inner_text().replace('×',''))<=1.02,'Reverse pinch must zoom back out'
            for _ in range(8):dialog.get_by_role('button',name='Zoom in',exact=True).click(force=True)
            assert float(dialog.locator('[data-zoom-level]').inner_text().replace('×',''))<=32
            assert stage.locator('svg').count()==1
            assert dialog.evaluate('(e)=>e.scrollWidth<=e.clientWidth+1')
            assert stage.evaluate('(e)=>e.scrollWidth<=e.clientWidth+1')
            assert page.evaluate('visualViewport.scale')==1,'Chart gestures must not zoom the page'
            assert stage.locator('svg').evaluate('(e)=>getComputedStyle(e).overflow')=='hidden'
            dialog.get_by_role('button',name='Reset',exact=True).click()
            assert dialog.locator('[data-zoom-level]').inner_text()=='1×'
            if width==390:dialog.screenshot(path='/tmp/atho-polished-chart-mobile.png')
            page.keyboard.press('Escape')
            page.goto('http://127.0.0.1:8082/explore/')
            page.locator('.ex-id-tx').first.wait_for()
            assert page.locator('.ex-id-tx>a').first.evaluate('(e)=>getComputedStyle(e).color')!=page.locator('.ex-amount-fee').first.evaluate('(e)=>getComputedStyle(e).color')
            assert page.locator('#search-input').get_attribute('placeholder')=='Block, TX or Address'
            print('PASS touch chart gestures/colors',width,flush=True)
            page.close()
        browser.close()


if __name__=='__main__':main()
