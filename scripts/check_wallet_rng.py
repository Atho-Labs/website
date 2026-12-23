"""Functional failure check of browser crypto availability; no funds or secrets."""
from playwright.sync_api import sync_playwright,expect

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    context=browser.new_context()
    def unavailable(route):
        response=route.fetch()
        route.fulfill(response=response,body="Object.defineProperty(globalThis.crypto,'getRandomValues',{value(){throw new Error('Synthetic RNG unavailable');}});\n"+response.text())
    context.route('**/webwallet/assets/worker.mjs',unavailable)
    page=context.new_page();page.goto('http://127.0.0.1:8081/webwallet/')
    expect(page.get_by_role('heading',name='Wallet unavailable',exact=True)).to_be_visible(timeout=30000)
    assert page.get_by_role('button',name='Create wallet',exact=True).count()==0
    assert page.get_by_label('Vault password',exact=True).count()==0
    browser.close()
print('PASS: unavailable browser cryptographic RNG prevents wallet initialization; no weak fallback, key generation or sends.')
