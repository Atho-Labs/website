#!/usr/bin/env python3
"""Bounded block reward lookups, split outputs, failures and mobile regressions."""
import copy
import re
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright
from check_explorer import fixture, GENESIS, BLOCKDATA, TXDATA, ADDRESS

REWARD='9'*96


def main():
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-dev-shm-usage'])
        for width,scenario in [(320,'single'),(390,'single'),(1440,'single'),(320,'large'),(390,'unindexed'),(390,'split'),(390,'page'),(390,'nonaddress'),(390,'failure'),(390,'genesis')]:
            page=browser.new_page(viewport={'width':width,'height':900})
            errors=[];requests=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.route('https://fonts.googleapis.com/**',lambda r:r.abort())
            page.route('https://fonts.gstatic.com/**',lambda r:r.abort())
            block=copy.deepcopy(BLOCKDATA)
            if scenario=='genesis':block['height']=0
            reward=dict(TXDATA,txid=REWARD,is_coinbase=True,profile='coinbase',value_atoms='800001500',first_address=ADDRESS,output_count=27 if scenario=='split' else 1)
            if scenario=='large':reward['value_atoms']='18446744073709551615'
            if scenario=='unindexed':reward.pop('value_atoms')
            def handle(route):
                url=urlsplit(route.request.url);path=url.path.removeprefix('/api/v1');query=parse_qs(url.query);requests.append((path,query))
                if path.startswith('/block/'):
                    if path.endswith('/transactions'):
                        first=query.get('offset',['0'])==['0']
                        txs=[] if scenario=='genesis' else [reward] if first else [TXDATA]
                        data=dict(block_hash=block['hash'],transactions=txs,has_more=first and scenario=='page')
                    else:data=block
                elif path==f'/tx/{REWARD}/outputs':
                    if scenario=='failure':route.fulfill(status=503,json={'success':False,'error':'temporarily_unavailable'});return
                    count=25 if scenario=='split' else 1
                    data=dict(txid=REWARD,total=reward['output_count'],has_more=scenario=='split',items=[dict(index=i,address_hint=None if scenario=='nonaddress' else ADDRESS,value_atoms=('800001474' if i==0 else '1') if scenario=='split' else reward.get('value_atoms','800001500')) for i in range(count)])
                else:data=fixture(path)
                route.fulfill(json={'success':True,'network_id':'atho-testnet','genesis_hash':GENESIS,'data':data})
            page.route(re.compile(r'http://127\.0\.0\.1:8090/api/v1/'),handle)
            page.goto(f'http://127.0.0.1:8082/explore/?view=block&id={block["height"]}'+('&page=1' if scenario=='page' else ''),wait_until='domcontentloaded')
            page.locator('.ex-block-detail .ex-details').wait_for(timeout=20000)
            assert not page.locator('.ex-error').count()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,scenario)
            card=page.locator('.ex-block-detail>.ex-panel').first
            assert card.locator('.ex-panel-head h2').inner_text()=='Block details'
            assert not page.locator('.ex-reward-summary').count()
            if scenario=='genesis':
                assert 'Genesis anchor' in card.inner_text()
                assert not any(path.startswith('/tx/') for path,_ in requests)
            else:
                assert ('184,467,440,737.09551615 ATHO' if scenario=='large' else '8.00001500 ATHO') in card.inner_text()
                assert page.locator(f'[data-copy="{REWARD}"]').count()
                if scenario=='nonaddress':assert 'Non-address reward output' in card.inner_text()
                else:
                    assert card.locator(f'a[href*="id={ADDRESS}"]').count()
                    assert card.locator(f'[data-copy="{ADDRESS}"]').count()
                if scenario=='split':
                    assert len([label for label in card.locator('dt').all_text_contents() if label.startswith('Reward output #')])==25
                    assert 'Showing 25 of 27 reward outputs' in page.locator('#explorer-view').inner_text()
                if scenario=='failure':assert 'temporarily unavailable' in page.locator('#explorer-view').inner_text().lower()
                if scenario=='page':assert any(query.get('limit')==['1'] and query.get('offset')==['0'] for path,query in requests if path.endswith('/transactions'))
                output_calls=[query for path,query in requests if path==f'/tx/{REWARD}/outputs']
                assert len(output_calls)<=2 and all(query.get('limit')==['25'] for query in output_calls)
            assert not errors,errors
            if width==390 and scenario=='single':page.locator('.ex-block-detail').screenshot(path='/tmp/atho-block-reward-mobile.png')
            print('PASS block reward',width,scenario,flush=True)
            page.close()
        browser.close()


if __name__=='__main__':main()
