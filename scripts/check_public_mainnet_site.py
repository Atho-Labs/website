"""Responsive launch presentation and bounded live-height fallback fixtures."""
from playwright.sync_api import sync_playwright

GENESIS = '000049dbe2985cfffd77f44f96633536f97b2c7a8b125664dd2be4a9e96dfe21651222880fe5d5c45402084c066072a7'


def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-dev-shm-usage'])
        for width in (320,390,768,1440):
            page=browser.new_page(viewport={'width':width,'height':900})
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.route('**/api/v1/status',lambda r:r.fulfill(json={'success':True,'network_id':'atho-mainnet','genesis_hash':GENESIS,'data':{'height':1234}}))
            for path in ('/','/releases.html'):
                page.goto('http://127.0.0.1:8081'+path)
                page.locator('#footer-columns a').first.wait_for()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,path)
                assert page.locator('.header-cta').inner_text()=='Download now'
                assert page.locator('.header-cta').get_attribute('href')=='/releases'
                if path=='/':
                    page.get_by_text('· #1,234',exact=True).wait_for()
                    assert page.locator('.simple-actions').first.get_by_role('link',name='Download now').count()==1
                    assert not page.get_by_text('Read documentation',exact=True).count()
                else:
                    assert 'does not include prebuilt installers' in page.locator('main').inner_text()
                    page.locator('.release-identity summary').click()
                    assert GENESIS in page.locator('.release-identity').inner_text()
                    if width in (390,1440):page.screenshot(path=f'/tmp/atho-public-releases-{width}.png',full_page=True)
                if width<768:
                    page.locator('[data-menu-toggle]').click()
                    assert page.locator('[data-menu-toggle]').get_attribute('aria-expanded')=='true'
                    page.keyboard.press('Escape')
                    assert page.locator('[data-menu-toggle]').get_attribute('aria-expanded')=='false'
            result=page.evaluate('''async()=>{
              const {validatedHeight}=await import('/assets/js/mainnet-live.mjs');
              const valid={success:true,network_id:'atho-mainnet',genesis_hash:''' + repr(GENESIS) + ''',data:{height:0}};
              if(validatedHeight(valid)!==0)throw Error('genesis');
              for(const bad of [{...valid,network_id:'atho-testnet'},{...valid,genesis_hash:'wrong'},...[-1,1.5,9007199254740992,null,'123'].map(height=>({...valid,data:{height}}))]){
                let rejected=false;try{validatedHeight(bad);}catch{rejected=true;}if(!rejected)throw Error('bad identity/height accepted');
              }return true;
            }''')
            assert result and not errors,errors
            print('PASS homepage/releases:',width,flush=True)
            page.close()
        # A failed or wrong-network upstream cannot stop fallback or invent a height.
        page=browser.new_page()
        attempts=[]
        def fallback(route):
            attempts.append(route.request.url)
            if len(attempts)==1:route.fulfill(status=503,json={'success':False});return
            route.fulfill(json={'success':True,'network_id':'atho-mainnet','genesis_hash':GENESIS,'data':{'height':42}})
        page.route('**/api/v1/status',fallback)
        page.goto('http://127.0.0.1:8081/')
        page.get_by_text('· #42',exact=True).wait_for()
        assert len(attempts)==2
        page.close()
        page=browser.new_page()
        page.route('**/api/v1/status',lambda r:r.fulfill(json={'success':True,'network_id':'atho-testnet','genesis_hash':'wrong','data':{'height':999}}))
        page.goto('http://127.0.0.1:8081/')
        page.get_by_text('· Status unavailable',exact=True).wait_for()
        assert '#999' not in page.locator('.mainnet-live-link').inner_text()
        browser.close()
    print('PASS live height: genesis, invalid values, network identity, failover and outage')


if __name__=='__main__':main()
