#!/usr/bin/env python3
"""Exercise JSON snapshots with local fixtures, never real wallet/node writes."""
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright
from check_explorer import fixture, GENESIS, TX


def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-dev-shm-usage'])
        for width in (390,1280):
            page=browser.new_page(viewport={'width':width,'height':844},has_touch=width<600)
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.route('https://fonts.googleapis.com/**',lambda r:r.abort())
            page.route('https://fonts.gstatic.com/**',lambda r:r.abort())
            def handle(route):
                path=urlsplit(route.request.url).path.removeprefix('/api/v1')
                route.fulfill(json={'success':True,'network_id':'atho-testnet','genesis_hash':GENESIS,'data':fixture(path)})
            page.route(re.compile(r'http://127\.0\.0\.1:8090/api/v1/'),handle)
            page.goto(f'http://127.0.0.1:8082/explore/?view=tx&id={TX}')
            button=page.get_by_role('button',name='View JSON',exact=True)
            button.click()
            dialog=page.locator('.ex-json-dialog')
            download=dialog.get_by_text('Download JSON',exact=True)
            download.wait_for()
            assert 'tx' in dialog.locator('pre').inner_text()
            # Visibility, reconnection and timer-driven refresh cannot discard it.
            snapshot=dialog.locator('pre').inner_text()
            page.evaluate("window.dispatchEvent(new Event('online'));document.dispatchEvent(new Event('visibilitychange'))")
            page.wait_for_timeout(6500)
            assert dialog.is_visible() and dialog.locator('pre').inner_text()==snapshot
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            with page.expect_download() as result:
                download.click()
            assert result.value.suggested_filename.endswith('.json')
            dialog.get_by_role('button',name='Close JSON viewer').click()
            dialog.wait_for(state='detached')
            assert not dialog.count() and button.is_enabled()
            # A large valid response must not create an enormous wrapped DOM node.
            page.route('**/api/v1/json-large',lambda r:r.fulfill(json={'success':True,'network_id':'atho-testnet','genesis_hash':GENESIS,'data':{'payload':'x'*400000,'unsafe':'<script>alert(1)</script>'}}))
            button.evaluate("b=>b.dataset.json='/json-large'")
            button.click()
            dialog.locator('[data-json-status]').filter(has_text='Large snapshot').wait_for()
            assert len(dialog.locator('pre').inner_text())<132000
            assert dialog.locator('script').count()==0
            with page.expect_download() as result:
                download.click()
            assert len(json.loads(Path(result.value.path()).read_text())['payload'])==400000
            if width<600:
                dialog.get_by_role('button',name='Close JSON viewer').click()
            else:
                page.keyboard.press('Escape')
            dialog.wait_for(state='detached')
            assert not dialog.count()
            # Errors stay inside the viewer and the underlying explorer stays usable.
            page.route('**/api/v1/json-failure',lambda r:r.fulfill(status=404,json={'success':False,'error':'not_found'}))
            button.evaluate("b=>b.dataset.json='/json-failure'")
            button.click()
            dialog.get_by_text('Could not load JSON.',exact=True).wait_for()
            dialog.get_by_role('button',name='Close JSON viewer').click()
            dialog.wait_for(state='detached')
            assert button.is_enabled() and not errors,errors
            # Closing during fetch must not reopen the dialog on late completion.
            page.evaluate("""()=>{const original=window.fetch;window.fetch=async(...args)=>{if(String(args[0]).includes('json-slow'))await new Promise(r=>setTimeout(r,400));return original(...args)}}""")
            page.route('**/api/v1/json-slow',lambda r:r.fulfill(json={'success':True,'network_id':'atho-testnet','genesis_hash':GENESIS,'data':{'ok':True}}))
            button.evaluate("b=>b.dataset.json='/json-slow'")
            button.click()
            dialog.get_by_role('button',name='Close JSON viewer').click()
            page.wait_for_timeout(600)
            assert not dialog.count() and button.is_enabled() and not errors,errors
            page.close()
        browser.close()
    print('PASS: desktop/mobile JSON persistence, download, bounded large preview, error recovery and close controls.')


if __name__=='__main__':main()
