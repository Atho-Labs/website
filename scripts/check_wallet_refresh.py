"""Refresh/session and responsive UI fixtures. No real keys, signing or relay."""
import ast
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

tree=ast.parse(Path(__file__).with_name('check_wallet_send_state.py').read_text())
worker=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='WORKER' for t in n.targets))
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    context=browser.new_context(viewport={'width':1440,'height':1000})
    context.add_init_script('const OriginalWorker=Worker;window.ops=[];window.Worker=class extends OriginalWorker{constructor(...a){super(...a);window.fixtureWorker=this;}postMessage(m,...a){ops.push(m.op);return super.postMessage(m,...a);}};')
    context.route('**/webwallet/assets/worker.mjs',lambda r:r.fulfill(content_type='text/javascript',body=worker))
    page=context.new_page();page.goto('http://127.0.0.1:8081/webwallet/')
    page.get_by_label('Password',exact=True).fill('fixture-password');page.get_by_role('button',name='Unlock wallet',exact=True).click()
    expect(page.get_by_role('button',name='Refresh wallet',exact=True)).to_be_enabled()
    before=page.evaluate('ops.filter(o=>o==="sync").length')
    page.get_by_role('button',name='Refresh wallet',exact=True).click()
    expect(page.get_by_role('button',name='Refresh wallet',exact=True)).to_be_enabled()
    assert page.evaluate('ops.filter(o=>o==="sync").length')==before+1
    assert page.evaluate('ops.filter(o=>o==="init").length')==1
    assert page.evaluate('ops.filter(o=>o==="unlock").length')==1
    assert page.get_by_label('Password',exact=True).count()==0
    for width in (320,360,390,430,768,1440):
        page.set_viewport_size({'width':width,'height':900})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        expect(page.get_by_role('button',name='Refresh wallet',exact=True)).to_be_visible()
        color=page.locator('.app-header').evaluate('node=>getComputedStyle(node).backgroundColor')
        assert (color=='rgba(0, 0, 0, 0)')==(width>720),(width,color)
    page.evaluate('fixtureWorker.postMessage({id:-1,op:"fixture",data:{mode:"slow"}})')
    refresh=page.get_by_role('button',name='Refresh wallet',exact=True)
    assert refresh.locator('svg path').count()==1
    refresh.click()
    expect(refresh).to_have_attribute('aria-busy','true')
    assert refresh.locator('svg').evaluate('node=>getComputedStyle(node).animationName')=='wallet-refresh-spin'
    page.emulate_media(reduced_motion='reduce')
    assert refresh.locator('svg').evaluate('node=>getComputedStyle(node).animationName')=='none'
    page.emulate_media(reduced_motion='no-preference')
    # A second programmatic click must not start another network operation.
    refresh.evaluate('node=>node.click()')
    expect(page.get_by_role('button',name='Refresh wallet',exact=True)).to_be_enabled(timeout=10000)
    expect(refresh).to_have_attribute('aria-busy','false')
    assert refresh.locator('svg').evaluate('node=>getComputedStyle(node).animationName')=='none'
    assert page.evaluate('ops.filter(o=>o==="sync").length')==before+2
    page.reload();expect(page.get_by_role('button',name='Unlock wallet',exact=True)).to_be_visible()
    assert page.locator('.wallet-refresh').count()==0
    browser.close()
print('PASS: in-wallet refresh preserves the single unlocked worker/session; repeated taps do not duplicate sync; browser reload locks; desktop-only header cleanup and refresh fit 320–1440px.')
