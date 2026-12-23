"""Local QR decode/camera lifecycle and recipient UI safety fixtures; no funds."""
import ast
import argparse
import tempfile
from pathlib import Path
import qrcode
from playwright.sync_api import sync_playwright, expect

parser=argparse.ArgumentParser();parser.add_argument('--url',default='http://127.0.0.1:8081/webwallet/');args=parser.parse_args()
tree=ast.parse(Path(__file__).with_name('check_wallet_send_state.py').read_text())
worker=next(ast.literal_eval(n.value) for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='WORKER' for t in n.targets))
worker=worker.replace("else if(m.op==='validate_address')result={address:m.data.address,check:'FIXTURE'};", "else if(m.op==='validate_address'){if(m.data.address.startsWith('A'))error={message:'Wrong network'};else result={address:m.data.address,check:'FIXTURE'};}else if(m.op==='parse_uri')error={message:'Invalid payment request'};")
address='T'+'2'*52
with tempfile.TemporaryDirectory(prefix='atho-qr-check-') as tmp, sync_playwright() as p:
    fixtures={}
    for name,text in [('address',address),('url','https://evil.invalid/'),('wrong-network','A'+'2'*52),('uri','atho:'+address+'?amount=99')]:
        path=Path(tmp)/(name+'.png');qrcode.make(text).save(path);fixtures[name]=path
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    context=browser.new_context(viewport={'width':390,'height':844})
    context.add_init_script('''delete window.BarcodeDetector;const OriginalWorker=Worker;window.ops=[];window.Worker=class extends OriginalWorker{constructor(...a){super(...a);window.fixtureWorker=this;}postMessage(m,...a){ops.push(m.op);return super.postMessage(m,...a);}};
    window.cameraCalls=0;window.stops=0;Object.defineProperty(navigator.mediaDevices,'getUserMedia',{configurable:true,value:async options=>{cameraCalls++;if(options.audio!==false)throw Error('Microphone requested');throw new DOMException('Denied','NotAllowedError');}});''')
    context.route('**/webwallet/assets/worker.mjs',lambda r:r.fulfill(content_type='text/javascript',body=worker))
    page=context.new_page();page.set_default_timeout(10000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(args.url);print('Loaded scanner fixture',flush=True)
    assert page.locator('.app-footer a[href="/contact"]').count()==1
    page.get_by_label('Password',exact=True).fill('fixture-password');page.get_by_role('button',name='Unlock wallet',exact=True).click()
    page.evaluate('fixtureWorker.postMessage({id:-1,op:"fixture",data:{mode:"funded"}})')
    page.get_by_role('button',name='Refresh wallet',exact=True).click()
    expect(page.locator('.connection-chip')).to_have_text('Synced')
    page.get_by_role('button',name='Send',exact=True).click();page.get_by_label('Amount in ATHO').fill('1');page.get_by_role('button',name='Continue',exact=True).click()
    recipient=page.get_by_label('Recipient address');recipient.fill('unchanged');print('Recipient ready',flush=True)
    page.get_by_role('button',name='Scan',exact=True).click()
    assert page.evaluate('cameraCalls')==0
    page.get_by_role('button',name='Use camera',exact=True).click()
    expect(page.locator('#modal-body .form-error')).to_contain_text('permission was denied')
    for name in ('url','wrong-network','uri'):
        page.get_by_label('Choose QR image',exact=True).set_input_files(fixtures[name])
        expect(page.locator('#modal-body .form-error')).not_to_be_empty()
        expect(recipient).to_have_value('unchanged')
        assert page.evaluate('ops.filter(o=>["prepare","approve","resume"].includes(o)).length')==0
    page.get_by_label('Choose QR image',exact=True).set_input_files(fixtures['address'])
    expect(page.locator('#modal')).not_to_be_visible();expect(recipient).to_have_value(address)
    assert page.evaluate('ops.filter(o=>["prepare","approve","resume"].includes(o)).length')==0
    # A late camera permission result must be stopped after the dialog closes.
    page.evaluate('''()=>{Object.defineProperty(navigator.mediaDevices,'getUserMedia',{configurable:true,value:()=>new Promise(resolve=>window.grant=()=>resolve({getTracks:()=>[{stop:()=>stops++}]}))});}''')
    page.get_by_role('button',name='Scan',exact=True).click();page.get_by_role('button',name='Use camera',exact=True).click()
    page.locator('#modal-close').click();page.evaluate('grant()');page.wait_for_timeout(150);assert page.evaluate('stops')==1
    # Real local decoder accepts the generated image with no native detector.
    assert page.evaluate('typeof jsQR')=='function'
    assert page.evaluate('''async()=>{
      const {createQRScanner}=await import('/webwallet/assets/qr-scanner.mjs');let stops=0;
      const stream=new MediaStream();stream.getTracks=()=>[{stop:()=>stops++}];
      Object.defineProperty(navigator.mediaDevices,'getUserMedia',{configurable:true,value:async()=>stream});
      const video=document.createElement('video');video.play=async()=>{};
      const scanner=createQRScanner(video,()=>{throw Error('Unexpected scan');},()=>{});
      await scanner.start();Object.defineProperty(document,'hidden',{configurable:true,value:true});
      document.dispatchEvent(new Event('visibilitychange'));delete document.hidden;
      const stopped=stops===1&&video.srcObject===null;
      await scanner.start();scanner.close();return stopped&&stops===2&&video.srcObject===null;
    }''')
    rejected=page.evaluate('''async()=>{const {paymentQRText}=await import('/webwallet/assets/qr-scanner.mjs');return ['javascript:alert(1)','data:text/html,test','https://evil.invalid','<script>x</script>','x'.repeat(2049),'atho:T2\\n'].every(value=>{try{paymentQRText(value);return false;}catch{return true;}});}''')
    assert rejected
    for width in (320,390,768,1440):
        page.set_viewport_size({'width':width,'height':900});page.get_by_role('button',name='Scan',exact=True).click()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        expect(page.get_by_label('Choose QR image',exact=True)).to_be_visible();page.locator('#modal-close').click()
    assert not errors,errors
    browser.close()
print('PASS: local software QR decoding, camera opt-in/denial/late cleanup, unsafe/wrong-network QR rejection, no automatic prepare/sign/relay, responsive scanner and contact link.')
