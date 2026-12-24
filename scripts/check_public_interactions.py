"""Public navigation/control polish checks; no funds or wallet access."""
import argparse
from playwright.sync_api import sync_playwright, expect

parser=argparse.ArgumentParser()
parser.add_argument('--base',default='http://127.0.0.1:8081')
args=parser.parse_args()
base=args.base.rstrip('/')
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1000})
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base+'/contact.html')
    group=page.locator('.nav-dropdown').filter(has=page.locator('a.nav-dropdown-trigger',has_text='Resources'))
    trigger=group.locator('.nav-dropdown-trigger');panel=group.locator('.nav-dropdown-panel')
    expect(group.locator('a[aria-current="page"]')).to_contain_text('Contact')
    assert 'is-current' in group.get_attribute('class')
    trigger.focus();trigger.press('ArrowDown')
    expect(panel.locator('a').first).to_be_focused()
    expect(panel).to_be_visible()
    page.keyboard.press('Escape')
    expect(trigger).to_be_focused();expect(panel).to_be_hidden()
    trigger.press('ArrowDown');expect(panel.locator('a').first).to_be_focused()
    page.keyboard.press('Escape');page.keyboard.press('Tab')
    assert not panel.evaluate('n=>n.contains(document.activeElement)')
    for width in (320,390,768):
        page.set_viewport_size({'width':width,'height':950})
        page.goto(base+'/contact.html')
        toggle=page.locator('[data-menu-toggle]');nav=page.locator('[data-nav-panel]')
        expect(toggle).to_have_attribute('aria-expanded','false')
        assert nav.evaluate('n=>n.inert')
        toggle.click();expect(toggle).to_have_attribute('aria-expanded','true')
        assert not nav.evaluate('n=>n.inert')
        assert nav.evaluate('n=>n.scrollWidth<=n.clientWidth+1')
        # The full menu can scroll; every item stays reachable at narrow widths.
        nav.get_by_role('button',name='Resources',exact=True).click()
        contact=nav.locator('a[aria-current="page"]')
        contact.scroll_into_view_if_needed();expect(contact).to_be_visible()
        page.keyboard.press('Escape') # collapse the section first
        page.keyboard.press('Escape');expect(toggle).to_be_focused()
        expect(toggle).to_have_attribute('aria-expanded','false')
        assert nav.evaluate('n=>n.inert')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    page.set_viewport_size({'width':1440,'height':1000})
    page.goto(base+'/docs.html#web-wallet')
    expect(page.locator('.docs-view-title')).to_contain_text('Web Wallet')
    expect(page.locator('.docs-search input')).to_be_visible()
    page.locator('.docs-search input').focus()
    assert page.locator('.docs-search input').evaluate('n=>getComputedStyle(n).outlineStyle')=='solid'
    page.emulate_media(reduced_motion='reduce')
    page.goto(base+'/')
    assert page.locator('.simple-hero .button').first.evaluate('n=>getComputedStyle(n).transitionDuration')=='0s'
    expect(page.locator('.simple-hero a[href="./webwallet/"]')).to_be_visible()
    assert not errors,errors
    browser.close()
print('PASS: current-page navigation, dropdown ArrowDown/Escape, mobile menu reachability/focus/inert state, search focus and reduced motion.')
