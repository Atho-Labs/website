"""Main-site page/section spacing regression checks. No signing or relay."""
import argparse
from playwright.sync_api import sync_playwright, expect

parser=argparse.ArgumentParser()
parser.add_argument('--base',default='http://127.0.0.1:8081')
args=parser.parse_args()
routes=['/','/join.html','/networks.html','/roadmap.html','/contact.html',
        '/docs.html','/whitepaper.html','/simulator.html','/wallet-guide.html',
        '/webwallet/education/']
chapters=['overview','protocol','cryptography','monetary-policy','transactions-fees',
          'wallets','web-wallet','headless-binaries','nodes-mining','encrypted-p2p',
          'rpc-api','network-status','storage-sync','security','operations',
          'developer-reference','faq']
expected={'Overview','Protocol','White paper','Encrypted P2P','Headless Binaries',
          'RPC and API','Monetary Simulator','Current Status','Network Modes',
          'Build Atho','Documentation','Contact','Web Wallet','Wallet Guide',
          'Web Wallet Education','Explorer','Atho Labs','Website Repository',
          'Developer Reference','Apache 2.0','Discord','X','Telegram','Email'}
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    page=browser.new_page();errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    for width in (320,390,768,1024,1440):
        page.set_viewport_size({'width':width,'height':950})
        for route in routes:
            response=page.goto(args.base.rstrip('/')+route,wait_until='domcontentloaded')
            assert response.ok,(route,response.status)
            # Script-free education can fire DOMContentLoaded before its CSS.
            page.wait_for_function('[...document.querySelectorAll("link[rel=stylesheet]")].every(n=>n.sheet!==null)')
            page.wait_for_function('[...document.querySelectorAll(".site-header img,.app-header img")].every(n=>n.complete&&n.naturalWidth>0)')
            if route=='/webwallet/education/':
                expect(page.locator('.education-nav')).to_be_visible()
            else:
                expect(page.locator('.footer-column')).to_have_count(5)
                labels=page.locator('.footer-column a').evaluate_all('(ns)=>ns.map(n=>n.querySelector("span").textContent)')
                assert len(labels)==24 and set(labels)==expected,(route,labels)
                limit=1300 if width<=700 else 850 if width<=1000 else 700 if width<1440 else 550
                assert page.locator('.site-footer').bounding_box()['height'] < limit,(width,route,'footer too tall')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,route,'overflow')
            expect(page.locator('h1').first).to_be_visible()
            if route=='/docs.html':
                expect(page.locator('.docs-overview-card a[href="#web-wallet"]')).to_be_visible()
                assert page.locator('.docs-overview-card a').first.evaluate('n=>getComputedStyle(n).display')=='block'
            if route=='/':
                hero=page.locator('.simple-hero').bounding_box();facts=page.locator('.fact-strip').bounding_box();story=page.locator('.home-story').bounding_box()
                assert abs(facts['y']-hero['y']-hero['height']-24)<1
                assert abs(story['y']-facts['y']-facts['height']-24)<1
                assert page.locator('.fact-strip').evaluate('n=>getComputedStyle(n).borderTopWidth')=='1px'
                assert page.locator('.fact-strip div').count()==4
                columns=page.locator('.fact-strip').evaluate('n=>getComputedStyle(n).gridTemplateColumns.split(" ").map(parseFloat)')
                assert len(columns)==(2 if width<=800 else 4)
                assert max(columns)-min(columns)<1
            if width in (390,1440):
                slug=route.strip('/').replace('.html','').replace('/','-') or 'home'
                page.screenshot(path=f'/tmp/atho-site-polish-{slug}-{width}.png')
                if route=='/':
                    page.locator('.site-footer').scroll_into_view_if_needed()
                    page.screenshot(path=f'/tmp/atho-site-polish-footer-{width}.png')
        # Every documentation chapter, not just the landing view.
        if width in (390,1440):
            for chapter in chapters:
                page.goto(args.base.rstrip('/')+'/docs.html#'+chapter,wait_until='domcontentloaded')
                expect(page.locator('.docs-view-title')).to_be_visible()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,chapter)
        print(f'PASS: {width}px all ten main-site/education pages; all footer links retained.',flush=True)
    assert not errors,errors
    browser.close()
print('PASS: independent facts panel, even spacing, compact complete footer and all 17 documentation chapters. No wallet behavior changed.')
