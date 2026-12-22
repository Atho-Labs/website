#!/usr/bin/env python3
"""Visual-layout regression with a non-signing wallet fixture. No real funds."""
from playwright.sync_api import sync_playwright,expect
import json

FIXTURE=r'''
const wallets=[{id:'button-fixture',name:'My wallet',network:'testnet',addresses:[]},{id:'second-fixture',name:'Second wallet',network:'testnet',addresses:[]}];
let pub=wallets[0];
onmessage=({data:m})=>{
  let result;
  if(m.op==='init')result={vaults:wallets};
  else if(m.op==='unlock'){pub=wallets.find(w=>w.id===m.data.id);result=pub;}
  else if(m.op==='list')result=wallets;
  else if(m.op==='sync')result={public:pub,available:'0',pending:'0',immature:'0',history:[],tip:{height:123},updated:Date.now(),relay:true};
  else result={ok:true};
  postMessage({id:m.id,result});
};
'''

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    context=browser.new_context()
    context.route('**/webwallet/assets/worker.mjs',lambda r:r.fulfill(content_type='text/javascript',body=FIXTURE))
    page=context.new_page()
    page.goto('http://127.0.0.1:8083/webwallet/')
    page.get_by_role('button',name='Diagnostics',exact=True).click()
    assert json.loads(page.locator('.diagnostic-log').inner_text())['version']=='0.01'
    page.get_by_role('button',name='Close dialog',exact=True).click()
    page.get_by_label('Password',exact=True).fill('non-secret-fixture')
    page.get_by_role('button',name='Unlock wallet',exact=True).click()
    expect(page.locator('.connection-chip')).to_have_text('Synced')
    page.locator('.wallet-switch').click()
    expect(page.get_by_role('dialog')).to_be_visible()
    expect(page.get_by_role('dialog')).not_to_contain_text('null')
    page.locator('.wallet-list>button').nth(1).click()
    expect(page.locator('#vault-choice')).to_have_value('second-fixture')
    page.get_by_label('Password',exact=True).fill('non-secret-fixture')
    page.get_by_role('button',name='Unlock wallet',exact=True).click()
    expect(page.locator('.wallet-switch')).to_contain_text('Second wallet')
    page.locator('.wallet-switch').click()
    expect(page.get_by_role('dialog')).not_to_contain_text('null')
    expect(page.locator('.wallet-list .chip')).to_have_count(1)
    for width in (1440,390,320):
        page.set_viewport_size({'width':width,'height':900})
        button=page.get_by_role('button',name='Add wallet',exact=True)
        bounds=button.bounding_box();svg=button.locator('svg').bounding_box()
        row=page.locator('.active-wallet').bounding_box()
        assert abs(bounds['width']-row['width'])<1
        assert svg['width']>=24 and svg['height']>=24
        assert abs(svg['y']+svg['height']/2-bounds['y']-bounds['height']/2)<1
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        expect(page.locator('.beta-chip')).to_have_text('Beta v0.01')
        if width in (1440,390):page.screenshot(path=f'/tmp/atho-wallet-picker-{width}.png',full_page=True)
    page.get_by_role('button',name='Add wallet',exact=True).click()
    expect(page.get_by_role('button',name='Create wallet',exact=True)).to_be_visible()
    expect(page.get_by_role('button',name='Import wallet',exact=True)).to_be_visible()
    page.goto('http://127.0.0.1:8083/')
    for width in (1440,390,320):
        page.set_viewport_size({'width':width,'height':900})
        badges=page.locator('.simple-hero .simple-actions .button>small')
        assert badges.all_text_contents()==['Beta','Testnet']
        assert badges.evaluate_all('nodes=>nodes.every(n=>{const s=getComputedStyle(n);return ["inline-flex","flex"].includes(s.display)&&s.borderTopStyle==="solid"&&s.borderTopWidth==="1px";})')
        assert page.locator('.simple-hero .simple-actions .button').evaluate_all('nodes=>nodes.every(n=>parseFloat(getComputedStyle(n).gap)>=10)')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if width==1440:page.locator('.simple-hero').screenshot(path='/tmp/atho-home-button-badges.png')
    context.close();browser.close()
    print('PASS: two-wallet switching without null text, single current-wallet badge, Beta v0.01, full-width add button, centered 25px icon, outlined homepage badges, no overflow at 320/390/1440px.')
