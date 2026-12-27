"""Disposable-browser guide checks: responsive reading, images, navigation and zoom."""
import argparse
import functools
from pathlib import Path
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runweb import CleanURLHandler, ThreadedHTTPServer


class QuietHandler(CleanURLHandler):
    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--screenshots', type=Path)
    parser.add_argument('--base')
    args = parser.parse_args()
    server = None
    if args.base:
        base = args.base.rstrip('/')
    else:
        server = ThreadedHTTPServer(('127.0.0.1', 0),
            functools.partial(QuietHandler, directory=str(ROOT)))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f'http://127.0.0.1:{server.server_port}'
    try:
        with tempfile.TemporaryDirectory(prefix='atho-node-guide-qa-') as temporary, sync_playwright() as p:
            screenshots = args.screenshots or Path(temporary)
            screenshots.mkdir(parents=True, exist_ok=True)
            browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True)
            try:
                for width in (320, 390, 540, 768, 1024, 1440, 1920):
                    page = browser.new_page(viewport={'width': width, 'height': 960})
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.route('https://fonts.googleapis.com/**', lambda route: route.abort())
                    response = page.goto(base + '/public-node', wait_until='load')
                    assert response.ok
                    expect(page.locator('h1')).to_have_text('Your node.A stronger network.')
                    expect(page.locator('.node-contents a')).to_have_count(10)
                    expect(page.locator('.node-figure')).to_have_count(6)
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), width
                    for image in page.locator('.node-figure img').all():
                        image.scroll_into_view_if_needed()
                        page.wait_for_function('n=>n.complete && n.naturalWidth>0', arg=image.element_handle())
                        image.evaluate('n=>n.decode()')
                        assert image.evaluate('n=>n.naturalWidth>0 && n.complete')
                    # Readable screenshots can be enlarged without leaving the guide.
                    link = page.locator('[data-guide-image]').nth(4)
                    link.scroll_into_view_if_needed()
                    link.click()
                    dialog = page.locator('#guide-image-dialog')
                    expect(dialog).to_be_visible()
                    expect(dialog.locator('img')).to_have_attribute('src', base + '/assets/media/node-guide/atho-p2p-settings.png')
                    page.keyboard.press('Escape')
                    expect(dialog).not_to_be_visible()
                    expect(link).to_be_focused()
                    page.locator('#troubleshooting').scroll_into_view_if_needed()
                    page.get_by_text('The VPN is connected, but inbound stays at zero', exact=True).click()
                    expect(page.locator('#troubleshooting details[open]')).to_contain_text('TCP')
                    if width < 980:
                        toggle = page.locator('[data-menu-toggle]')
                        toggle.click()
                        page.get_by_role('button', name='Resources', exact=True).click()
                        active = page.locator('.nav-panel a[aria-current="page"]')
                        expect(active).to_contain_text('Open your node')
                        active.scroll_into_view_if_needed()
                        expect(active).to_be_visible()
                        page.keyboard.press('Escape')
                        page.keyboard.press('Escape')
                    else:
                        expect(page.locator('.nav-dropdown.is-current')).to_have_count(1)
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), width
                    if width in (390, 1440):
                        page.evaluate('window.scrollTo(0,0)')
                        page.screenshot(path=str(screenshots / f'public-node-{width}.png'), full_page=True)
                    assert not errors, errors
                    page.close()
                    print(f'PASS: public-node guide at {width}px', flush=True)
                # The guide stays usable with JS disabled: image links and native details work.
                context = browser.new_context(java_script_enabled=False,
                    viewport={'width': 390, 'height': 900})
                page = context.new_page()
                page.goto(base + '/public-node', wait_until='load')
                expect(page.locator('[data-guide-image]').first).to_have_attribute('target', '_blank')
                page.get_by_text('Do I need both Portmap and automatic router mapping?', exact=True).click()
                expect(page.locator('#troubleshooting details[open]')).to_contain_text('different routes')
                context.close()
                print('PASS: no-JavaScript reading and image fallback', flush=True)
            finally:
                browser.close()
    finally:
        if server:
            server.shutdown()
            server.server_close()
            thread.join()


if __name__ == '__main__':
    main()
