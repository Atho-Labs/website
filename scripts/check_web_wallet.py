#!/usr/bin/env python3
"""Local browser smoke tests. Uses a throwaway browser; never spends funds.

Run the wallet preview first. Playwright and Chrome are development dependencies.
No recovery words, passwords, addresses or encrypted backups are printed.
"""
import argparse
import re
from playwright.sync_api import sync_playwright, expect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8083/webwallet/')
    parser.add_argument('--chrome', default='/opt/google/chrome/chrome')
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chrome, headless=True)
        context = browser.new_context(viewport={'width': 1440, 'height': 1000})
        context.grant_permissions(['clipboard-read','clipboard-write'])
        page = context.new_page()
        errors, posts = [], []
        page.on('pageerror', lambda e: errors.append(str(e)))
        context.on('request', lambda r: posts.append(r.post_data or '') if r.method == 'POST' else None)
        page.goto(args.url)
        expect(page.get_by_role('button', name='Create wallet', exact=True)).to_be_visible(timeout=30000)
        assert page.title() == 'Atho Web Wallet · Beta v0.01'
        assert page.locator('form').count() == 0
        page.screenshot(path='/tmp/atho-web-wallet-desktop.png', full_page=True)
        for width in (320, 390, 768):
            page.set_viewport_size({'width': width, 'height': 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'overflow at {width}'
        page.set_viewport_size({'width': 390, 'height': 844})
        page.screenshot(path='/tmp/atho-web-wallet-mobile.png', full_page=True)
        page.set_viewport_size({'width': 1440, 'height': 1000})
        page.get_by_role('button', name='Create wallet', exact=True).click()
        password = 'Temporary-QA-only-8271'
        page.get_by_label('Vault password', exact=True).fill(password)
        page.get_by_label('Confirm password', exact=True).fill(password)
        page.locator('input[type=checkbox]').last.check()
        page.get_by_role('button', name='Create wallet', exact=True).click()
        expect(page.get_by_role('heading', name='Write these words down')).to_be_visible(timeout=120000)
        words = page.locator('.phrase-word').all_text_contents()
        words = [re.sub(r'^\d+', '', w) for w in words]
        assert len(words) == 12
        page.locator('input[type=checkbox]').last.check()
        page.get_by_role('button', name='I saved my recovery phrase').click()
        for question in page.locator('.question').all():
            number = int(re.search(r'\d+', question.locator('legend').inner_text())[0])
            question.get_by_role('button', name=words[number-1], exact=True).click()
        page.get_by_role('button', name='Secure my wallet').click()
        expect(page.get_by_text('Available balance', exact=True)).to_be_visible(timeout=120000)
        assert page.locator('#app').evaluate("node=>getComputedStyle(node).outlineStyle")=='none'
        page.keyboard.press('Tab')
        assert page.evaluate("document.activeElement.tagName==='BUTTON' && getComputedStyle(document.activeElement).outlineStyle!=='none'")
        expect(page.locator('#progress')).to_be_hidden(timeout=180000)
        snapshot_status = page.locator('.status-line').inner_text()
        print('Wallet connection:',page.locator('.connection-chip').inner_text(),flush=True)
        if page.locator('.connection-chip').inner_text()=='Waiting for blocks':
            expect(page.get_by_role('button',name='Send',exact=True)).to_be_enabled()
            assert page.locator('.status-line.is-synced').count()==0
        raw = page.evaluate('''async()=>{
          const db=await new Promise((resolve,reject)=>{const r=indexedDB.open('atho-web-wallet-v1',1);r.onsuccess=()=>resolve(r.result);r.onerror=reject;});
          return await new Promise(resolve=>{const r=db.transaction('vaults').objectStore('vaults').getAll();r.onsuccess=()=>resolve(JSON.stringify(r.result));});
        }''')
        assert password not in raw and ' '.join(words) not in raw
        assert not any(password in request or ' '.join(words) in request for request in posts)
        page.get_by_role('button', name='Receive', exact=True).click()
        expect(page.locator('.qr-frame img')).to_have_attribute('src', re.compile('^blob:'), timeout=30000)
        address = page.locator('.address-display').inner_text()
        assert address.startswith('T') and len(address) == 53
        page.get_by_role('button', name='Hash', exact=True).click()
        expect(page.locator('.address-display')).not_to_have_text(address)
        assert page.locator('.address-display').inner_text().startswith('T')
        for width in (320, 360, 390, 430, 768, 1440):
            page.set_viewport_size({'width': width, 'height': 900})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'receive overflow at {width}'
        page.screenshot(path='/tmp/atho-web-wallet-receive.png', full_page=True)
        other = context.new_page()
        other.goto(args.url)
        expect(other.get_by_role('button', name='Unlock wallet')).to_be_visible(timeout=30000)
        other.get_by_label('Password', exact=True).fill(password)
        other.get_by_role('button', name='Unlock wallet').click()
        expect(other.locator('.form-error')).to_contain_text('another tab', timeout=30000)
        other.close()
        page.locator('#lock').click()
        expect(page.get_by_role('button', name='Unlock wallet')).to_be_visible(timeout=30000)
        page.get_by_label('Password', exact=True).fill('incorrect-password')
        page.get_by_role('button', name='Unlock wallet').click()
        expect(page.locator('.form-error')).not_to_be_empty(timeout=30000)
        page.get_by_label('Password', exact=True).fill(password)
        page.get_by_role('button', name='Unlock wallet').click()
        expect(page.get_by_text('Available balance', exact=True)).to_be_visible(timeout=120000)
        page.locator('#lock').click()
        expect(page.get_by_role('button', name='Unlock wallet')).to_be_visible(timeout=30000)
        page.locator('#network').select_option('mainnet')
        expect(page.get_by_role('button', name='Create wallet', exact=True)).to_be_visible(timeout=30000)
        page.get_by_role('button', name='Import wallet', exact=True).click()
        assert page.locator('.import-words input').count() == 12
        for count in (24,48,12):
            page.get_by_label('Recovery phrase length').select_option(str(count))
            assert page.locator('.import-words input').count() == count
        for width in (320,390,768,1440):
            page.set_viewport_size({'width':width,'height':900})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'import overflow at {width}'
        page.set_viewport_size({'width':390,'height':844})
        page.screenshot(path='/tmp/atho-web-wallet-import.png',full_page=True)
        page.set_viewport_size({'width':1440,'height':1000})
        for i,word in enumerate(words):
            page.get_by_label(f'Recovery word {i+1}', exact=True).fill(word)
        page.get_by_label('Restore profiles').select_option('hash')
        page.get_by_role('button', name='Continue', exact=True).click()
        page.get_by_label('Vault password', exact=True).fill(password)
        page.get_by_label('Confirm password', exact=True).fill(password)
        page.locator('input[type=checkbox]').last.check()
        page.get_by_role('button', name='Restore wallet', exact=True).click()
        expect(page.locator('.balance-card, .form-error:not(:empty)')).to_be_visible(timeout=120000)
        message=page.locator('.form-error').all_text_contents()
        if any(message):
            text=' '.join(message).lower()
            categories=[term for term in ('another tab','busy','checksum','missing phrase','lock the current','save','storage','wrong password','invalid','unsupported') if term in text]
            raise AssertionError('Restore failed; safe diagnostic categories: '+str(categories))
        expect(page.get_by_text('Available balance', exact=True)).to_be_visible(timeout=120000)
        expect(page.locator('#progress')).to_be_hidden(timeout=30000)
        expect(page.get_by_role('button', name='Send', exact=True)).to_be_enabled()
        page.get_by_role('button', name='Send', exact=True).click()
        page.get_by_label('Amount in ATHO').fill('1')
        page.get_by_role('button', name='Continue', exact=True).click()
        expect(page.locator('.form-error')).not_to_be_empty()
        assert page.get_by_label('Recipient address').count()==0
        page.get_by_role('button',name='Back',exact=True).click()
        page.get_by_role('button', name='Receive', exact=True).click()
        expect(page.locator('.address-display')).to_contain_text(re.compile('^A'), timeout=30000)
        assert len(page.locator('.address-display').inner_text()) == 53
        scopes=page.evaluate('''async()=>{
          const db=await new Promise((resolve,reject)=>{const r=indexedDB.open('atho-web-wallet-v1',1);r.onsuccess=()=>resolve(r.result);r.onerror=reject;});
          return await new Promise(resolve=>{const r=db.transaction('vaults').objectStore('vaults').getAll();r.onsuccess=()=>resolve(r.result.map(e=>({network:e.metadata.network,genesis:e.metadata.genesis})));});
        }''')
        assert {s['network'] for s in scopes} == {'mainnet','testnet'}
        assert len({s['genesis'] for s in scopes}) == 2
        assert page.get_by_role('button', name='Lattice', exact=True).count() == 0
        expect(page.get_by_role('button', name='Hash', exact=True)).to_be_visible()
        page.get_by_role('button', name='Diagnostics', exact=True).click()
        diagnostics=page.locator('.diagnostic-log').inner_text()
        import json
        diagnostic_data=json.loads(diagnostics)
        assert len(diagnostic_data['events']) <= 5
        assert all(set(e)=={'time','event','network'} for e in diagnostic_data['events'])
        assert password not in diagnostics and ' '.join(words) not in diagnostics
        assert address not in diagnostics
        page.get_by_role('button', name='Copy log', exact=True).click()
        assert page.evaluate('()=>navigator.clipboard.readText()') == diagnostics
        with page.expect_download() as download_event:
            page.get_by_role('button', name='Download log', exact=True).click()
        assert download_event.value.suggested_filename == 'atho-wallet-diagnostics.json'
        page.get_by_role('button', name='Close dialog', exact=True).click()
        assert not any(password in request or ' '.join(words) in request for request in posts)
        assert not errors, errors
        context.close()
        # Isolated UI-only fixture: no real signing, keys, network or payments.
        ui = browser.new_context(viewport={'width': 390, 'height': 844})
        fake_worker = r'''
          const address='T'+'2'.repeat(52), txid='ab'.repeat(48);
          const pub={id:'ui-only',name:'UI fixture',network:'testnet',addresses:[{address,profile:'lattice',index:0,check:'UI-ONLY'}],next:[[1,0],[1,0]]};
          onmessage=({data:m})=>{let result,error;const d=m.data||{};
            if(m.op==='init')result={vaults:[{id:pub.id,name:pub.name,network:'testnet'}]};
            else if(m.op==='unlock')result=pub;
            else if(m.op==='sync')result={public:pub,available:'10000000000000',pending:'0',immature:'0',relay:true,outbox:false,history:[],tip:{height:123},updated:Date.now()};
            else if(m.op==='validate_address')result={address:d.address,check:'UI-ONLY'};
            else if(m.op==='prepare'){if(d.amount!=='10000000000000'||!d.inclusive)error={message:'Incorrect Max total or fee flag',code:'test_failure'};else result={id:'ui-review',recipient:d.address,check:'UI-ONLY',received:'9999999990000',fee:'10000',debit:d.amount,parts:1,network:'testnet'};}
            else if(m.op==='approve')result={txids:[txid],received:'9999999990000',fee:'10000'};
            else result={ok:true};
            postMessage({id:m.id,result,error});
          };
        '''
        ui.route('**/webwallet/assets/worker.mjs', lambda route: route.fulfill(status=200, content_type='text/javascript', body=fake_worker))
        screen = ui.new_page()
        screen.goto(args.url)
        screen.get_by_label('Password', exact=True).fill('ui-only-password')
        screen.get_by_role('button', name='Unlock wallet').click()
        expect(screen.get_by_role('button', name='Send', exact=True)).to_be_enabled(timeout=30000)
        expect(screen.locator('.connection-chip')).to_have_text('Synced')
        screen.screenshot(path='/tmp/atho-web-wallet-home.png',full_page=True)
        screen.get_by_role('button', name='Send', exact=True).click()
        amount = screen.get_by_label('Amount in ATHO')
        amount.fill('1234.56789012')
        expect(amount).to_have_value('1,234.56789012')
        amount.fill('1234.567890123')
        expect(amount).to_have_value('1,234.56789012')
        for width in (320, 390, 1440):
            screen.set_viewport_size({'width': width, 'height': 900})
            assert screen.evaluate('document.documentElement.scrollWidth <= innerWidth')
        screen.set_viewport_size({'width': 390, 'height': 844})
        screen.screenshot(path='/tmp/atho-web-wallet-send.png', full_page=True)
        screen.get_by_role('button', name='Max', exact=True).click()
        expect(screen.get_by_role('checkbox')).to_be_checked()
        screen.get_by_role('button', name='Continue', exact=True).click()
        screen.get_by_label('Recipient address').fill('T'+'2'*52)
        screen.get_by_role('button', name='Review payment').click()
        expect(screen.get_by_role('heading', name='Review payment')).to_be_visible(timeout=30000)
        expect(screen.locator('.data-list')).to_contain_text('100,000.00000000 ATHO')
        for width in (320,360,390,430,768,1440):
            screen.set_viewport_size({'width':width,'height':844})
            assert screen.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'review overflow at {width}'
        screen.set_viewport_size({'width':390,'height':844})
        expect(screen.locator('.wallet-nav')).to_be_hidden()
        screen.screenshot(path='/tmp/atho-web-wallet-review-mobile.png',full_page=True)
        screen.get_by_role('button', name='Approve & send').click()
        expect(screen.get_by_role('dialog')).to_contain_text('Payment sent', timeout=30000)
        screen.get_by_role('button', name='Done', exact=True).click()
        expect(screen.locator('.balance-card')).to_be_visible()
        screen.clock.install()
        screen.clock.fast_forward(301000)
        expect(screen.get_by_role('button', name='Unlock wallet')).to_be_visible(timeout=30000)
        screen.get_by_role('button', name='Add another wallet', exact=True).click()
        screen.get_by_role('button', name='Import wallet', exact=True).click()
        screen.get_by_label('Recovery word 1', exact=True).fill('temporary')
        screen.clock.fast_forward(301000)
        expect(screen.get_by_role('button', name='Unlock wallet')).to_be_visible(timeout=30000)
        assert screen.locator('.import-words input').count() == 0
        ui.close()
        browser.close()
        print('PASS: create, backup quiz, encrypted persistence, wrong-password rejection, reopen, cross-tab lock, both profiles, QR, network-isolated scoped restore, unconfigured-mainnet send lockout, five-event diagnostics copy/download, secret-free requests, responsive widths 320/390/768/1440, no browser exceptions.')
        print('PASS (UI-only fixture): grouped/eight-decimal amounts, Max includes fees, full debit review, approval success returns Home, wallet and unfinished-import inactivity lock.')


if __name__ == '__main__':
    main()
