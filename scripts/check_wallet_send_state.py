"""Isolated UI/readiness tests. Synthetic balances; no real signing or sends."""
from playwright.sync_api import sync_playwright,expect

WORKER=r'''
let mode='zero';
const pub={id:'readiness-fixture',name:'Wallet preview',network:'testnet',addresses:[{address:'T'+'2'.repeat(52),profile:'lattice',index:0}],next:[[1,0],[1,0]]};
onmessage=async({data:m})=>{
  let result,error;
  if(m.op==='fixture')mode=m.data.mode;
  else if(m.op==='init')result={vaults:[{id:pub.id,name:pub.name,network:'testnet'}]};
  else if(m.op==='unlock')result=pub;
  else if(m.op==='sync'){
    if(mode==='slow')await new Promise(resolve=>setTimeout(resolve,750));
    if(mode==='offline')error={code:'network_unavailable',message:'Fixture connection interrupted.'};
    else result={public:pub,available:mode==='zero'?'0':'1000000000',pending:'300000000',immature:'200000000',relay:mode!=='relay',outbox:mode==='outbox',stale:mode==='stale',warning:mode==='stale'?'Waiting for a fresh block.':'',history:[],tip:{height:123},updated:Date.now()-(mode==='old'?91000:0)};
  }else if(m.op==='validate_address')result={address:m.data.address,check:'FIXTURE'};
  else if(m.op==='prepare')result={id:'fixture-review',recipient:m.data.address,check:'FIXTURE',received:m.data.amount,fee:'10000',debit:(BigInt(m.data.amount)+10000n).toString(),parts:1,network:'testnet'};
  else result={ok:true};
  postMessage({id:m.id,result,error});
};
'''

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    context=browser.new_context(viewport={'width':1440,'height':1000})
    context.add_init_script('''const OriginalWorker=window.Worker;window.ops=[];window.Worker=class extends OriginalWorker{constructor(...args){super(...args);window.fixtureWorker=this;}postMessage(m,...rest){window.ops.push(m.op);return super.postMessage(m,...rest);}};''')
    context.route('**/webwallet/assets/worker.mjs',lambda route:route.fulfill(content_type='text/javascript',body=WORKER))
    page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto('http://127.0.0.1:8081/webwallet/')
    page.get_by_label('Password',exact=True).fill('fixture-password')
    page.get_by_role('button',name='Unlock wallet',exact=True).click()
    expect(page.locator('.connection-chip')).to_have_text('Synced')
    assert page.locator('.balance-card .status-line').count()==0
    context_box=page.locator('.wallet-context').bounding_box()
    status_box=page.locator('.wallet-connection').bounding_box()
    assert status_box['x']+status_box['width']>context_box['x']+context_box['width']-5
    for mode,reason in [('zero','No available balance'),('relay','relay is unavailable'),('outbox','signed payment is already saved'),('stale','fresh network block'),('old','fresh network check'),('offline','Fixture connection interrupted')]:
        page.evaluate('(mode)=>fixtureWorker.postMessage({id:-1,op:"fixture",data:{mode}})',mode)
        page.get_by_role('button',name='Connection status:',exact=False).click()
        page.get_by_role('button',name='Check connection',exact=True).click()
        expect(page.locator('#progress')).to_be_hidden()
        page.get_by_role('button',name='Send',exact=True).click()
        expect(page.locator('.send-availability')).to_contain_text(reason)
        page.get_by_label('Amount in ATHO').fill('1')
        page.get_by_role('button',name='Continue',exact=True).click()
        expect(page.locator('.form-error')).to_contain_text(reason)
        assert page.get_by_label('Recipient address').count()==0
        assert page.evaluate('ops.filter(op=>op==="prepare"||op==="approve").length')==0
        page.get_by_role('button',name='Back',exact=True).click()
    page.evaluate('()=>fixtureWorker.postMessage({id:-1,op:"fixture",data:{mode:"funded"}})')
    page.get_by_role('button',name='Connection status:',exact=False).click()
    page.get_by_role('button',name='Check connection',exact=True).click()
    expect(page.locator('.connection-chip')).to_have_text('Synced')
    for width in (320,390,768,1440):
        page.set_viewport_size({'width':width,'height':900})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        a=page.locator('.wallet-switch').bounding_box();b=page.locator('.wallet-connection').bounding_box()
        assert a['x']+a['width']<=b['x']+1,(width,a,b)
        if width==390:
            nav=page.locator('.wallet-nav').bounding_box()
            assert nav['y']>750
            page.screenshot(path='/tmp/atho-wallet-native-mobile.png',full_page=True)
        if width==1440:page.screenshot(path='/tmp/atho-wallet-native-desktop.png',full_page=True)
    page.get_by_role('button',name='Send',exact=True).click()
    page.get_by_label('Amount in ATHO').fill('1')
    page.get_by_role('button',name='Continue',exact=True).click()
    expect(page.get_by_label('Recipient address')).to_be_visible()
    page.get_by_label('Recipient address').fill('T'+'2'*52)
    page.evaluate('()=>fixtureWorker.postMessage({id:-1,op:"fixture",data:{mode:"slow"}})')
    page.get_by_role('button',name='Connection status:',exact=False).click()
    page.get_by_role('button',name='Check connection',exact=True).click()
    page.get_by_role('button',name='Review payment',exact=True).dblclick()
    expect(page.get_by_role('heading',name='Review payment',exact=True)).to_be_visible(timeout=10000)
    assert page.evaluate('ops.filter(op=>op==="prepare").length')==1
    assert page.evaluate('ops.filter(op=>op==="approve").length')==0
    page.get_by_role('button',name='Back',exact=True).click()
    page.get_by_role('button',name='Connection status:',exact=False).click()
    page.get_by_role('button',name='Check connection',exact=True).click()
    page.get_by_role('button',name='Review payment',exact=True).click()
    page.locator('#lock').click()
    expect(page.get_by_role('button',name='Unlock wallet',exact=True)).to_be_visible()
    assert page.evaluate('ops.filter(op=>op==="prepare").length')==1
    assert page.evaluate('ops.filter(op=>op==="approve").length')==0
    page.get_by_label('Password',exact=True).fill('fixture-password')
    page.get_by_role('button',name='Unlock wallet',exact=True).click()
    expect(page.locator('.balance-card')).to_be_visible()
    box=page.get_by_role('button',name='Send',exact=True).bounding_box()
    page.clock.install();page.clock.set_system_time('2030-01-01T00:00:00Z')
    page.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2)
    expect(page.get_by_role('button',name='Unlock wallet',exact=True)).to_be_visible()
    assert page.evaluate('ops.filter(op=>op==="approve").length')==0
    assert not errors,errors
    browser.close()
print('PASS (synthetic UI): six readiness blockers stop before preparation; double-tapped Review queues once behind sync; lock cancels queued preparation; sleeping-browser expiry blocks the next click; top-right sync and mobile navigation fit 320/390/768/1440. No sends.')
