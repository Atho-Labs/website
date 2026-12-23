"""Synthetic protected Send UX. No real keys, signing or network broadcasts."""
import ast
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

tree=ast.parse(Path(__file__).with_name('check_web_wallet.py').read_text())
worker=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='fake_worker' for t in n.targets))
worker=worker.replace('onmessage=','pub.sendProtected=true;onmessage=',1).replace('const d=m.data||{};', '''const d=m.data||{};
if(['prepare','approve'].includes(m.op)&&d.send_password!=='Synthetic-signing-passphrase-2538'){
postMessage({id:m.id,error:{code:'send_passphrase_wrong',message:'Wrong fixture send passphrase.'}});return;}''',1)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
    context.add_init_script('const W=Worker;window.ops=[];window.Worker=class extends W{postMessage(m,...a){ops.push(m.op);return super.postMessage(m,...a);}};')
    context.route('**/webwallet/assets/worker.mjs',lambda r:r.fulfill(content_type='text/javascript',body=worker))
    page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8081/webwallet/')
    page.get_by_label('Password',exact=True).fill('fixture-view-password');page.get_by_role('button',name='Unlock wallet',exact=True).tap()
    expect(page.locator('.connection-chip')).to_have_text('Synced')
    page.get_by_role('button',name='Send',exact=True).tap();page.get_by_role('button',name='Max',exact=True).tap()
    page.get_by_role('button',name='Continue',exact=True).tap();page.get_by_role('button',name='Review payment',exact=True).tap()
    expect(page.locator('.form-error')).to_contain_text('Enter a recipient')
    assert page.get_by_role('dialog').count()==0
    page.get_by_label('Recipient address',exact=True).fill('T'+'2'*52)
    page.get_by_role('button',name='Review payment',exact=True).tap()
    expect(page.get_by_role('dialog')).to_be_visible()
    page.get_by_label('Send passphrase',exact=True).fill('Wrong-synthetic-passphrase')
    page.get_by_role('button',name='Prepare payment',exact=True).tap()
    expect(page.get_by_role('dialog').locator('.form-error')).to_contain_text('Wrong fixture')
    page.get_by_label('Send passphrase',exact=True).fill('Synthetic-signing-passphrase-2538')
    page.get_by_role('button',name='Prepare payment',exact=True).tap()
    expect(page.get_by_role('heading',name='Review payment',exact=True)).to_be_visible()
    expect(page.get_by_role('dialog')).to_be_hidden()
    expect(page.get_by_role('button',name='Refresh wallet',exact=True)).to_be_disabled()
    page.get_by_role('button',name='Approve & send',exact=True).tap()
    expect(page.get_by_label('Send passphrase',exact=True)).to_have_value('')
    page.get_by_role('button',name='Close dialog',exact=True).tap()
    assert page.evaluate('ops.filter(op=>op==="approve").length')==0
    page.get_by_role('button',name='Approve & send',exact=True).tap()
    page.get_by_label('Send passphrase',exact=True).fill('Synthetic-signing-passphrase-2538')
    page.get_by_role('dialog').get_by_role('button',name='Approve & send',exact=True).tap()
    expect(page.get_by_role('dialog')).to_contain_text('Payment sent')
    assert page.evaluate('ops.filter(op=>op==="approve").length')==1
    page.get_by_role('button',name='Done',exact=True).tap();expect(page.locator('.balance-card')).to_be_visible()
    assert not errors,errors
    browser.close()
print('PASS (synthetic mobile UI): empty-recipient check precedes authorization; protected preparation and final approval each need a fresh passphrase; canceled approval never calls the signer; one approved send returns Home. No real sends.')
