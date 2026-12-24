"""Homepage presentation checks. Fresh browser; no wallets or transactions."""
import argparse
from playwright.sync_api import sync_playwright, expect

parser=argparse.ArgumentParser()
parser.add_argument('--base',default='http://127.0.0.1:8081')
args=parser.parse_args()
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    for scale in (1,2):
        context=browser.new_context(device_scale_factor=scale)
        page=context.new_page();errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        for width in (320,390,768,1440,1920):
            page.set_viewport_size({'width':width,'height':1000})
            response=page.goto(args.base.rstrip('/')+'/',wait_until='networkidle')
            assert response.ok
            expect(page.locator('.simple-hero h1')).to_have_text('Digital cash.Built for everyday use.')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,scale)
            expect(page.locator('.simple-hero a[href="./webwallet/"]')).to_be_visible()
            expect(page.locator('.simple-hero a[href="./explore/"]')).to_be_visible()
            for selector in ('.simple-hero-grid','.simple-hero-orbit'):
                assert page.locator(selector).evaluate('n=>getComputedStyle(n).animationName')=='none'
                assert page.locator(selector).get_attribute('aria-hidden')=='true'
            # Decoration cannot intercept the CTA hit target.
            assert page.locator('.simple-hero a').first.evaluate('n=>{const r=n.getBoundingClientRect();return n.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));}')
            if scale==1 and width in (390,1440):
                page.screenshot(path=f'/tmp/atho-home-polish-{width}.png')
            page.emulate_media(reduced_motion='reduce')
            assert page.locator('.simple-hero').evaluate('n=>getComputedStyle(n,"::before").transitionDuration')=='0s'
            page.emulate_media(reduced_motion='no-preference')
        assert not errors,errors
        context.close()
    browser.close()
print('PASS: homepage layout, unchanged hero/CTAs, non-blocking decoration, reduced motion and crisp 1×/2× rendering at 320–1920px.')
