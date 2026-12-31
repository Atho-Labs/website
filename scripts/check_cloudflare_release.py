#!/usr/bin/env python3
"""Non-spending HTTPS release, routing and public-bundle checks."""
import argparse
import hashlib
import json
import socket
from urllib.parse import urlsplit
from urllib.error import HTTPError
from urllib.request import Request, urlopen

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--base', required=True)
parser.add_argument('--resolve', help='Temporary test-only IP for this hostname; TLS hostname checks stay enabled')
args = parser.parse_args()
base = args.base.rstrip('/')
assert base.startswith('https://'), 'A verified HTTPS origin is required'
if args.resolve:
    original_resolve = socket.getaddrinfo
    hostname = urlsplit(base).hostname
    socket.getaddrinfo = lambda host, *a, **kw: original_resolve(
        args.resolve if host == hostname else host, *a, **kw)


def get(path):
    request = Request(base + path, headers={'User-Agent': 'AthoReleaseCheck/1.0'})
    try:
        with urlopen(request, timeout=30) as response:
            return response.status, response.headers, response.read(), response.url
    except HTTPError as response:
        return response.code, response.headers, response.read(), response.url


for path in ('/', '/docs', '/whitepaper', '/join', '/networks', '/roadmap',
             '/contact', '/simulator', '/explore/', '/webwallet/', '/webwallet/education/'):
    status, headers, _, _ = get(path)
    assert status == 200, (path, status)
    assert headers.get('X-Content-Type-Options') == 'nosniff', path
    assert headers.get('X-Frame-Options') == 'DENY', path
    assert headers.get('Referrer-Policy') == 'no-referrer', path
    assert 'max-age=' in headers.get('Strict-Transport-Security', ''), path
    if path.startswith('/webwallet/'):
        policy = headers.get('Content-Security-Policy', '')
        assert 'no-store' in headers.get('Cache-Control', ''), (path, headers.get('Cache-Control'))
        assert "default-src 'none'" in policy and "form-action 'none'" in policy, path
        if 'education' in path:
            assert "script-src 'none'" in policy and "connect-src 'none'" in policy, path
            assert 'camera=()' in headers.get('Permissions-Policy', ''), path
        else:
            assert "script-src 'self' 'wasm-unsafe-eval'" in policy, policy
            assert "connect-src 'self' https://74-208-219-116.sslip.io" in policy, policy
            assert 'camera=(self)' in headers.get('Permissions-Policy', ''), path

for path in ('/server/web_wallet_preview.py', '/webwallet/engine/src/lib.rs',
             '/.git/config', '/.env', '/scripts/build_cloudflare.py',
             '/wallet-api/testnet/v1/tip', '/missing-release-check'):
    assert get(path)[0] == 404, path

for path, expected in (('/docs.html?release=1', '/docs?release=1'),
                       ('/webwallet?network=testnet', '/webwallet/?network=testnet'),
                       ('/explore?network=testnet', 'https://explorer.atho.io/?network=testnet')):
    status, _, _, final = get(path)
    assert status == 200 and final == (expected if expected.startswith('https://') else base + expected), (path, final, status)

status, _, body, _ = get('/webwallet/build-manifest.json')
assert status == 200
manifest = json.loads(body)
assert manifest['hosting'] == 'cloudflare-pages'
for name, expected in manifest['sha256'].items():
    assert name.startswith('webwallet/') and '..' not in name.split('/'), name
    status, headers, data, final = get('/' + name)
    actual = hashlib.sha256(data).hexdigest()
    assert status == 200 and actual == expected, (name, status, final, expected, actual)
    if name.endswith('.wasm'):
        assert headers.get_content_type() == 'application/wasm', name
    if name.endswith('.mjs'):
        assert headers.get_content_type() in ('application/javascript', 'text/javascript'), name
print('PASS: HTTPS, public routes, security policies, real 404s, redirects/query strings, MIME types and all public wallet hashes.')
print('Website revision: ' + manifest['website_commit'])
