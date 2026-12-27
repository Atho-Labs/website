#!/usr/bin/env python3
"""Responsive explorer checks with deterministic, non-wallet fixtures."""
import json
import re
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import sync_playwright, expect

GENESIS = '000049dbe2985cfffd77f44f96633536f97b2c7a8b125664dd2be4a9e96dfe21651222880fe5d5c45402084c066072a7'
TX, BLOCK, ADDRESS = 'a'*96, 'b'*96, 'A2'+'a'*51
STAMP = 1797600000
TXDATA = dict(txid=TX, wtxid='c'*96, is_coinbase=False, input_count=2, output_count=2,
              size_bytes=9000, vsize_bytes=1500, fee_atoms='1500', value_atoms='1234567890123456',
              profile='hash', timestamp=STAMP)
BLOCKDATA = dict(height=120, hash=BLOCK, previous_block_hash='d'*96, timestamp=STAMP,
                 transaction_count=2, fees_total_atoms='1500', size_bytes=9500, vsize_bytes=1700,
                 weight_bytes=6800, header=dict(version=1, merkle_root='e'*96, witness_root='f'*96,
                                              nonce=42, difficulty_target='0'*90+'123456'))
ANALYTICS = dict(height=120, profiles=dict(lattice=8, hash=9, mixed=2),
                 days=[dict(day=f'2026-12-{i:02}', transactions=i*5, fee_atoms=str(i*1500),
                            blocks=i, size_bytes=i*9000) for i in range(1,19)],
                 recent_transactions=[TXDATA], funded_addresses=20, utxo_count=50,
                 miners=[dict(address=ADDRESS, blocks=15, reward_atoms='12000000000')],
                 recent_blocks=[dict(height=i, timestamp=STAMP+i*35, vsize=i*10) for i in range(110,121)])
SERIES = dict(start=STAMP-7*86400,end=STAMP+3600,index_height=120,step_seconds=3600,points=[dict(timestamp=STAMP-86400*i,end=STAMP-86400*i+3600,transactions=10-i,payments=2,blocks=3,fee_atoms='1500',output_atoms='1000000000',reward_atoms='2400000000',size_bytes=9000,vsize_bytes=1500,active_addresses=4,difficulty=1,hashrate_hps=2000000,block_seconds=35) for i in range(6,-1,-1)])
DASHBOARD = dict(activity=SERIES,recent=dict(items=[TXDATA]),status=dict(height=120, tip_hash=BLOCK, chain_synced=True, safe_to_serve=True,
                             network_name='mainnet', node_version='1.0.0', sync_best_height=120,
                             pruning=dict(healthy=True), index=dict(height=120,ready=True)),
                 stats=dict(total_transactions=300, estimated_hashrate='2.5 MH/s', difficulty_display='0.1',
                            circulating_supply_atoms='96000000000', average_block_time_seconds=35,
                            active_block_limit_vbytes=1000000,current_block_reward_atoms=800000000,
                            blocks_per_year=900820,blocks_until_next_era=999880,node_uptime='1 hour'),
                 blocks=[BLOCKDATA],analytics=ANALYTICS,
                 mempool=dict(transaction_count=1,mempool_vsize_bytes=1500,mempool_size_bytes=9000,
                              total_fee_atoms='1500',average_fee_atoms='1500',transactions=[dict(TXDATA,received_at=STAMP,feerate_atoms_per_vbyte=1)]))


def fixture(path):
    if path == '/explorer/node-map':
        import time
        return dict(scope='observer_union',observed_at=int(time.time()),unique_public_ips=3,unknown_ips=0,countries=[dict(code='US',count=2),dict(code='DE',count=1)],database_edition='2026-12',geolocation_available=True,excluded_connections=0,refresh_seconds=60,observers_available=4,observers_expected=4)
    if path == '/status': return DASHBOARD['status']
    if path == '/explorer/dashboard': return DASHBOARD
    if path == '/explorer/series': return SERIES
    if path == '/explorer/transactions': return dict(items=[TXDATA],start=SERIES['start'],end=SERIES['end'],total=1,has_more=False)
    if path == '/explorer/holders': return dict(items=[dict(address=ADDRESS,balance_atoms='1234567890123456',profile='hash',utxo_count=8)],has_more=True,index_height=120,distribution=dict(total_addresses=1,total_balance_atoms='1234567890123456',groups=[dict(label='1–100',count=1,balance_atoms='1234567890123456')]))
    if path == '/blocks/latest': return dict(blocks=[BLOCKDATA])
    if path == '/network/peers': return dict(active_peers=3,inbound_peers=1,outbound_peers=2,known_nodes=8,bytes_sent=1000,bytes_received=9000)
    if path == '/address-check': return dict(address=ADDRESS,navigation_allowed=True,typo_check='AB-1234-5678-9012')
    if path.startswith('/block/'):
        return dict(transactions=[TXDATA],has_more=False) if path.endswith('/transactions') else BLOCKDATA
    if path.startswith('/tx/'):
        part=path.rsplit('/',1)[-1]
        if part=='summary': return dict(transaction=TXDATA,source='chain',height=120,fee_atoms='1500')
        if part=='status': return dict(confirmations=1,canonical=True)
        if part=='inputs': return dict(items=[dict(index=0,previous_txid='d'*96,output_index=0,unlocking_script_bytes=20)],has_more=False)
        if part=='outputs': return dict(items=[dict(index=0,address_hint=ADDRESS,value_atoms='1234567890123456',address_typo_check='AB-1234-5678-9012')],has_more=False)
        if part=='proof': return dict(txid=TX,block_hash=BLOCK,proof=['e'*96])
    if path.startswith('/address/'):
        if path.endswith('/utxos'): return dict(utxos=[dict(txid=TX,vout=0,value_atoms='500000000',confirmations=1)],page=dict(offset=0,returned=1,total=1))
        return dict(typo_check='AB-1234-5678-9012',balance_atoms='500000000',spendable_atoms='500000000',immature_atoms='0',tx_count=1,utxo_count=1,
                    transactions=[dict(txid=TX,height=120,kind='received',net_atoms='500000000',timestamp=STAMP)],page=dict(offset=0,returned=1,total=1))
    raise AssertionError(path)


def main():
    errors=[];checks=0
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--disable-dev-shm-usage'])
        page=browser.new_page(has_touch=True)
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.route('https://fonts.googleapis.com/**',lambda route:route.abort())
        page.route('https://fonts.gstatic.com/**',lambda route:route.abort())
        def handle(route):
            path=urlsplit(route.request.url).path.removeprefix('/api/v1')
            data=fixture(path)
            if path=='/address-check':
                value=parse_qs(urlsplit(route.request.url).query).get('input',[''])[0]
                if value.startswith('T2'):
                    route.fulfill(status=400,json=dict(success=False,error='wrong_network'));return
                if re.fullmatch(r'[ATRP][2-9A-HJ-NP-Za-hjkmnp-z]{52}',value):data=dict(data,address=value)
            route.fulfill(json=dict(success=True,network_id='atho-mainnet',genesis_hash=GENESIS,data=data))
        api_pattern = re.compile(r'(?:https://74-208-219-116\.sslip\.io|http://127\.0\.0\.1:8090)/api/v1/')
        page.route(api_pattern,handle)
        saved_profiles = ANALYTICS['profiles']
        for width in (320, 1440):
            page.set_viewport_size(dict(width=width, height=900))
            for profiles, label in (({}, 'Awaiting the first signed payment'),
                                    ({'unknown': 1}, 'Some payment profiles are unclassified')):
                ANALYTICS['profiles'] = profiles
                page.goto('http://127.0.0.1:8082/explore/')
                page.get_by_text(label, exact=True).wait_for()
                assert not page.locator('.ex-overview-flow .ex-segment').count()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            ANALYTICS['error'] = 'index_retry'
            page.reload()
            page.get_by_text('Profile data is catching up', exact=True).wait_for()
            ANALYTICS.pop('error')
        ANALYTICS['profiles'] = saved_profiles
        views=['overview','blocks','mempool','holders','stats','mining','network','api','block','tx','address','transactions']
        for width in [320,390,768,1440]:
            page.set_viewport_size(dict(width=width,height=900))
            for view in views:
                identity=TX if view=='tx' else ADDRESS if view=='address' else '120'
                page.goto(f'http://127.0.0.1:8082/explore/?view={view}&id={identity}')
                page.wait_for_function('document.querySelector("#explorer-view").getAttribute("aria-busy")==="false"')
                assert not page.locator('.ex-error').count(),(width,view,page.locator('#explorer-view').inner_text())
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,view,'page overflow')
                assert not page.locator('a[href^="../explore/explore"]').count()
                if view=='block':
                    assert page.locator('.ex-block-detail h2').first.evaluate('(e)=>getComputedStyle(e).color')=='rgb(239, 168, 143)'
                    assert page.locator('.ex-hash.ex-id-block').first.evaluate('(e)=>getComputedStyle(e).color')=='rgb(239, 168, 143)'
                    assert page.locator('.ex-block-detail [data-copy]').count()>=2
                if view=='tx':
                    assert page.locator('.ex-hash.ex-id-tx').first.evaluate('(e)=>getComputedStyle(e).color')=='rgb(184, 173, 255)'
                if view=='address':
                    assert page.locator('.ex-hash.ex-id-address').first.evaluate('(e)=>getComputedStyle(e).color')=='rgb(166, 211, 255)'
                if view=='network':
                    content=page.locator('#explorer-view').inner_text()
                    assert 'Chain identity' in content and 'Genesis block' in content
                    assert not any(label in content for label in ('Full-node status','Known endpoints','Archive health','Software','Node uptime'))
                    assert 'Connection insights' in content and 'Archive response health' in content
                if view=='stats':
                    assert 'Node uptime' not in page.locator('#explorer-view').inner_text()
                if width in (390,1440):
                    buttons=page.locator('[data-expand-chart]')
                    count=buttons.count()
                    for index in range(count):
                        button=buttons.nth(index)
                        button.click()
                        dialog=page.locator('.ex-chart-dialog[open]')
                        assert dialog.count()==1,(view,'chart did not expand')
                        assert dialog.evaluate('(e)=>e.scrollWidth<=e.clientWidth+1'),(width,view,'expanded chart overflow')
                        assert dialog.bounding_box()['width']<=width,(width,view,'dialog wider than viewport')
                        assert page.locator('body').evaluate('(e)=>getComputedStyle(e).overflow')=='hidden'
                        if dialog.locator('.ex-plot svg').count():
                            assert dialog.locator('.ex-plot svg').bounding_box()['height']>=240
                        page.keyboard.press('Escape')
                        page.locator('.ex-chart-dialog').wait_for(state='detached')
                        expect(button).to_be_focused(timeout=2000)
                    if view=='overview':
                        sections=page.locator('.ex-overview-flow>.ex-panel')
                        activity,profiles=sections.nth(0).bounding_box(),sections.nth(1).bounding_box()
                        assert abs(activity['width']-profiles['width'])<1 and profiles['y']>=activity['y']+activity['height']
                        if width==1440:assert page.locator('.ex-transaction-map').bounding_box()['width']>400
                checks+=1
                if width==1440 and view=='overview':page.screenshot(path='/tmp/atho-explorer-desktop.png',full_page=True)
                if width==390 and view=='overview':page.screenshot(path='/tmp/atho-explorer-mobile.png',full_page=True)
        page.goto('http://127.0.0.1:8082/explore/')
        page.locator('.ex-block-tile').first.wait_for()
        assert page.get_by_role('button',name='Search',exact=True).inner_text()==''
        assert page.locator('#explorer-search>svg').count()==0,'No redundant search icon'
        for width in (320,390,1440):
            page.set_viewport_size(dict(width=width,height=900))
            field=page.locator('#search-input')
            for value in (ADDRESS,'A2'+'b'*51):
                field.fill(value)
                page.get_by_text('AB-1234-5678-9012',exact=True).wait_for()
                assert page.locator('#search-address-check').is_visible()
                assert page.locator('#search-address-check').evaluate('(e)=>e.scrollWidth<=e.clientWidth+1')
            for value in ('120',TX,'not an address',''):
                field.fill(value)
                assert page.locator('#search-address-check').is_hidden()
            assert not page.locator('#search-hint').count()
            assert field.evaluate('(e)=>{const c=document.createElement("canvas").getContext("2d");c.font=getComputedStyle(e).font;return c.measureText(e.placeholder).width<=e.clientWidth;}'),'Search placeholder must fit'
            field.fill('T2'+'a'*51)
            page.get_by_text('This address belongs to a different network.',exact=True).wait_for()
            assert not page.locator('#search-address-check strong').count()
            field.fill(ADDRESS);field.fill('120')
            page.wait_for_timeout(400)
            assert page.locator('#search-address-check').is_hidden(),'Stale checks must not reappear'
        saved_pool=DASHBOARD['mempool']
        for width in (320,390,1440):
            page.set_viewport_size(dict(width=width,height=900))
            page.goto('http://127.0.0.1:8082/explore/?view=mempool')
            page.locator('.ex-map-tile').wait_for()
            assert page.locator('.ex-map-tile').evaluate('(e)=>Math.abs(parseFloat(e.style.width)*parseFloat(e.style.height)-10000)<.001')
            assert page.locator('.ex-pool-capacity progress').get_attribute('value')=='0.15'
            page.get_by_role('button',name='Block scale',exact=True).click()
            assert page.locator('.ex-map-reserve.capacity').count()==1
            assert page.locator('.ex-map-tile').evaluate('(e)=>Math.abs(parseFloat(e.style.width)*parseFloat(e.style.height)-15)<.001')
            assert page.locator('.ex-pool-capacity progress').get_attribute('value')=='0.15'
            page.get_by_role('button',name='Fit activity',exact=True).click()
            assert page.locator('.ex-map-reserve.capacity').count()==0
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        for count in (2,500):
            transactions=[dict(TXDATA,txid=f'{i:096x}',vsize_bytes=(i+1)*100,feerate_atoms_per_vbyte=1+i%11) for i in range(count)]
            DASHBOARD['mempool']=dict(saved_pool,transactions=transactions,transaction_count=count,mempool_vsize_bytes=sum(t['vsize_bytes'] for t in transactions))
            page.goto('http://127.0.0.1:8082/explore/?view=mempool')
            page.wait_for_function('(n)=>document.querySelectorAll(".ex-map-tile").length===n',arg=count)
            assert not page.locator('.ex-map-reserve.capacity').count()
            assert page.locator('.ex-map-tile').evaluate_all('(els)=>Math.abs(els.reduce((sum,e)=>sum+parseFloat(e.style.width)*parseFloat(e.style.height),0)-10000)<.001')
        DASHBOARD['mempool']=saved_pool
        DASHBOARD['mempool']=dict(transaction_count=0,mempool_vsize_bytes=0,mempool_size_bytes=0,total_fee_atoms='0',transactions=[])
        for width in (320,390,1440):
            page.set_viewport_size(dict(width=width,height=900))
            page.goto('http://127.0.0.1:8082/explore/?view=mempool')
            page.get_by_text('Mempool is clear',exact=True).wait_for()
            assert page.locator('.ex-map-idle').inner_text().find('No pending network transactions observed.')>=0
            assert 'this node' not in page.locator('.ex-mempool-dashboard').inner_text().lower()
            assert page.locator('.ex-map-tile').count()==0,'Empty pool must not contain fake transactions'
            assert page.locator('.ex-map-idle').evaluate('(e)=>e.scrollHeight<=e.clientHeight+1'),'Empty state must not clip'
            assert page.locator('.ex-mempool-dashboard').evaluate('(e)=>e.scrollWidth<=e.clientWidth+1'),'Mempool content must not clip inside the panel'
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
            assert page.locator('h2',has_text='Pending payments').count()==0
            if width==390:page.screenshot(path='/tmp/atho-empty-mempool-mobile.png',full_page=True)
            if width==1440:page.screenshot(path='/tmp/atho-empty-mempool-desktop.png',full_page=True)
            page.locator('[data-expand-chart]').first.click()
            page.locator('.ex-chart-dialog .ex-map-idle').wait_for()
            assert page.locator('.ex-chart-dialog .ex-map-idle').evaluate('(e)=>e.scrollHeight<=e.clientHeight+1')
            page.keyboard.press('Escape');page.locator('.ex-chart-dialog').wait_for(state='detached')
        DASHBOARD['mempool']=dict(saved_pool,transactions=[])
        page.goto('http://127.0.0.1:8082/explore/?view=mempool')
        page.get_by_text('Transaction map unavailable',exact=True).wait_for()
        assert not page.locator('.ex-map-idle').count(),'Missing tile data must not be shown as an empty pool'
        DASHBOARD['mempool']=saved_pool
        page.goto('http://127.0.0.1:8082/explore/?view=tx&id='+TX)
        page.get_by_role('button',name='View inclusion proof').click()
        page.locator('.ex-code').wait_for()
        assert TX in page.locator('.ex-code').inner_text()
        assert '12,345,678.90123456' in page.locator('#explorer-view').inner_text()
        math=page.evaluate("""async()=>{
          const {layoutTreemap,blockAge}=await import('/assets/js/explorer-layout.mjs?v=20261219');
          const items=Array.from({length:500},(_,i)=>({txid:String(i).padStart(96,'0'),vsize_bytes:i+1}));
          const cells=layoutTreemap(items),sum=items.reduce((n,t)=>n+t.vsize_bytes,0);
          if(cells.length!==500)throw Error('layout count');
          for(const c of cells){if(c.x<0||c.y<0||c.x+c.w>100.000001||c.y+c.h>100.000001)throw Error('bounds');if(Math.abs(c.w*c.h/10000-c.weight/sum)>1e-9)throw Error('area');}
          for(let i=0;i<cells.length;i++)for(let j=i+1;j<cells.length;j++){const a=cells[i],b=cells[j];if(Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x)>1e-8&&Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y)>1e-8)throw Error('overlap');}
          const reserved=layoutTreemap([{txid:'a',vsize_bytes:250}],1000,400);
          const single=layoutTreemap([{txid:'a',vsize_bytes:250}],0,250);
          if(single.length!==1||single[0].w*single[0].h!==10000)throw Error('single fitted tile');
          const pair=layoutTreemap([{txid:'a',vsize_bytes:1000},{txid:'b',vsize_bytes:3000}],0,4000);
          for(const c of pair)if(Math.abs(c.w*c.h/10000-c.weight/4000)>1e-9)throw Error('pair fitted ratio');
          const grouped=layoutTreemap(items,0,sum+5000);
          if(grouped.find(c=>c.tx.kind==='other').weight!==5000||grouped.some(c=>c.tx.kind==='capacity'))throw Error('fitted omitted pending');
          if(reserved.find(c=>c.tx.kind==='capacity').weight!==600)throw Error('unused budget');
          if(reserved.find(c=>c.tx.kind==='other').weight!==150)throw Error('other pending');
          if(blockAge(900,1000)!=='1 min 40 sec ago')throw Error('age');
          if(blockAge(1000,900)!=='In 1 min 40 sec')throw Error('future time');
          return true;
        }""")
        assert math
        chart_checks=page.evaluate("""async()=>{
          const {chart}=await import(document.querySelector('script[type=module]').src);
          const holder=document.createElement('div');holder.innerHTML=chart([{timestamp:100,transactions:1},{timestamp:101,transactions:2},{timestamp:110,transactions:3}],'transactions','Test','tx');
          const xs=[...holder.querySelectorAll('circle')].map(c=>Number(c.getAttribute('cx')));
          if(Math.abs((xs[2]-xs[1])/(xs[1]-xs[0])-9)>1e-8)throw Error('time scaling');
          holder.innerHTML=chart([{timestamp:100,v:1},{timestamp:101,v:null},{timestamp:110,v:3}],'v','Missing');
          if((holder.querySelector('[data-chart-line]').getAttribute('d').match(/M/g)||[]).length!==2)throw Error('missing observation bridged');
          return true;
        }""")
        assert chart_checks
        page.goto('http://127.0.0.1:8082/explore/?view=stats')
        page.locator('[data-expand-chart]').first.wait_for()
        assert all(not text.strip() for text in page.locator('[data-expand-chart]').all_text_contents()),'Expand controls must be icon-only'
        inline=page.locator('.ex-chart[data-chart]')
        assert inline.count()==12
        for index in range(inline.count()):
            root=inline.nth(index);root.scroll_into_view_if_needed()
            plot=root.locator('.ex-plot svg').bounding_box()
            x,y=plot['x']+plot['width']*.1,plot['y']+plot['height']*.5
            page.mouse.move(x,y);page.mouse.down()
            page.mouse.move(plot['x']+plot['width']*.9,y,steps=8);page.mouse.up()
            assert root.locator('.ex-scrub-readout strong').count()==1
            assert float(root.locator('[data-chart-cursor] line').get_attribute('x1'))>300
            assert 'view=stats' in page.url,'Scrubbing must not navigate'
            assert not root.get_attribute('data-chart-active')
        # A real one-finger swipe inspects inline charts, not just a tap.
        page.set_viewport_size(dict(width=390,height=900))
        root=inline.first;root.scroll_into_view_if_needed();plot=root.locator('.ex-plot svg').bounding_box()
        x,y=plot['x']+plot['width']*.15,plot['y']+plot['height']*.5
        cdp=page.context.new_cdp_session(page)
        cdp.send('Input.dispatchTouchEvent',dict(type='touchStart',touchPoints=[dict(x=x,y=y,id=1)]))
        for fraction in (.3,.5,.7,.9):cdp.send('Input.dispatchTouchEvent',dict(type='touchMove',touchPoints=[dict(x=plot['x']+plot['width']*fraction,y=y,id=1)]))
        cdp.send('Input.dispatchTouchEvent',dict(type='touchEnd',touchPoints=[]))
        assert float(root.locator('[data-chart-cursor] line').get_attribute('x1'))>300
        assert not root.get_attribute('data-chart-active')
        root.locator('.ex-plot').focus();page.keyboard.press('Home');page.keyboard.press('ArrowRight')
        assert root.locator('.ex-scrub-readout strong').count()==1
        page.locator('[data-expand-chart]').first.click()
        dialog=page.locator('.ex-chart-dialog[open]')
        stage=dialog.locator('.ex-chart-stage')
        plot=stage.locator('svg').bounding_box()
        page.mouse.move(plot['x']+plot['width']*.65,plot['y']+plot['height']*.4)
        page.mouse.wheel(0,-500)
        page.wait_for_function("document.querySelector('[data-zoom-level]').textContent!=='1×'")
        assert dialog.locator('.ex-chart-readout strong').count()==1
        assert dialog.locator('.ex-chart-readout a').count()==1
        assert 'view=stats' in page.url,'Inspecting a point must not navigate away'
        dialog.get_by_role('button',name='Reset',exact=True).click()
        assert dialog.locator('[data-zoom-level]').inner_text()=='1×'
        stage.focus();page.keyboard.press('+')
        assert dialog.locator('[data-zoom-level]').inner_text()=='2×'
        dialog.get_by_role('button',name='Pan',exact=True).click()
        before=stage.locator('.ex-time-axis').inner_text();plot=stage.locator('svg').bounding_box()
        page.mouse.move(plot['x']+plot['width']*.7,plot['y']+plot['height']*.5);page.mouse.down()
        page.mouse.move(plot['x']+plot['width']*.3,plot['y']+plot['height']*.5,steps=8);page.mouse.up()
        assert stage.locator('.ex-time-axis').inner_text()!=before,'Explicit Pan must move a zoomed time window'
        dialog.get_by_role('button',name='Pan',exact=True).click()
        stage.focus()
        page.keyboard.press('ArrowRight')
        assert dialog.locator('.ex-chart-readout strong').count()==1
        page.keyboard.press('Home')
        assert dialog.locator('[data-zoom-level]').inner_text()=='1×'
        for _ in range(8):dialog.get_by_role('button',name='Zoom in',exact=True).click(force=True)
        assert 1<float(dialog.locator('[data-zoom-level]').inner_text().replace('×',''))<=32
        assert stage.locator('svg').count()==1,'Sparse data must not zoom into a blank plot'
        assert stage.evaluate('(e)=>Number(e.dataset.rangeEnd)-Number(e.dataset.rangeStart)>=Number(e.dataset.minSpan)-.01')
        assert dialog.get_by_role('button',name='Zoom in',exact=True).is_disabled()
        dialog.get_by_role('button',name='Reset',exact=True).click()
        page.keyboard.press('Escape');dialog.wait_for(state='detached')
        page.set_viewport_size(dict(width=390,height=900))
        page.locator('[data-expand-chart]').first.click()
        dialog=page.locator('.ex-chart-dialog[open]')
        plot=dialog.locator('.ex-chart-stage svg').bounding_box()
        x,y=plot['x']+plot['width']/2,plot['y']+plot['height']/2
        page.touchscreen.tap(x,y)
        assert dialog.locator('.ex-chart-readout strong').count()==1
        before=dialog.locator('.ex-chart-readout').inner_text()
        cdp=page.context.new_cdp_session(page)
        cdp.send('Input.dispatchTouchEvent',dict(type='touchStart',touchPoints=[dict(x=x,y=y,id=1)]))
        cdp.send('Input.dispatchTouchEvent',dict(type='touchMove',touchPoints=[dict(x=plot['x']+plot['width']*.95,y=y,id=1)]))
        cdp.send('Input.dispatchTouchEvent',dict(type='touchEnd',touchPoints=[]))
        page.wait_for_timeout(40)
        assert dialog.locator('.ex-chart-readout').inner_text()!=before,'Expanded finger drag must scrub values'
        assert dialog.locator('[data-zoom-level]').inner_text()=='1×','Scrubbing must not pan or zoom'
        cdp=page.context.new_cdp_session(page)
        cdp.send('Input.dispatchTouchEvent',dict(type='touchStart',touchPoints=[dict(x=x-30,y=y,id=1),dict(x=x+30,y=y,id=2)]))
        cdp.send('Input.dispatchTouchEvent',dict(type='touchMove',touchPoints=[dict(x=x-70,y=y,id=1),dict(x=x+70,y=y,id=2)]))
        cdp.send('Input.dispatchTouchEvent',dict(type='touchEnd',touchPoints=[]))
        assert dialog.locator('[data-zoom-level]').inner_text()!='1×','Pinch must zoom'
        dialog.get_by_role('button',name='Reset',exact=True).click()
        dialog.get_by_role('button',name='Close expanded chart').click();dialog.wait_for(state='detached')
        page.goto('http://127.0.0.1:8082/explore/?view=tx&id='+TX)
        page.locator('.ex-copy').first.wait_for()
        page.context.grant_permissions(['clipboard-read','clipboard-write'])
        page.locator('.ex-copy').first.click()
        assert page.evaluate('navigator.clipboard.readText()')==TX
        assert all(not text.strip() for text in page.locator('.ex-copy').all_text_contents())
        page.goto('http://127.0.0.1:8082/explore/')
        page.locator('.ex-block-tile').first.wait_for()
        page.evaluate("window.previousBlock=document.querySelector('.ex-block-tile');window.previousTile=document.querySelector('.ex-map-tile')")
        DASHBOARD['blocks'].insert(0,dict(BLOCKDATA,height=121,hash='9'*96))
        DASHBOARD['mempool']['transactions'].append(dict(TXDATA,txid='8'*96,vsize_bytes=30000,feerate_atoms_per_vbyte=3))
        DASHBOARD['mempool']['transaction_count']=2
        DASHBOARD['mempool']['mempool_vsize_bytes']=31500
        page.evaluate("window.dispatchEvent(new Event('online'))")
        page.wait_for_function("document.querySelectorAll('.ex-map-tile').length===2")
        assert page.evaluate("previousBlock.isConnected&&previousTile.isConnected"),'Live tiles must be reused, not flashed away'
        assert page.locator('.ex-fee-legend').count()==1
        colors=page.locator('.ex-map-tile').evaluate_all('(tiles)=>tiles.map(el=>getComputedStyle(el).backgroundColor)')
        assert len(set(colors))==2,'Different fee bands must have different colors'
        assert '0.35s' in page.locator('.ex-map-tile').first.evaluate('(el)=>getComputedStyle(el).transitionDuration')
        assert page.locator('#explorer-view h2',has_text='Recent blocks').count()==0
        page.locator('.ex-chart .ex-plot').first.click()
        page.locator('.ex-scrub-readout a').first.click()
        page.wait_for_url(re.compile(r'view=transactions.*since=.*until='))
        page.emulate_media(reduced_motion='reduce')
        page.goto('http://127.0.0.1:8082/explore/')
        page.locator('.ex-map-tile').first.wait_for()
        assert set(page.locator('.ex-map-tile').first.evaluate('(el)=>getComputedStyle(el).transitionDuration').split(', '))=={'0s'}
        page.emulate_media(reduced_motion='no-preference')
        page.locator('#network-select').select_option('testnet')
        page.get_by_text('Public testnet is currently offline',exact=True).wait_for()
        assert not page.locator('.ex-metric').count(), 'Mainnet values must not appear on offline testnet'
        page.locator('#network-select').select_option('mainnet')
        page.locator('.ex-block-tile').first.wait_for()
        page.locator('#search-input').fill('120');page.locator('#explorer-search').evaluate('(e)=>e.requestSubmit()')
        page.wait_for_url(re.compile(r'view=block'))
        page.locator('#search-input').fill('<img src=x onerror=alert(1)>');page.locator('#explorer-search').evaluate('(e)=>e.requestSubmit()')
        page.wait_for_url(re.compile(r'view=address'))
        assert page.locator('#explorer-view img').count()==0
        page.goto('http://127.0.0.1:8082/explore/?view=tx&id=bad')
        page.locator('.ex-error').wait_for()
        page.unroute(api_pattern,handle)
        page.route(api_pattern,lambda route:route.fulfill(json=dict(success=True,genesis_hash='f'*96,network_id='atho-mainnet',data=DASHBOARD)))
        page.goto('http://127.0.0.1:8082/explore/')
        page.locator('.ex-error').wait_for()
        assert 'identity does not match' in page.locator('.ex-error').inner_text()
        assert not errors,errors
        browser.close()
    print(f'{checks} explorer viewport/view checks passed, plus chart expansion, wheel/pinch/keyboard zoom, point readouts, 32× zoom bounds, fee colors, live tiles, reduced motion, 500-tile layout, precision and network identity checks.')


if __name__=='__main__':main()
