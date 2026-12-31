#!/usr/bin/env python3
"""Test public image embedding from a separate isolated browser origin.

Uses no wallet or keys. This is a browser compatibility check, not a social
platform rendering or cache invalidation test.
"""
from playwright.sync_api import sync_playwright

images=['https://explorer.atho.io/assets/media/network-share-card-v002.png','https://webwallet.atho.io/assets/media/webwallet-share-card-v002.png']
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/opt/google/chrome/chrome',headless=True,args=['--renderer-process-limit=2','--js-flags=--max-old-space-size=128'])
 context=browser.new_context()
 page=context.new_page();page.set_default_timeout(20000)
 context.route('https://preview.invalid/',lambda r:r.fulfill(status=200,headers={'Content-Type':'text/html','Cross-Origin-Embedder-Policy':'require-corp'},body='<!doctype html><title>Isolated image preview test</title>'))
 page.goto('https://preview.invalid/')
 result=page.evaluate('''async urls=>await Promise.all(urls.map(src=>new Promise(resolve=>{const im=new Image();im.onload=()=>resolve({src,ok:true,width:im.naturalWidth,height:im.naturalHeight});im.onerror=()=>resolve({src,ok:false});im.src=src;document.body.append(im)})))''',images)
 assert all(r['ok'] and r['width']>0 and r['height']>0 for r in result),result
 print('PASS: both original artworks embed across origins under an explicit isolation policy:',result)
 context.close();browser.close()
