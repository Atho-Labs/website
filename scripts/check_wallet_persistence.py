"""Real browser restarts/cache clearing/recovery. Disposable unfunded wallet only."""
import json
import argparse
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright,expect

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--url',default='http://127.0.0.1:8081/webwallet/')
parser.add_argument('--resolve',help='Test-only IP override; never disables TLS verification')
args=parser.parse_args()
URL=args.url
parts=urlsplit(URL);ORIGIN=parts.scheme+'://'+parts.netloc
PASSWORD='Disposable-persistence-test-8271'

def open_profile(p,folder):
    options=['--host-resolver-rules=MAP '+parts.hostname+' '+args.resolve] if args.resolve else []
    context=p.chromium.launch_persistent_context(folder,executable_path='/opt/google/chrome/chrome',headless=True,viewport={'width':390,'height':844},accept_downloads=True,args=options)
    context.route('**/wallet-api/**',lambda route:route.abort()) # Node outage, not an air-gap claim.
    page=context.pages[0] if context.pages else context.new_page();page.goto(URL)
    return context,page

def unlock(page):
    page.get_by_label('Password',exact=True).fill(PASSWORD)
    page.get_by_role('button',name='Unlock wallet',exact=True).click()
    expect(page.locator('.balance-card')).to_be_visible(timeout=120000)

def receive(page):
    page.get_by_role('button',name='Receive',exact=True).click()
    expect(page.locator('.qr-frame img')).to_have_attribute('src',re.compile('^blob:'),timeout=60000)
    return page.locator('.address-display').inner_text()

with tempfile.TemporaryDirectory(prefix='atho-wallet-profile-') as folder, sync_playwright() as p:
    context,page=open_profile(p,folder)
    page.get_by_role('button',name='Create wallet',exact=True).click()
    page.get_by_label('Vault password',exact=True).fill(PASSWORD)
    page.get_by_label('Confirm password',exact=True).fill(PASSWORD)
    page.locator('input[type=checkbox]').last.check();page.get_by_role('button',name='Create wallet',exact=True).click()
    expect(page.get_by_role('heading',name='Write these words down')).to_be_visible(timeout=120000)
    words=[re.sub(r'^\d+','',text) for text in page.locator('.phrase-word').all_text_contents()]
    page.locator('input[type=checkbox]').check();page.get_by_role('button',name='I saved my recovery phrase',exact=True).click()
    for question in page.locator('.question').all():
        number=int(re.search(r'\d+',question.locator('legend').inner_text())[0]);question.get_by_role('button',name=words[number-1],exact=True).click()
    page.get_by_role('button',name='Secure my wallet',exact=True).click()
    expect(page.locator('.balance-card')).to_be_visible(timeout=120000)
    original=receive(page)
    page.get_by_role('button',name='Back',exact=True).click()
    page.get_by_role('button',name='Settings',exact=True).click()
    expect(page.locator('[data-storage-protection]')).to_be_visible()
    page.locator('#lock').click()
    page.reload();expect(page.get_by_role('button',name='Unlock wallet',exact=True)).to_be_visible()
    context.new_cdp_session(page).send('Network.clearBrowserCache')
    page.reload();expect(page.get_by_role('button',name='Unlock wallet',exact=True)).to_be_visible()
    context.close()
    context,page=open_profile(p,folder) # Real browser process restart, same disk profile.
    expect(page.get_by_role('button',name='Unlock wallet',exact=True)).to_be_visible()
    assert page.locator('.balance-card').count()==0
    unlock(page);assert receive(page)==original
    page.get_by_role('button',name='Back',exact=True).click();page.get_by_role('button',name='Settings',exact=True).click()
    with page.expect_download() as event:page.get_by_role('button',name='Download',exact=True).click()
    backup=Path(folder)/'disposable-encrypted-backup.json';event.value.save_as(backup)
    envelope=json.loads(backup.read_text());encoded=json.dumps(envelope)
    assert PASSWORD not in encoded and ' '.join(words) not in encoded
    session=context.new_cdp_session(page)
    session.send('Storage.clearDataForOrigin',{'origin':ORIGIN,'storageTypes':'indexeddb,local_storage,cache_storage'})
    page.get_by_role('button',name='Wallet',exact=True).click()
    page.get_by_role('button',name='Receive',exact=True).click()
    expect(page.get_by_role('button',name='Create wallet',exact=True)).to_be_visible(timeout=30000)
    assert page.locator('.address-display').count()==0
    page.get_by_role('button',name='Import encrypted backup',exact=True).click()
    page.locator('input[type=file]').set_input_files(backup)
    page.get_by_label('Password',exact=True).fill(PASSWORD)
    page.get_by_role('dialog').get_by_role('button',name='Import wallet',exact=True).click()
    expect(page.locator('.balance-card')).to_be_visible(timeout=120000)
    assert receive(page)==original
    page.locator('#lock').click();session.send('Storage.clearDataForOrigin',{'origin':ORIGIN,'storageTypes':'indexeddb,local_storage,cache_storage'})
    page.reload();page.get_by_role('button',name='Import wallet',exact=True).click()
    for i,word in enumerate(words):page.get_by_label(f'Recovery word {i+1}',exact=True).fill(word)
    page.get_by_role('button',name='Continue',exact=True).click()
    page.get_by_label('Vault password',exact=True).fill(PASSWORD)
    page.get_by_label('Confirm password',exact=True).fill(PASSWORD)
    page.locator('input[type=checkbox]').last.check();page.get_by_role('button',name='Restore wallet',exact=True).click()
    expect(page.locator('.balance-card')).to_be_visible(timeout=120000)
    assert receive(page)==original
    context.close()
print('PASS: encrypted wallet survives lock, reload, cache-only clearing and browser-process restart; site-data deletion locks without resurrection; encrypted backup and mnemonic both recover the same address during node outage. No funds or secret logs.')
