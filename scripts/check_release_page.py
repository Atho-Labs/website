"""Disposable-browser release presentation checks; no wallet access or downloads."""
import argparse
import functools
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runweb import CleanURLHandler, ThreadedHTTPServer

GENESIS = '000049dbe2985cfffd77f44f96633536f97b2c7a8b125664dd2be4a9e96dfe21651222880fe5d5c45402084c066072a7'


class PreviewHandler(CleanURLHandler):
    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--screenshots', type=Path)
    args = parser.parse_args()
    server = ThreadedHTTPServer(('127.0.0.1', 0),
        functools.partial(PreviewHandler, directory=str(ROOT)))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}'
    try:
        with tempfile.TemporaryDirectory(prefix='atho-release-browser-') as temporary, sync_playwright() as p:
            screenshots = args.screenshots or Path(temporary)
            screenshots.mkdir(parents=True, exist_ok=True)
            browser = p.chromium.launch(executable_path='/usr/bin/google-chrome',
                headless=True, args=['--disable-dev-shm-usage'])
            try:
                for width in (320, 390, 768, 1440, 1920):
                    page = browser.new_page(viewport={'width': width, 'height': 1000})
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.route('https://fonts.googleapis.com/**', lambda route: route.abort())
                    page.route('**/api/v1/status', lambda route: route.fulfill(json={
                        'success': True, 'network_id': 'atho-mainnet',
                        'genesis_hash': GENESIS, 'data': {'height': 1234}}))
                    page.goto(base + '/', wait_until='load')
                    expect(page.locator('.simple-actions').get_by_role('link', name='Download now')).to_contain_text('v1.0.1')
                    page.locator('.simple-actions').get_by_role('link', name='Download now').click()
                    expect(page).to_have_url(base + '/releases')
                    expect(page.locator('#latest-release-title')).to_have_text('Atho Core v1.0.1')
                    download = page.get_by_role('link', name='Download source')
                    expect(download).to_be_visible()
                    expect(download).to_have_attribute('href', 'https://github.com/Atho-Labs/Atho-Core/releases/download/v1.0.1/atho-v1.0.1-source.tar.gz')
                    assert download.evaluate('n=>{const r=n.getBoundingClientRect();return n.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));}')
                    expect(page.locator('.release-assets a')).to_have_count(4)
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), width
                    page.locator('.release-measurements summary').click()
                    expect(page.locator('.release-measurements')).to_contain_text('not sustained SSD throughput')
                    page.locator('.release-identity summary').click()
                    expect(page.locator('.release-identity')).to_contain_text(GENESIS)
                    expect(page.locator('#v1-0-0')).to_have_attribute('href', 'https://github.com/Atho-Labs/Atho-Core/releases/tag/v1.0.0')
                    if width in (390, 1440):
                        page.screenshot(path=str(screenshots / f'release-{width}.png'), full_page=True)
                    assert not errors, errors
                    page.close()
                    print(f'PASS: v1.0.1 release/download presentation at {width}px', flush=True)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == '__main__':
    main()
