#!/usr/bin/env python3
"""Real Chromium numerical, responsive and interaction checks. Serve runweb.py first."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base',default='http://127.0.0.1:8082')
    args=parser.parse_args()
    errors=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-dev-shm-usage'])
        page=browser.new_page()
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(args.base+'/simulator',wait_until='networkidle')
        page.wait_for_function("document.documentElement.dataset.simulatorReady === 'true'")
        result=page.evaluate("async () => (await import('/scripts/test_monetary_engine.mjs')).results")
        print('Numerical engine:',json.dumps(result))
        assert page.locator('.lab-chart svg').count()==10
        assert page.locator('.lab-basic-fields input[type=number]').count()==4
        assert page.locator('#advanced-controls').evaluate('e=>!e.open')
        for width in [320,390,540,768,1024,1440]:
            page.set_viewport_size({'width':width,'height':900})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'),width
            for chart in page.locator('.lab-chart').all():
                if chart.is_visible():
                    assert chart.evaluate('e=>e.scrollWidth<=e.clientWidth+1'),(width,chart.get_attribute('id'))
            if width<980:
                page.locator('[data-menu-toggle]').click()
                page.wait_for_function("getComputedStyle(document.querySelector('.nav-panel')).opacity === '1'")
                assert page.locator('.nav-panel').evaluate('e=>getComputedStyle(e).backgroundColor')=='rgb(7, 9, 13)'
                page.keyboard.press('Escape')
        page.set_viewport_size({'width':390,'height':844})
        page.locator('.lab-edit-link').click()
        assert page.locator('#field-years').is_visible()
        assert page.locator('#field-years').evaluate('e=>parseFloat(getComputedStyle(e).fontSize)>=16')
        page.locator('#scenario-drawer').evaluate('e=>e.open=true')
        old=page.locator('#primary-metrics').inner_text()
        page.locator('#field-years').fill('100')
        page.wait_for_function("document.querySelector('#primary-metrics').innerText.includes('21,505,125')")
        assert page.locator('#primary-metrics').inner_text()!=old
        stable=page.locator('#primary-metrics').inner_text()
        page.locator('#field-years').fill('-1')
        assert 'years:' in page.locator('#scenario-error').inner_text()
        assert page.locator('#primary-metrics').inner_text()==stable
        page.locator('#field-years').fill('5')
        page.locator('#field-basis').select_option('exact')
        page.wait_for_function("document.querySelector('#policy-basis').innerText.includes('901,028 whole')")
        page.locator('#field-basis').select_option('protocol')
        page.locator('#field-basis').select_option('custom')
        assert page.locator('#field-blocks').is_visible()
        assert page.locator('#field-blocks').is_enabled()
        page.locator('#field-basis').select_option('protocol')
        page.locator('#field-units').evaluate("e=>{for(let n=e.parentElement;n;n=n.parentElement)if(n.tagName==='DETAILS')n.open=true;}")
        page.locator('#field-units').select_option('ATHO')
        assert abs(float(page.locator('#field-holding').input_value())-158750)<0.001
        page.locator('#field-units').select_option('USD')
        page.locator('[data-preset=nominal]').click()
        page.wait_for_function("document.querySelector('#holding-metrics').innerText.includes('$10,000')")
        page.locator('[data-preset=real]').evaluate("e=>{for(let n=e.parentElement;n;n=n.parentElement)if(n.tagName==='DETAILS')n.open=true;}")
        page.locator('[data-preset=real]').click()
        page.wait_for_function("document.querySelector('#field-inflation').value === '2'")
        page.locator('#save-scenario').click()
        assert page.locator('.saved-row').count()==1
        page.locator('#share-scenario').click()
        shared=page.url
        page.goto(shared,wait_until='networkidle')
        page.wait_for_function("document.documentElement.dataset.simulatorReady === 'true'")
        assert page.locator('#field-inflation').input_value()=='2'
        assert page.locator('#advanced-notice').evaluate('e=>!e.hidden')
        page.locator('#holdings-chart .chart-scrub').focus()
        page.keyboard.press('End')
        assert 'Years from start: 5' in page.locator('#holdings-chart .chart-inspect').inner_text()
        legend=page.locator('#supply-chart [data-series]').first
        legend.click()
        assert page.locator('#supply-chart [data-series]').first.get_attribute('aria-pressed')=='false'
        page.locator('#supply-chart [data-series]').first.click()
        with page.expect_download() as info:
            page.locator('#supply-chart [data-export=csv]').click()
        assert info.value.suggested_filename.endswith('.csv')
        with page.expect_download() as info:
            page.locator('#supply-chart [data-export=png]').click()
        assert info.value.suggested_filename.endswith('.png')
        page.locator('#scenario-drawer').evaluate('e=>e.open=true')
        page.locator('#reset-scenario').click()
        page.locator('#scenario-drawer').evaluate('e=>e.open=false')
        page.screenshot(path='/tmp/atho-simulator-mobile.png',full_page=True)
        page.set_viewport_size({'width':1440,'height':1000})
        page.locator('#scenario-drawer').evaluate('e=>e.open=true')
        page.goto(args.base+'/simulator',wait_until='networkidle')
        page.wait_for_function("document.documentElement.dataset.simulatorReady === 'true'")
        page.screenshot(path='/tmp/atho-simulator-desktop.png',full_page=True)
        page.goto(args.base+'/',wait_until='networkidle')
        assert page.locator('.simple-hero a[href="./explore/"]').count()==1
        assert page.locator('.footer-column a[href="./simulator"]').count()==1
        browser.close()
    assert not errors,errors
    print('PASS: simulator engine, six widths, mobile menus, validated edits, presets, units, sharing, scrubber, legend and CSV/PNG downloads')


if __name__=='__main__':main()
