#!/usr/bin/env python3
"""Responsive production-hostname smoke checks in a fresh browser; no funds."""
import argparse
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base',default='https://atho.io')
parser.add_argument('--resolve',help='Test-only DNS override; HTTPS remains verified')
args=parser.parse_args()
base=args.base.rstrip('/')
hostname=urlsplit(base).hostname
with sync_playwright() as p:
    options=['--host-resolver-rules=MAP '+hostname+' '+args.resolve] if args.resolve else []
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True,args=options)
    context=browser.new_context()
    page=context.new_page();page.set_default_timeout(20000)
    errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
    for width in (320,390,768,1440):
        page.set_viewport_size({'width':width,'height':900})
        for route in ('/','/webwallet/','/webwallet/education/','/explore/'):
            response=page.goto(base+route,wait_until='domcontentloaded')
            assert response.status==200,(width,route,response.status)
            expect(page.locator('body')).to_be_visible()
            if route=='/webwallet/':
                expect(page.get_by_role('button',name='Create wallet',exact=True)).to_be_visible()
                expect(page.get_by_role('button',name='Import wallet',exact=True)).to_be_visible()
                assert page.locator('script[src*="cloudflareinsights"]').count()==0
            elif route=='/webwallet/education/':
                assert page.locator('script').count()==0
                expect(page.locator('.education-nav')).to_be_visible()
            elif route=='/explore/':
                expect(page.locator('#connection-status')).to_contain_text('Connected')
            else:
                expect(page.locator('.simple-hero')).to_be_visible()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,route)
            if width in (390,1440) and route in ('/webwallet/','/explore/'):
                name='wallet' if route=='/webwallet/' else 'explorer'
                page.screenshot(path=f'/tmp/atho-cloudflare-{name}-{width}.png')
            print(f'PASS: {width}px {route}',flush=True)
    assert not errors,errors
    browser.close()
print('PASS: fresh-browser mobile/desktop layouts, live Explorer connection, wallet startup and no injected wallet scripts. No funds or user profile accessed.')
