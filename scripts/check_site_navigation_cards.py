"""Card destinations, stable navigation geometry, active sections and mobile controls."""
from playwright.sync_api import sync_playwright


def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-dev-shm-usage'])
        for width in (320,390,768,980,1024,1440,1920):
            page=browser.new_page(viewport={'width':width,'height':900})
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto('http://127.0.0.1:8081/')
            page.locator('.nav-section-toggle').first.wait_for(state='attached')
            cards=page.locator('#practical-tools article')
            assert cards.count()==3
            for i,path in enumerate(('/webwallet/','/docs#nodes-mining','/join')):
                link=cards.nth(i).locator('a')
                assert link.evaluate('(a)=>new URL(a.href).pathname+new URL(a.href).hash')==path
                assert link.bounding_box()['height']>=44
                assert link.evaluate('(a)=>a.scrollWidth<=a.clientWidth+1')
            if width>=980:
                nav=page.locator('.site-nav > a,.nav-dropdown > .nav-dropdown-trigger')
                boxes=nav.evaluate_all('(nodes)=>nodes.map(n=>{const b=n.getBoundingClientRect();return {x:b.x,y:b.y,w:b.width,h:b.height}})')
                centers=[box['y']+box['h']/2 for box in boxes]
                assert max(centers)-min(centers)<1,(width,boxes)
                assert all(box['h']==44 for box in boxes),(width,boxes)
                before=nav.first.bounding_box()
                page.evaluate("location.hash='about'")
                page.locator('.site-nav>a[href="#about"][aria-current=page]').wait_for()
                page.wait_for_function('document.querySelector("#about").getBoundingClientRect().top>=document.querySelector(".site-header").getBoundingClientRect().bottom')
                after=nav.first.bounding_box()
                assert abs(before['width']-after['width'])<1
                assert after['height']==44
                page.evaluate("location.hash='technology'")
                page.locator('.nav-dropdown-trigger[aria-current=page]').wait_for()
                assert not page.locator('.site-nav>a[href="#about"][aria-current]').count()
                trigger=page.locator('.nav-dropdown-trigger').first
                trigger.focus();page.keyboard.press('ArrowDown')
                assert page.locator('.nav-dropdown-panel a').first.evaluate('(e)=>e===document.activeElement')
                page.keyboard.press('Escape')
                assert trigger.evaluate('(e)=>e===document.activeElement')
            else:
                page.locator('[data-menu-toggle]').click()
                control=page.get_by_role('button',name='Technology',exact=True)
                control.click()
                assert control.get_attribute('aria-expanded')=='true'
                page.keyboard.press('Escape')
                assert control.get_attribute('aria-expanded')=='false'
                assert page.locator('[data-menu-toggle]').get_attribute('aria-expanded')=='true'
                page.keyboard.press('Escape')
                assert page.locator('[data-menu-toggle]').get_attribute('aria-expanded')=='false'
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            assert not errors,errors
            print('PASS cards/navigation:',width,flush=True)
            page.close()
        for path in ('/join.html','/releases.html','/docs.html#nodes-mining'):
            page=browser.new_page(viewport={'width':1440,'height':900})
            page.goto('http://127.0.0.1:8081'+path)
            page.locator('.nav-dropdown.is-current').wait_for()
            assert page.locator('.nav-dropdown.is-current').count()==1,path
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            page.close()
        browser.close()


if __name__=='__main__':main()
