#!/usr/bin/env python3
"""Exercise only the local preview gateway with an isolated mock upstream."""
import functools
import http.client
import http.server
import importlib.util
import json
from pathlib import Path
import threading
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('wallet_preview', ROOT / 'server/web_wallet_preview.py')
gateway = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gateway)


class Upstream(http.server.BaseHTTPRequestHandler):
    identity = gateway.GENESIS['testnet']
    calls = 0
    def log_message(self, *_): pass
    def do_GET(self):
        type(self).calls += 1
        value = {'success': True, 'network_id': 'atho-testnet', 'genesis_hash': self.identity,
                 'data': {'height': 100, 'chain_synced': True, 'private_path': 'not-public'}}
        raw = json.dumps(value).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class GatewayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.upstream = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Upstream)
        threading.Thread(target=cls.upstream.serve_forever, daemon=True).start()
        cls.server = gateway.Server(('127.0.0.1', 0), functools.partial(gateway.Handler, directory=str(ROOT)),
                                    {'testnet': f'http://127.0.0.1:{cls.upstream.server_port}', 'mainnet': None})
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown(); cls.server.server_close()
        cls.upstream.shutdown(); cls.upstream.server_close()

    def request(self, path, method='GET', payload=None, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        connection.request(method, path, body=payload, headers=headers or {})
        response = connection.getresponse()
        status, headers, raw = response.status, dict(response.getheaders()), response.read()
        connection.close()
        return status, headers, raw

    def test_static_headers_and_source_exclusion(self):
        status, headers, _ = self.request('/webwallet/')
        self.assertEqual(status, 200)
        self.assertIn("frame-ancestors 'none'", headers['Content-Security-Policy'])
        self.assertEqual(headers['Referrer-Policy'], 'no-referrer')
        for route in ('/.git/config', '/webwallet/engine/Cargo.toml', '/server/web_wallet_preview.py', '/%73erver/web_wallet_preview.py', '/webwallet/../server/web_wallet_preview.py'):
            self.assertEqual(self.request(route)[0], 404)

    def test_no_admin_routes_no_wrong_host_no_mainnet_fallback(self):
        self.assertEqual(self.request('/wallet-api/mainnet/v1/status')[0], 503)
        self.assertEqual(self.request('/wallet-api/testnet/v1/admin/stop')[0], 405)
        self.assertEqual(self.request('/wallet-api/testnet/v1/status', headers={'Host': 'attacker.example'})[0], 403)
        self.assertEqual(self.request('/wallet-api/testnet/v1/headers?from=0&count=513')[0], 400)
        self.assertEqual(self.request('/wallet-api/testnet/v1/headers?count=1&count=2')[0], 400)

    def test_json_post_requires_same_origin_and_exact_schema(self):
        route = '/wallet-api/testnet/v1/tx/broadcast'
        self.assertEqual(self.request(route, 'POST', '{}', {'Content-Type': 'application/json'})[0], 403)
        headers = {'Content-Type': 'application/json', 'Origin': f'http://127.0.0.1:{self.server.server_port}'}
        for value in ({'raw_tx_hex': '00', 'password': 'never-forward'}, {'raw_tx_hex': 'odd'}, {'raw_tx_hex': '00'*60001}, []):
            self.assertIn(self.request(route, 'POST', json.dumps(value), headers)[0], (400, 413))
        self.assertEqual(self.request('/wallet-api/testnet/v1/mining/start', 'POST', '{}', headers)[0], 405)

    def test_identity_and_filtered_status(self):
        status, _, raw = self.request('/wallet-api/testnet/v1/status')
        self.assertEqual(status, 200)
        self.assertNotIn('private_path', json.loads(raw)['data'])
        try:
            Upstream.identity = '00'*48
            self.assertEqual(self.request('/wallet-api/testnet/v1/status')[0], 502)
        finally:
            Upstream.identity = gateway.GENESIS['testnet']


if __name__ == '__main__': unittest.main()
