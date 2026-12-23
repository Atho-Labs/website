"""Saved-payment status-only recovery UI fixture. No real wallet or sends."""
import ast
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
tree=ast.parse(Path(__file__).with_name('check_wallet_send_state.py').read_text())
worker=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='WORKER' for t in n.targets))
worker=worker.replace("else if(m.op==='prepare')", "else if(m.op==='pending_status')result={pending:true};else if(m.op==='reconcile')result={complete:mode==='cleared',known:0,total:1,txids:['fixture']};else if(m.op==='prepare')")
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    context=browser.new_context(viewport={'width':390,'height':844})
    context.add_init_script('const W=Worker;window.ops=[];window.Worker=class extends W{constructor(...a){super(...a);window.fixtureWorker=this;}postMessage(m,...a){ops.push(m.op);return super.postMessage(m,...a);}};')
    context.route('**/webwallet/assets/worker.mjs',lambda r:r.fulfill(content_type='text/javascript',body=worker))
    page=context.new_page();page.goto('http://127.0.0.1:8081/webwallet/')
    page.get_by_label('Password',exact=True).fill('fixture-password');page.get_by_role('button',name='Unlock wallet',exact=True).click()
    check=page.get_by_role('button',name='Check status only',exact=True)
    expect(check).to_be_visible();check.click();expect(page.locator('#notice')).to_contain_text('payment stays saved')
    expect(check).to_be_visible()
    page.evaluate('fixtureWorker.postMessage({id:-1,op:"fixture",data:{mode:"cleared"}})')
    check.click();expect(check).not_to_be_visible()
    assert page.evaluate('ops.filter(o=>["approve","resume","prepare"].includes(o)).length')==0
    browser.close()
print('PASS: persisted outbox recovery is visible after unlock; unknown payment is retained; completed status clears blocker without preparing/signing/rebroadcasting.')
