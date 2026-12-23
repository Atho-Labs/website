#!/usr/bin/env python3
"""Deterministic local network regressions. No funded wallets or real sends."""
import functools
import http.client
import http.server
import importlib.util
import json
from pathlib import Path
import threading
import unittest
import time

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('wallet_gateway',ROOT/'server/web_wallet_preview.py')
gateway=importlib.util.module_from_spec(spec)
spec.loader.exec_module(gateway)


class Fixture(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    calls=0
    sockets=0
    mode='healthy'
    def setup(self):
        super().setup();type(self).sockets+=1
    def log_message(self,*_):pass
    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length',0)))
        self.do_GET()
    def do_GET(self):
        type(self).calls+=1
        if self.mode=='drop':
            self.close_connection=True;self.connection.close();return
        status=503 if self.mode=='busy' else 200
        value={'success':True,'network_id':'atho-testnet','genesis_hash':gateway.GENESIS['testnet'],
               'data':{'height':10,'chain_synced':True}}
        if self.mode=='wrong':value['genesis_hash']='00'*48
        if self.mode=='unsynced':value['data']['chain_synced']=False
        if self.mode=='busy':value={'success':False,'error':{'code':'gateway_busy'}}
        if self.mode=='missing':status=404;value={'success':False,'error':'not_found'}
        raw=json.dumps(value).encode()
        if self.mode=='duplicate':raw=b'{"success":true,"success":false}'
        if self.mode=='nonfinite':raw=b'{"success":true,"data":{"height":NaN}}'
        self.send_response(status);self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)


class Tests(unittest.TestCase):
    def setUp(self):self.servers=[]
    def tearDown(self):
        for server in reversed(self.servers):server.shutdown();server.server_close()
    def upstream(self,mode):
        handler=type('IsolatedFixture',(Fixture,),{'mode':mode,'calls':0,'sockets':0})
        server=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler)
        server.daemon_threads=True
        self.servers.append(server);threading.Thread(target=server.serve_forever,daemon=True).start()
        return f'http://127.0.0.1:{server.server_port}',handler
    def preview(self,endpoints):
        server=gateway.Server(('127.0.0.1',0),functools.partial(gateway.Handler,directory=str(ROOT)),{'testnet':endpoints,'mainnet':None})
        self.servers.append(server);threading.Thread(target=server.serve_forever,daemon=True).start();return server
    def request(self,server,route='/status',post=False):
        c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
        headers={'Content-Type':'application/json','Origin':f'http://127.0.0.1:{server.server_port}'}
        c.request('POST' if post else 'GET','/wallet-api/testnet/v1'+route,
                  body='{"raw_tx_hex":"00"}' if post else None,headers=headers)
        r=c.getresponse();status=r.status;raw=r.read();c.close();return status,json.loads(raw)
    def test_wrong_network_fails_over_and_cools_down(self):
        bad,b=self.upstream('wrong');good,g=self.upstream('healthy');server=self.preview([bad,good])
        self.assertEqual(self.request(server)[0],200)
        self.assertEqual(self.request(server)[0],200)
        self.assertEqual(b.calls,1);self.assertEqual(g.calls,2)
    def test_native_string_not_found_is_preserved_for_new_sends(self):
        upstream,_=self.upstream('missing');server=self.preview([upstream])
        status,value=self.request(server,'/tx/'+'0'*96+'/status')
        self.assertEqual(status,404);self.assertEqual(value['error']['code'],'not_found')
    def test_duplicate_json_fields_are_rejected_before_relay(self):
        upstream,handler=self.upstream('healthy');server=self.preview([upstream])
        c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
        c.request('POST','/wallet-api/testnet/v1/tx/broadcast',body='{"raw_tx_hex":"00","raw_tx_hex":"11"}',headers={'Content-Type':'application/json','Origin':f'http://127.0.0.1:{server.server_port}'})
        response=c.getresponse();self.assertEqual(response.status,400);response.read();c.close()
        self.assertEqual(handler.calls,0)
    def test_malformed_upstream_json_fails_over_on_reads(self):
        for mode in ('duplicate','nonfinite'):
            bad,b=self.upstream(mode);good,g=self.upstream('healthy');server=self.preview([bad,good])
            self.assertEqual(self.request(server)[0],200)
            self.assertEqual(b.calls,1);self.assertEqual(g.calls,1)
    def test_busy_endpoint_fails_over(self):
        bad,b=self.upstream('busy');good,g=self.upstream('healthy');server=self.preview([bad,good])
        self.assertEqual(self.request(server)[0],200)
        self.assertEqual(b.calls,1);self.assertEqual(g.calls,1)
    def test_unsynced_endpoint_is_not_treated_as_healthy(self):
        bad,b=self.upstream('unsynced');good,g=self.upstream('healthy');server=self.preview([bad,good])
        status,value=self.request(server)
        self.assertEqual(status,200);self.assertTrue(value['data']['chain_synced'])
        self.assertEqual(b.calls,1);self.assertEqual(g.calls,1)
    def test_healthy_tcp_connection_is_reused(self):
        good,g=self.upstream('healthy');server=self.preview([good])
        for _ in range(3):self.assertEqual(self.request(server)[0],200)
        self.assertEqual(g.sockets,1)
    def test_expensive_transaction_lane_does_not_block_reads(self):
        good,g=self.upstream('healthy');server=self.preview([good])
        self.assertTrue(server.relay_slots.acquire(blocking=False))
        try:
            self.assertEqual(self.request(server)[0],200)
            status,value=self.request(server,'/tx/test-accept',True)
            self.assertEqual(status,503);self.assertEqual(value['error']['code'],'gateway_busy')
            self.assertEqual(self.request(server)[0],200)
            self.assertEqual(g.calls,2)
        finally:server.relay_slots.release()
        self.assertEqual(self.request(server,'/tx/test-accept',True)[0],200)
    def test_stale_idle_read_recovers_on_fresh_connection(self):
        good,g=self.upstream('healthy');pool=gateway.UpstreamPool()
        class DeadIdle:
            sock=None
            def request(self,*args,**kwargs):raise http.client.RemoteDisconnected('fixture idle socket closed')
            def close(self):pass
        pool.idle[good]=[(time.monotonic(),DeadIdle())]
        try:
            status,_=pool.request(good,'/status',None,2,4096)
            self.assertEqual(status,200);self.assertEqual(g.calls,1)
        finally:pool.close()
    def test_stale_idle_broadcast_is_never_replayed(self):
        good,g=self.upstream('healthy');pool=gateway.UpstreamPool()
        class DeadIdle:
            sock=None
            def request(self,*args,**kwargs):raise http.client.RemoteDisconnected('fixture ambiguous write')
            def close(self):pass
        pool.idle[good]=[(time.monotonic(),DeadIdle())]
        try:
            with self.assertRaises(http.client.RemoteDisconnected):pool.request(good,'/tx/broadcast',b'{}',2,4096)
            self.assertEqual(g.calls,0)
        finally:pool.close()
    def test_ambiguous_broadcast_is_not_automatically_repeated(self):
        bad,b=self.upstream('drop');good,g=self.upstream('healthy');server=self.preview([bad,good])
        status,value=self.request(server,'/tx/broadcast',True)
        self.assertEqual(status,503);self.assertEqual(value['error']['code'],'broadcast_outcome_unknown')
        self.assertEqual(b.calls,1);self.assertEqual(g.calls,0)
    def test_failure_circuit_prevents_outage_storm(self):
        bad,b=self.upstream('drop');server=self.preview([bad])
        for _ in range(3):self.assertEqual(self.request(server)[0],503)
        self.assertEqual(b.calls,1)
    def test_endpoint_configuration_is_not_an_open_proxy(self):
        for url in ['http://attacker.example','http://169.254.169.254','https://testnet-node1.atho.io@attacker.example','https://testnet-node1.atho.io/path','https://testnet-node1.atho.io?password=x']:
            with self.assertRaises(ValueError):gateway.validate_endpoint(url)


if __name__=='__main__':unittest.main()
