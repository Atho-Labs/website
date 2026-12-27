"""No real peers, wallet files, credentials or network calls in these tests."""
import ipaddress
import json
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import Future
from unittest.mock import Mock, patch

from urllib.error import HTTPError
from urllib.request import Request, urlopen
from explorer_gateway import APIError, Gateway, Handler, Server, GENESIS
from node_geography import public_ip, snapshot, combine, load_observers


class GeographyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.db = Path(self.temporary.name)/'countries.sqlite'
        with sqlite3.connect(self.db) as db:
            db.executescript('CREATE TABLE ranges(start BLOB PRIMARY KEY,end BLOB,country TEXT);CREATE TABLE metadata(edition TEXT);INSERT INTO metadata VALUES("2026-12");')
            for first,last,code in [('8.8.8.0','8.8.8.255','US'),('1.1.1.0','1.1.1.255','AU'),('2606:4700::','2606:4700:ffff:ffff:ffff:ffff:ffff:ffff','US')]:
                a,b=ipaddress.ip_address(first),ipaddress.ip_address(last)
                db.execute('INSERT INTO ranges VALUES(?,?,?)',(bytes([a.version])+a.packed,bytes([b.version])+b.packed,code))

    def tearDown(self):
        self.temporary.cleanup()

    def node(self, addresses):
        return Mock(get=Mock(return_value={'peers':[{'remote_addr':a,'handshake_ready':True} for a in addresses]}))

    def test_public_address_validation(self):
        self.assertEqual(str(public_ip('8.8.8.8:56000')),'8.8.8.8')
        self.assertEqual(str(public_ip('[::ffff:8.8.8.8]:123')),'8.8.8.8')
        self.assertIsNotNone(public_ip('[2606:4700::1111]:56000'))
        for invalid in ['127.0.0.1:1','10.2.3.4:3','100.64.0.1:2','192.0.2.1:56000','224.0.0.1:20','0.0.0.0:1','[::1]:1','[fe80::1%eth0]:5','[fc00::1]:1','example.com:56000','8.8.8.8:0','8.8.8.8:65536','8.8.8.8',None]:
            self.assertIsNone(public_ip(invalid),invalid)

    def test_ready_only_ip_dedup_ipv4_mapped_ipv6_and_unknown(self):
        node=self.node(['8.8.8.8:1','8.8.8.8:2','[::ffff:8.8.8.8]:3','1.1.1.1:56000','[2606:4700::1111]:56000','9.9.9.9:2','127.0.0.1:2'])
        node.get.return_value['peers'] += [{'remote_addr':'8.8.4.4:1','handshake_ready':False}]
        result=snapshot(node,self.db)
        self.assertEqual(result['unique_public_ips'],4)
        self.assertEqual([{k:r[k] for k in ('code','count')} for r in result['countries']],[{'code':'AU','count':1},{'code':'US','count':2}])
        self.assertEqual(result['countries'][1]['connections'],4)
        self.assertEqual(result['ipv4_peers'],3)
        self.assertEqual(result['ipv6_peers'],1)
        self.assertEqual(result['unknown_ips'],1)
        self.assertEqual(result['excluded_connections'],1)
        self.assertNotIn('8.8.8.8',json.dumps(result))
        self.assertNotIn('identities',result)

    def test_missing_database_retains_unknown_total_without_creating_file(self):
        missing=self.db.parent/'missing.sqlite'
        result=snapshot(self.node(['8.8.8.8:1']),missing)
        self.assertFalse(result['geolocation_available'])
        self.assertEqual(result['unknown_ips'],1)
        self.assertFalse(missing.exists())

    def test_unavailable_observer_is_not_empty_network(self):
        with self.assertRaises(APIError):
            snapshot(Mock(get=Mock(side_effect=APIError(503,'node_unavailable'))),self.db)

    def test_tokens_are_keyed_rotate_and_are_never_in_public_union(self):
        node=self.node(['8.8.8.8:1'])
        with patch('node_geography.time.time',return_value=864000):
            a=snapshot(node,self.db,'a'*64)
            b=snapshot(node,self.db,'b'*64)
            c=snapshot(self.node(['8.8.8.8:3','1.1.1.1:2']),self.db,'a'*64)
        with patch('node_geography.time.time',return_value=950400):
            later=snapshot(node,self.db,'a'*64)
        self.assertNotEqual(a['identities'][0]['token'],b['identities'][0]['token'])
        self.assertNotEqual(a['identities'][0]['token'],later['identities'][0]['token'])
        result=combine([a,c],4,now=864010)
        self.assertEqual(result['unique_public_ips'],2)
        self.assertEqual(result['observers_available'],2)
        self.assertEqual(result['observers_expected'],4)
        self.assertNotIn('token',json.dumps(result))
        self.assertNotIn('8.8.8.8',json.dumps(result))

    def sample(self, **changes):
        return dict(observed_at=864000,epoch=10,identities=[{'token':'a'*64,'country':'US'}],database_edition='2026-12',**changes)

    def test_bad_stale_future_previous_epoch_samples_not_counted(self):
        a=self.sample()
        for field,value in [('epoch',9),('observed_at',860000),('observed_at',865000),('identities',[{'token':'8.8.8.8','country':'US'}]),('database_edition',{})]:
            bad={**a,field:value}
            result=combine([a,bad],2,now=864010)
            self.assertEqual(result['observers_available'],1,(field,value))
        with self.assertRaises(ValueError):combine([],4,now=864010)

    def test_conflicting_country_becomes_unknown_not_fake_precision(self):
        result=combine([self.sample(),{**self.sample(),'identities':[{'token':'a'*64,'country':'DE'}]}],2,now=864010)
        self.assertEqual(result['countries'],[])
        self.assertEqual(result['unknown_ips'],1)

    def test_enriched_details_deduplicate_peers_but_not_connections(self):
        node=self.node(['8.8.8.8:1','8.8.8.8:2','1.1.1.1:3'])
        node.get.return_value['peers'][0]['direction']='Inbound'
        node.get.return_value['peers'][1]['direction']='Outbound'
        with patch('node_geography.time.time',return_value=864000):
            a=snapshot(node,self.db,'a'*64)
            b=snapshot(self.node(['8.8.8.8:3','[2606:4700::1111]:4']),self.db,'a'*64)
        result=combine([a,b],2,now=864010)
        self.assertTrue(result['details_complete'])
        self.assertEqual(result['unique_public_ips'],3)
        self.assertEqual(result['ready_connections'],5)
        self.assertEqual(result['ipv4_peers'],2)
        self.assertEqual(result['ipv6_peers'],1)
        self.assertEqual(result['inbound_connections'],1)
        self.assertEqual(result['outbound_connections'],1)
        us=next(c for c in result['countries'] if c['code']=='US')
        self.assertEqual((us['count'],us['connections'],us['observers']),(2,4,2))

    def test_old_share_still_counts_peers_without_fabricating_details(self):
        result=combine([self.sample()],1,now=864010)
        self.assertFalse(result['details_complete'])
        self.assertIsNone(result['ipv4_peers'])
        self.assertIsNone(result['countries'][0]['connections'])
        self.assertEqual(result['countries'][0]['observers'],1)

    def test_inconsistent_extended_details_are_discarded(self):
        with patch('node_geography.time.time',return_value=864000):
            a=snapshot(self.node(['8.8.8.8:1']),self.db,'a'*64)
        for field,bad in [('inbound_connections',999),('excluded_connections',2)]:
            result=combine([a,{**a,field:bad}],2,now=864010)
            self.assertEqual(result['observers_available'],1)
        bad={**a,'identities':[{**a['identities'][0],'connections':5}]}
        result=combine([a,bad],2,now=864010)
        self.assertEqual(result['observers_available'],1)

    def test_observer_config_validation(self):
        path=self.db.parent/'config.json'
        self.assertIsNone(load_observers(path))
        for value in [{'key':'short','origins':[]},{'key':'a'*64,'origins':['http://example.com']},{'key':'a'*64,'origins':['https://example.com/path']},{'key':'a'*64,'origins':['https://u:p@example.com']}]:
            path.write_text(json.dumps(value))
            with self.assertRaises(ValueError):load_observers(path)
        path.write_text(json.dumps({'key':'a'*64,'origins':['https://example.com']}))
        self.assertEqual(len(load_observers(path)['origins']),1)

    def test_public_route_rejects_parameters_and_does_not_expose_share(self):
        gateway=Gateway(Mock(),Mock())
        try:
            with self.assertRaises(APIError):gateway.get('/explorer/node-map',{'ip':['8.8.8.8']})
            with self.assertRaises(APIError):gateway.get('/explorer/node-map-share',{})
        finally:gateway.dashboard_workers.shutdown();gateway.map_workers.shutdown()

    def test_server_cache_expires_before_browser_minute_check(self):
        gateway=Gateway(Mock(),Mock());gateway.cached=Mock(return_value={})
        try:
            gateway.get('/explorer/node-map',{})
            self.assertEqual(gateway.cached.call_args.args[2],55)
            gateway.map_observers={'key':'a'*64,'origins':[]}
            gateway.map_share()
            self.assertEqual(gateway.cached.call_args.args[2],50)
        finally:gateway.dashboard_workers.shutdown();gateway.map_workers.shutdown()

    def test_shared_deadline_and_separate_worker_pool(self):
        gateway=Gateway(Mock(genesis=GENESIS),Mock())
        gateway.map_workers.shutdown()
        local=Future();local.set_result(self.sample())
        late=Future()
        gateway.map_workers=Mock(submit=Mock(side_effect=[local,late]))
        gateway.map_observers={'key':'a'*64,'origins':['https://example.com']}
        try:
            with patch('explorer_gateway.wait',return_value=({local},{late})) as wait:
                with patch('node_geography.time.time',return_value=864010):result=gateway.node_map()
                self.assertEqual(wait.call_args.kwargs['timeout'],3.5)
            self.assertTrue(late.cancelled())
            self.assertEqual(result['observers_available'],1)
            self.assertEqual(result['observers_expected'],2)
        finally:gateway.dashboard_workers.shutdown()

    def test_http_share_requires_authentication_and_never_caches(self):
        node=self.node(['8.8.8.8:1']);node.genesis=GENESIS
        gateway=Gateway(node,Mock())
        gateway.map_observers={'key':'a'*64,'origins':[]}
        gateway.map_share=lambda:snapshot(node,self.db,'a'*64)
        server=Server(('127.0.0.1',0),Handler);server.gateway=gateway
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url=f'http://127.0.0.1:{server.server_port}/api/v1/explorer/node-map-share'
        try:
            for headers in ({},{'X-Atho-Map-Key':'wrong'}):
                with self.assertRaises(HTTPError) as error:urlopen(Request(url,headers=headers))
                self.assertEqual(error.exception.code,404)
            with urlopen(Request(url,headers={'X-Atho-Map-Key':'a'*64})) as response:
                self.assertEqual(response.headers['Cache-Control'],'no-store')
                raw=response.read();data=json.loads(raw)
                self.assertIn('identities',data['data'])
                self.assertNotIn(b'8.8.8.8',raw)
            with urlopen(url.removesuffix('-share')) as response:
                data=json.load(response)['data']
                self.assertEqual(data['unique_public_ips'],1)
                self.assertNotIn('identities',data)
                self.assertEqual(data['scope'],'observer_union')
        finally:
            server.shutdown();server.server_close();thread.join();gateway.dashboard_workers.shutdown();gateway.map_workers.shutdown()


if __name__=='__main__':unittest.main()
