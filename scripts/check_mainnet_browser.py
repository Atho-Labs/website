#!/usr/bin/env python3
"""Fresh, unfunded mainnet wallet and genesis UI checks. No secret output."""
import argparse
import re
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base', default='http://127.0.0.1:8085')
parser.add_argument('--explorer-base', default='http://127.0.0.1:8082', help='CORS-allowlisted local explorer preview')
args = parser.parse_args()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/opt/google/chrome/chrome', headless=True)
    context = browser.new_context(viewport={'width':390,'height':844})
    page = context.new_page()
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(args.base + '/webwallet/')
    expect(page.locator('#network')).to_have_value('mainnet')
    page.get_by_role('button', name='Create wallet', exact=True).click()
    password = 'Disposable-mainnet-QA-only-8271'
    page.get_by_label('Vault password', exact=True).fill(password)
    page.get_by_label('Confirm password', exact=True).fill(password)
    page.locator('input[type=checkbox]').last.check()
    page.get_by_role('button', name='Create wallet', exact=True).click()
    expect(page.get_by_role('heading', name='Write these words down')).to_be_visible(timeout=120000)
    words = [re.sub(r'^\d+', '', text) for text in page.locator('.phrase-word').all_text_contents()]
    assert len(words) == 12
    page.locator('input[type=checkbox]').last.check()
    page.get_by_role('button', name='I saved my recovery phrase').click()
    for question in page.locator('.question').all():
        number = int(re.search(r'\d+', question.locator('legend').inner_text())[0])
        question.get_by_role('button', name=words[number-1], exact=True).click()
    page.get_by_role('button', name='Secure my wallet').click()
    expect(page.locator('.connection-chip')).to_have_text('Synced', timeout=180000)
    expect(page.get_by_role('button', name='Send', exact=True)).to_be_enabled()
    page.get_by_role('button', name='Receive', exact=True).click()
    expect(page.locator('.qr-frame img')).to_have_attribute('src', re.compile('^blob:'), timeout=30000)
    address = page.locator('.address-display').inner_text()
    assert not address.startswith('T') and len(address) == 53
    page.get_by_role('button', name='Hash', exact=True).click()
    expect(page.locator('.address-display')).not_to_have_text(address)
    for width in (320,390,768,1440):
        page.set_viewport_size({'width':width,'height':900})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    page.reload()
    expect(page.get_by_role('button', name='Unlock wallet', exact=True)).to_be_visible()
    page.locator('#network').select_option('testnet')
    expect(page.locator('#network-banner')).to_contain_text('offline')
    expect(page.get_by_role('button', name='Create wallet', exact=True)).to_be_visible()
    assert page.get_by_role('button', name='Unlock wallet', exact=True).count() == 0
    page.goto(args.explorer_base + '/explore/?view=block&id=0&network=mainnet')
    expect(page.locator('.ex-genesis')).to_contain_text('Intelligence without assured integrity', timeout=30000)
    expect(page.locator('.ex-genesis')).to_contain_text('restraint to govern our creations.')
    for width in (320,390,768,1440):
        page.set_viewport_size({'width':width,'height':900})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    page.goto(args.explorer_base + '/explore/?network=testnet')
    expect(page.locator('#network-notice')).to_contain_text('offline')
    assert not errors, errors
    context.close()
    browser.close()
print('PASS: mainnet genesis sync, both receive profiles, QR rendering, enabled send entry, reload lock, isolated offline testnet and responsive genesis inscription. No funds spent or secrets logged.')
