"""Education links, responsive static guide and explicit setup acknowledgement."""
import argparse
import re
from playwright.sync_api import sync_playwright,expect
parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:8081');args=parser.parse_args()
WORKER='''onmessage=({data:m})=>postMessage({id:m.id,result:m.op==='init'?{vaults:[]}:m.op==='create'?{phrase:'abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon abandon about'}:{ok:true}});'''
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    context=browser.new_context(viewport={'width':1440,'height':1000})
    context.route('**/webwallet/assets/worker.mjs',lambda r:r.fulfill(content_type='text/javascript',body=WORKER))
    context.add_init_script('const W=Worker;window.ops=[];window.Worker=class extends W{postMessage(m,...a){ops.push(m.op);return super.postMessage(m,...a);}};')
    page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    guide_requests=[];page.on('request',lambda r:guide_requests.append(r.url))
    response=page.goto(args.url+'/webwallet/education/');assert response.status==200
    if args.url.startswith('https://'):
        policy=response.headers.get('content-security-policy','')
        assert "script-src 'none'" in policy and "connect-src 'none'" in policy
        assert 'camera=()' in response.headers.get('permissions-policy','')
        assert 'max-age=' in response.headers.get('strict-transport-security','')
    expect(page.get_by_role('heading',name='A spending wallet, not your long-term vault.')).to_be_visible()
    assert page.locator('script,form,input').count()==0
    assert not any('/wallet-api/' in url or url.endswith(('.mjs','.js','.wasm')) for url in guide_requests)
    for anchor in page.locator('a[target="_blank"]').all():assert 'noopener' in anchor.get_attribute('rel')
    for width in (320,360,390,430,768,1440):
        page.set_viewport_size({'width':width,'height':900});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        expect(page.get_by_role('navigation',name='Safety guide sections')).to_be_visible()
        geometry=page.evaluate('''()=>{
            const header=document.querySelector('.app-header').getBoundingClientRect();
            const shell=document.querySelector('.education-shell').getBoundingClientRect();
            const priority=document.querySelector('.education-priority').getBoundingClientRect();
            const intro=document.querySelector('.education-intro').getBoundingClientRect();
            return {headerLeft:header.left,headerRight:header.right,width:document.documentElement.clientWidth,
                aligned:Math.abs(shell.left-priority.left)<1&&Math.abs(shell.right-priority.right)<1,
                introAligned:Math.abs(shell.left-intro.left)<1&&Math.abs(shell.right-intro.right)<1,
                gap:shell.top-header.bottom};
        }''')
        assert abs(geometry['headerLeft'])<1 and abs(geometry['headerRight']-geometry['width'])<1,(width,geometry)
        assert geometry['aligned'] and 20<=geometry['gap']<=36,(width,geometry)
        assert geometry['introAligned'],(width,geometry)
        expect(page.locator('.brand-wallet')).to_have_text('Wallet Education')
    page.screenshot(path='/tmp/atho-wallet-education-desktop.png',full_page=True)
    page.set_viewport_size({'width':390,'height':844});page.screenshot(path='/tmp/atho-wallet-education-mobile.png',full_page=True)
    wallet_response=page.goto(args.url+'/webwallet/')
    if args.url.startswith('https://'):
        policy=wallet_response.headers.get('content-security-policy','')
        assert "default-src 'none'" in policy and "script-src 'self'" in policy and "form-action 'none'" in policy
        assert 'camera=(self)' in wallet_response.headers.get('permissions-policy','')
    assert page.locator('.app-footer a[href="/webwallet/education/"]').count()==1
    page.get_by_role('button',name='Create wallet',exact=True).click()
    page.get_by_label('Vault password',exact=True).fill('Synthetic-only-password-3847');page.get_by_label('Confirm password',exact=True).fill('Synthetic-only-password-3847')
    ack=page.get_by_role('checkbox',name=re.compile('I have read the Web Wallet Education'))
    assert ack.get_attribute('required') is not None
    page.locator('form').evaluate("form=>form.dispatchEvent(new Event('submit',{bubbles:true,cancelable:true}))")
    expect(page.locator('.form-error')).to_contain_text('acknowledge the safety guidance')
    assert page.evaluate('ops.filter(o=>o==="create").length')==0
    link=page.locator('label a[href="/webwallet/education/"]');assert link.get_attribute('target')=='_blank' and 'noopener' in link.get_attribute('rel')
    ack.check();page.get_by_role('button',name='Create wallet',exact=True).click()
    expect(page.get_by_role('heading',name='Write these words down',exact=True)).to_be_visible()
    assert page.evaluate('ops.filter(o=>o==="create").length')==1
    page.reload();page.get_by_role('button',name='Import wallet',exact=True).click()
    for i in range(1,13):page.get_by_label(f'Recovery word {i}',exact=True).fill('abandon')
    page.get_by_role('button',name='Continue',exact=True).click()
    expect(page.get_by_role('checkbox',name=re.compile('I have read the Web Wallet Education'))).not_to_be_checked()
    root_response=page.goto(args.url+'/')
    expect(page.locator('.site-footer a[href="./webwallet/education/"]')).to_be_visible()
    if args.url.startswith('https://'):
        assert root_response.headers.get('x-content-type-options')=='nosniff'
        assert root_response.headers.get('x-frame-options')=='DENY'
        assert root_response.headers.get('referrer-policy')=='no-referrer'
    assert not errors,errors
    browser.close()
print('PASS: static no-signer/no-network education guide, safe links, footer, 320–1440px layouts, required create/import acknowledgement and explicit unchecked-submit guard; synthetic data only.')
