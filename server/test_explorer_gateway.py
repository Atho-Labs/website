"""Read-only gateway, canonical-index and rollback regression checks."""
import io
import json
from pathlib import Path
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from explorer_gateway import APIError, GENESIS, Gateway, Handler, Index, Node, Server, public_route, json_safe

TX0, TX1, TX2 = ('a' * 96, 'b' * 96, 'c' * 96)


class FakeNode:
    genesis = GENESIS

    def __init__(self):
        self.bad = False

    def get(self, path, ttl=0):
        if path == '/network/peers':
            return {'active_peers': 2, 'known_peer_addresses': ['private-peer']}
        if path.startswith('/block/'):
            height = 0 if '/0' in path else 1
            block = {'height': height, 'hash': str(height) * 96 if height else GENESIS,
                     'previous_block_hash': GENESIS if height else '0' * 96, 'timestamp': 1700000000 + height,
                     'size_bytes': 1000, 'vsize_bytes': 500, 'fees_total_atoms': 1,
                     'transactions': [{'txid': TX0 if not height else TX1,
                                       'is_coinbase': not height}],
                     'transactions_page': {'has_more': False}}
            return block
        if '/outputs?' in path:
            return {'items': [{'index': 0, 'value_atoms': '799999999' if TX1 in path else '800000000',
                               'address_hint': None}], 'has_more': False}
        if '/inputs?' in path:
            txid = TX2 if self.bad else TX0
            return {'items': [{'previous_txid': txid, 'output_index': 0}], 'has_more': False}
        if path.endswith('/summary'):
            return {'fee_atoms': '1'}
        raise AssertionError(path)


class IndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.node = FakeNode()
        self.index = Index(Path(self.temp.name) / 'index.sqlite', self.node)

    def tearDown(self):
        self.temp.cleanup()

    def test_genesis_and_canonical_spend(self):
        self.index.block(0)
        self.index.block(1)
        self.assertEqual(self.index.tip()['height'], 1)
        with self.index.connection() as db:
            self.assertEqual(db.execute('SELECT spent_by FROM outputs WHERE txid=?', (TX0,)).fetchone()[0], TX1)
            self.assertEqual(db.execute('SELECT value FROM txs WHERE txid=?', (TX1,)).fetchone()[0], 799999999)

    def test_history_time_boundaries_and_paging(self):
        self.index.block(0)
        self.index.block(1)
        result=self.index.transactions(1,0,start=1700000000,end=1700000002)
        self.assertEqual(result['total'],2)
        self.assertTrue(result['has_more'])
        self.assertEqual(result['items'][0]['txid'],TX1)
        self.assertEqual(self.index.transactions(1,1,start=result['start'],end=result['end'])['items'][0]['txid'],TX0)
        self.assertEqual(self.index.transactions(25,0,start=1700000000,end=1700000001)['total'],1)
        for start,end in [(1,1),(2,1),(-1,1),(1,31*86400)]:
            with self.assertRaises(APIError):self.index.transactions(25,0,start=start,end=end)

    def test_series_exact_totals_zero_bins_and_missing_estimates(self):
        self.index.block(0)
        self.index.block(1)
        series=self.index.series(7,now=1700003600)
        self.assertLessEqual(len(series['points']),169)
        self.assertEqual(sum(p['transactions'] for p in series['points']),2)
        self.assertEqual(sum(int(p['output_atoms']) for p in series['points']),1599999999)
        self.assertEqual(sum(int(p['fee_atoms']) for p in series['points']),2)  # Fake block summaries each report one atom.
        self.assertTrue(any(p['transactions']==0 for p in series['points']))
        self.assertTrue(all(p['hashrate_hps'] is None for p in series['points']))
        self.assertEqual(series['points'][0]['timestamp'],series['start'])
        self.assertEqual(series['points'][-1]['end'],series['end'])
        self.assertTrue(all(a['end']==b['timestamp'] for a,b in zip(series['points'],series['points'][1:])))

    def test_holder_distribution_matches_ranked_total(self):
        self.index.block(0)
        with self.index.connection() as db:
            db.executemany('INSERT INTO balances(address,value,utxo_count,profile) VALUES(?,?,?,?)',[(f'T{i:052}',i+1,1,'hash') for i in range(205)])
        result=self.index.holders(25,0)
        distribution=result['distribution']
        self.assertEqual(distribution['total_addresses'],205)
        self.assertEqual(int(distribution['total_balance_atoms']),sum(range(1,206)))
        self.assertEqual([g['count'] for g in distribution['groups']],[100,100,5,0,0])
        self.assertEqual(int(result['items'][0]['balance_atoms']),205)

    def test_series_difficulty_and_observed_work(self):
        self.index.block(0)
        self.index.block(1)
        target='0000'+'f'*92
        with self.index.connection() as db:
            db.execute('UPDATE blocks SET difficulty=?',(target,))
        populated=[p for p in self.index.series(1,now=1700003600)['points'] if p['blocks']]
        self.assertEqual(len(populated),1)
        self.assertEqual(populated[0]['difficulty'],1)
        self.assertEqual(populated[0]['block_seconds'],1)
        self.assertEqual(populated[0]['hashrate_hps'],(1<<384)//(int(target,16)+1))

    def test_rollback_restores_previous_unspent_output(self):
        self.index.block(0)
        self.index.block(1)
        self.index.rollback(0)
        with self.index.connection() as db:
            self.assertIsNone(db.execute('SELECT spent_by FROM outputs WHERE txid=?', (TX0,)).fetchone()[0])
            self.assertEqual(db.execute('SELECT count(*) FROM txs').fetchone()[0], 1)
        self.index.block(1)
        self.assertEqual(self.index.tip()['height'], 1)

    def test_missing_prevout_is_atomic(self):
        self.index.block(0)
        self.node.bad = True
        with self.assertRaises(APIError):
            self.index.block(1)
        self.assertEqual(self.index.tip()['height'], 0)

    def test_wrong_parent_rejected(self):
        self.index.block(0)
        with self.assertRaises(APIError):
            self.index.block(0)

    def test_wrong_genesis_cannot_reuse_index(self):
        self.node.genesis = 'f' * 96
        with self.assertRaises(ValueError):
            Index(self.index.path, self.node)

    def test_exact_fee_enrichment_only_for_matching_block(self):
        self.index.block(0)
        self.index.block(1)
        result = dict(height=1, block_hash='1'*96, fee_atoms=None, transaction=dict(txid=TX1))
        self.assertEqual(self.index.enrich(result, True)['fee_atoms'], '1')
        result['block_hash'] = 'f'*96
        self.assertIsNone(self.index.enrich(result, True)['fee_atoms'])

    def test_connection_closes(self):
        with self.index.connection() as db:
            db.execute('SELECT 1')
        with self.assertRaises(Exception):
            db.execute('SELECT 1')

    def test_duplicate_prevout_rolls_back_all_spent_flags(self):
        self.index.block(0)
        original = self.node.get
        def duplicate(path, ttl=0):
            result = original(path, ttl)
            if '/inputs?' in path:
                result['items'] *= 2
            return result
        self.node.get = duplicate
        with self.assertRaises(APIError):
            self.index.block(1)
        with self.index.connection() as db:
            self.assertIsNone(db.execute('SELECT spent_by FROM outputs WHERE txid=?', (TX0,)).fetchone()[0])
        self.assertEqual(self.index.tip()['height'], 0)

    def test_input_values_only_from_matching_canonical_index(self):
        self.index.block(0)
        self.index.block(1)
        inputs = dict(items=[dict(previous_txid=TX0,output_index=0)])
        result = self.index.input_details(inputs, dict(height=1,block_hash='1'*96))
        self.assertEqual(result['items'][0]['previous_value_atoms'], '800000000')
        stale = self.index.input_details(inputs, dict(height=1,block_hash='f'*96))
        self.assertNotIn('previous_value_atoms', stale['items'][0])
        pending = self.index.input_details(inputs, dict(height=None), dict(height=1,tip_hash='1'*96))
        self.assertEqual(pending['items'][0]['previous_value_atoms'], '800000000')
        pending_stale = self.index.input_details(inputs, dict(height=None), dict(height=2,tip_hash='2'*96))
        self.assertNotIn('previous_value_atoms', pending_stale['items'][0])

    def test_analytics_empty_then_indexed(self):
        self.assertEqual(self.index.analytics()['height'], -1)
        self.index.block(0)
        self.index.block(1)
        analytics = self.index.analytics()
        self.assertEqual(len(analytics['recent_transactions']), 2)
        self.assertEqual(sum(analytics['profiles'].values()), 1)

    def test_materialized_holders_spend_and_rollback(self):
        original = self.node.get
        def addressed(path, ttl=0):
            result = original(path, ttl)
            if '/outputs?' in path:
                result['items'][0]['address_hint'] = 'recipient' if TX1 in path else 'miner'
            return result
        self.node.get = addressed
        self.index.block(0)
        self.assertEqual(self.index.holders(1,0)['items'][0]['address'],'miner')
        self.assertFalse(self.index.holders(1,0)['has_more'])
        self.index.block(1)
        holders=self.index.holders(25,0)['items']
        self.assertEqual([(r['address'],r['balance_atoms']) for r in holders],[('recipient','799999999')])
        self.index.rollback(0)
        self.assertEqual(self.index.holders(25,0)['items'][0]['balance_atoms'],'800000000')

    def test_balance_migration_and_rank_index(self):
        self.index.block(0)
        with self.index.connection() as db:
            db.execute("UPDATE outputs SET address='existing'")
            db.execute("DELETE FROM meta WHERE k='balances_schema'")
        migrated=Index(self.index.path,self.node)
        self.assertEqual(migrated.holders(25,0)['items'][0]['address'],'existing')
        with migrated.connection() as db:
            plan=db.execute('EXPLAIN QUERY PLAN SELECT address,value FROM balances WHERE value>0 ORDER BY value DESC,address LIMIT 25').fetchall()
            self.assertTrue(any('balances_rank' in row[3] for row in plan))

    def test_complete_small_block_avoids_per_transaction_requests(self):
        original = self.node.get
        calls = []
        def complete(path, ttl=0):
            calls.append(path)
            block = original(path, ttl)
            if path == '/block/height/0':
                tx = block['transactions'][0]
                tx['inputs'] = []
                tx['outputs'] = [{'index':0,'value_atoms':'800000000','address_hint':None}]
                tx['private_unused_blob'] = 'never store'
            return block
        self.node.get = complete
        self.index.block(0)
        self.assertEqual(calls, ['/block/height/0','/block/height/0/summary'])
        with self.index.connection() as db:
            payload = db.execute('SELECT payload FROM txs').fetchone()[0]
            self.assertNotIn('private_unused_blob', payload)
            self.assertNotIn('outputs', json.loads(payload))

    def test_oversized_block_uses_summary_and_pages(self):
        original=self.node.get
        calls=[]
        def large(path,ttl=0):
            calls.append(path)
            if path=='/block/height/0':raise APIError(413,'response_too_large')
            if path.startswith('/block/hash/'):
                return {'transactions':[{'txid':TX0,'is_coinbase':True}], 'has_more':False}
            return original(path,ttl)
        self.node.get=large
        self.index.block(0)
        self.assertEqual(self.index.tip()['height'],0)
        self.assertIn('/block/hash/'+GENESIS+'/transactions?offset=0&limit=100',calls)


class RouteTests(unittest.TestCase):
    def test_identical_upstream_reads_coalesce_and_release(self):
        node=Node('http://127.0.0.1:8080')
        calls=[]
        payload=json.dumps(dict(success=True,network_id='atho-mainnet',genesis_hash=GENESIS,data={'height':1})).encode()
        def load(*args,**kwargs):
            calls.append(1);time.sleep(.05);return io.BytesIO(payload)
        with patch('explorer_gateway.urlopen',side_effect=load):
            with ThreadPoolExecutor(max_workers=24) as pool:
                results=list(pool.map(lambda _:node.get('/status'),range(48)))
        self.assertEqual(len(calls),1)
        self.assertTrue(all(result=={'height':1} for result in results))
        self.assertFalse(node.inflight)

    def test_upstream_cache_has_byte_budget(self):
        node=Node('http://127.0.0.1:8080')
        payload=json.dumps(dict(success=True,network_id='atho-mainnet',genesis_hash=GENESIS,data={'text':'x'*400})).encode()
        with patch('explorer_gateway.MAX_CACHE_BYTES',len(payload)*2),patch('explorer_gateway.urlopen',side_effect=lambda *a,**k:io.BytesIO(payload)):
            for i in range(12):node.get('/block/height/'+str(i)+'/summary')
        self.assertEqual(len(node.cache),2)
        self.assertFalse(node.inflight)

    def test_concurrent_missing_reads_preserve_not_found(self):
        node=Node('http://127.0.0.1:8080')
        def missing(*args,**kwargs):
            time.sleep(.05)
            raise HTTPError('http://127.0.0.1',404,'missing',{},None)
        def read(_):
            try:node.get('/tx/'+TX0+'/summary')
            except APIError as error:return error.status,error.code
        with patch('explorer_gateway.urlopen',side_effect=missing):
            with ThreadPoolExecutor(max_workers=16) as pool:results=list(pool.map(read,range(16)))
        self.assertEqual(results,[(404,'not_found')]*16)
        self.assertFalse(node.cache)
        self.assertFalse(node.inflight)

    def test_oversized_upstream_rejected_and_not_cached(self):
        node=Node('http://127.0.0.1:8080')
        with patch('explorer_gateway.MAX_RESPONSE',128),patch('explorer_gateway.urlopen',return_value=io.BytesIO(b'x'*129)):
            with self.assertRaises(APIError) as caught:node.get('/status')
        self.assertEqual(caught.exception.code,'response_too_large')
        self.assertFalse(node.cache)
        self.assertFalse(node.inflight)

    def test_upstream_network_identity_checked(self):
        for network, genesis in [('atho-testnet',GENESIS), ('atho-mainnet','f'*96)]:
            payload = json.dumps(dict(success=True,network_id=network,genesis_hash=genesis,data={})).encode()
            with patch('explorer_gateway.urlopen', return_value=io.BytesIO(payload)):
                with self.assertRaises(APIError) as caught:
                    Node('http://127.0.0.1:8080').get('/status')
                self.assertEqual(caught.exception.code, 'incompatible_node_network')

    def test_upstream_failure_not_cached(self):
        node = Node('http://127.0.0.1:8080')
        payload = json.dumps(dict(success=False,network_id='atho-testnet',genesis_hash=GENESIS,data={})).encode()
        with patch('explorer_gateway.urlopen', return_value=io.BytesIO(payload)):
            with self.assertRaises(APIError):
                node.get('/status')
        self.assertEqual(len(node.cache), 0)

    def test_u64_precision_preserved(self):
        self.assertEqual(json_safe({'nonce': 18446744073709551615, 'ready':True, 'count':10}),
                         {'nonce':'18446744073709551615', 'ready':True, 'count':10})

    def test_public_reads(self):
        for path in ['/status', '/blocks/latest', '/tx/' + TX0 + '/proof', '/block/height/1/summary']:
            self.assertEqual(public_route(path, {}), path)

    def test_private_and_traversal_routes_rejected(self):
        for path in ['/wallet', '/wallet/send', '/rpc', '/mining/start', '/admin', '/status/../wallet', '//status', '/%2e%2e/rpc']:
            with self.assertRaises(APIError, msg=path):
                public_route(path, {})

    def test_page_bounds_and_duplicates(self):
        for query in [{'limit':['101']}, {'limit':['0']}, {'offset':['-1']}, {'offset':['1e9']}, {'limit':['2','3']}, {'password':['secret']}]:
            with self.assertRaises(APIError, msg=query):
                public_route('/mempool', query)
        with self.assertRaises(APIError):
            public_route('/blocks/latest', {'limit':['51']})

    def test_remote_upstream_disallowed(self):
        with self.assertRaises(ValueError):
            Node('https://example.org')


class HTTPTests(unittest.TestCase):
    def test_snapshot_byte_budget_and_failed_large_result(self):
        gateway=self.server.gateway
        with patch('explorer_gateway.MAX_CACHE_BYTES',1000):
            for i in range(20):gateway.cached(str(i),lambda:'x'*400)
            self.assertLessEqual(sum(entry[2] for entry in gateway.snapshots.values()),1000)
        with patch('explorer_gateway.MAX_RESPONSE',100):
            with self.assertRaises(APIError):gateway.cached('too-large',lambda:'x'*101)
        self.assertNotIn('too-large',gateway.snapshots)
        self.assertNotIn('too-large',gateway.inflight)
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        node = FakeNode()
        self.server = Server(('127.0.0.1', 0), Handler)
        self.server.gateway = Gateway(node, Index(Path(self.temp.name) / 'index.sqlite', node))
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = 'http://127.0.0.1:' + str(self.server.server_port)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        self.temp.cleanup()

    def test_network_ips_are_not_published(self):
        with urlopen(self.base + '/api/v1/network/peers') as response:
            value = json.load(response)
        self.assertEqual(value['genesis_hash'], GENESIS)
        self.assertNotIn('known_peer_addresses', value['data'])

    def test_history_routes_are_bounded_read_only(self):
        gateway=self.server.gateway
        for days in ('1','7','30'):
            self.assertLessEqual(len(gateway.get('/explorer/series',{'days':[days]})['points']),181)
        for path,query in [('/explorer/series',{'days':['365']}),('/explorer/series',{'days':['1','7']}),('/explorer/transactions',{'limit':['101']}),('/explorer/transactions',{'offset':['-1']}),('/explorer/transactions',{'since':['NaN']}),('/explorer/transactions',{'until':['999999999999']}),('/explorer/series',{'wallet':['secret']})]:
            with self.assertRaises(APIError):gateway.get(path,query)

    def test_write_methods_denied(self):
        for method in ['POST','PUT','PATCH','DELETE']:
            with self.assertRaises(HTTPError) as caught:
                urlopen(Request(self.base + '/api/v1/status', method=method))
            self.assertEqual(caught.exception.code, 405)

    def test_cors_only_trusted_site(self):
        for origin, allowed in [('https://atho.io', True), ('https://explorer.atho.io', True), ('https://webwallet.atho.io', True), ('https://explorer.atho.io.evil.invalid', False), ('https://evil.invalid', False)]:
            with urlopen(Request(self.base + '/api/v1/network/peers', headers={'Origin':origin})) as response:
                self.assertEqual(response.headers.get('Access-Control-Allow-Origin'), origin if allowed else None)

    def test_rate_limit_bounded(self):
        gateway = self.server.gateway
        for _ in range(30):
            gateway.rate('test')
        with self.assertRaises(APIError) as caught:
            gateway.rate('test')
        self.assertEqual(caught.exception.status, 429)

    def test_concurrent_snapshot_is_loaded_once(self):
        count=[0]
        def load():
            count[0]+=1
            time.sleep(.05)
            return {'complete':True}
        with ThreadPoolExecutor(max_workers=16) as pool:
            results=list(pool.map(lambda _:self.server.gateway.cached('shared',load),range(32)))
        self.assertEqual(count[0],1)
        self.assertTrue(all(item['complete'] for item in results))

    def test_failed_snapshot_can_retry(self):
        def fail():raise APIError(503,'fixture_failure')
        with self.assertRaises(APIError):self.server.gateway.cached('failed',fail)
        self.assertNotIn('failed',self.server.gateway.inflight)
        self.assertEqual(self.server.gateway.cached('failed',lambda:42),42)

    def test_mempool_sample_is_bounded_and_tip_consistent(self):
        calls=[]
        def pending(path, ttl=3):
            calls.append(path)
            offset=int(path.rsplit('offset=',1)[1]) if 'offset=' in path else 0
            return dict(transaction_count=1000,fingerprint='same',transactions=[dict(txid=f'{i:096x}',vsize_bytes=100) for i in range(offset,offset+100)])
        self.server.gateway.node.get=pending
        result=self.server.gateway.mempool()
        self.assertEqual(len(result['transactions']),500)
        self.assertEqual(result['page']['returned'],500)
        self.assertEqual(len(calls),5)
        def changing(path, ttl=3):
            result=pending(path,ttl)
            if 'offset=' in path:result['fingerprint']='changed'
            return result
        self.server.gateway.node.get=changing
        result=self.server.gateway.mempool()
        self.assertEqual(len(result['transactions']),100)


if __name__ == '__main__':
    unittest.main()
