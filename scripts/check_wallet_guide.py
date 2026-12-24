"""Public guide/navigation layout checks; no wallet secrets or transactions."""
import argparse
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument('--base', default='http://127.0.0.1:8081')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/opt/google/chrome/chrome', headless=True)
    page = browser.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    for width in (320, 390, 768, 1440):
        page.set_viewport_size({'width': width, 'height': 950})
        response = page.goto(args.base.rstrip('/') + '/wallet-guide.html')
        assert response.ok
        expect(page.locator('h1')).to_have_text('Your first payment.Your backup plan.')
        expect(page.locator('#footer-columns')).to_contain_text('Wallet Guide')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        for path in page.locator('a[href]').evaluate_all('(nodes)=>nodes.map(n=>n.getAttribute("href"))'):
            parsed = urlsplit(path)
            if parsed.scheme or parsed.netloc:
                continue
            if parsed.path:
                target = root / parsed.path.lstrip('/')
                assert target.is_file() or target.with_suffix('.html').is_file() or (target / 'index.html').is_file(), path
            elif parsed.fragment:
                assert page.locator('[id="' + parsed.fragment + '"]').count(), path
        page.get_by_text('A signed payment is already saved', exact=True).click()
        expect(page.locator('details[open]')).to_contain_text('A timeout does not prove rejection')
        if width in (390, 1440):
            page.screenshot(path=f'/tmp/atho-wallet-guide-{width}.png', full_page=True)
    page.goto(args.base.rstrip('/') + '/')
    expect(page.get_by_role('link', name='Read the Wallet Guide', exact=True)).to_have_attribute('href', './wallet-guide')
    assert page.locator('.nav-dropdown-panel a[href="./webwallet/education/"]').count() == 1
    assert not errors, errors
    browser.close()
print('PASS: guide links, shared navigation/footer, help disclosures and 320–1440px layouts.')
