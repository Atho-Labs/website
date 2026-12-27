"""Country-only, IP-deduplicated snapshot of one validating node's live peers.

Lookups are entirely local. Raw IPs never leave this module or reach the index.
The DB-IP Lite SQLite database contains provider ranges, not peer history.
"""
from collections import Counter
import hashlib
import hmac
import ipaddress
import json
from pathlib import Path
import sqlite3
import time
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

DEFAULT_DB = Path('/var/lib/atho-explorer/geo-country.sqlite')


def public_ip(address):
    if not isinstance(address, str) or len(address) > 128:
        return None
    try:
        if address.startswith('['):
            host, port = address[1:].split(']:')
        else:
            host, port = address.rsplit(':', 1)
        if not port.isdecimal() or not 1 <= int(port) <= 65535 or '%' in host:
            return None
        ip = ipaddress.ip_address(host)
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
            ip = ip.ipv4_mapped
        return ip if ip.is_global and not ip.is_multicast and not ip.is_reserved else None
    except (ValueError, TypeError):
        return None


def snapshot(node, database=DEFAULT_DB, secret=None):
    # Node.get enforces the mainnet genesis identity. An unavailable observer is
    # an error, never a fabricated empty network or a stale "live" snapshot.
    summary = node.get('/peers/summary', 3)
    rows = summary.get('peers')
    if not isinstance(rows, list) or len(rows) > 4096:
        raise ValueError('Invalid peer snapshot')
    addresses = set()
    ready = excluded = 0
    for peer in rows:
        if not isinstance(peer, dict) or peer.get('handshake_ready') is not True:
            continue
        ready += 1
        address = public_ip(peer.get('remote_addr'))
        if address is None:
            excluded += 1
        else:
            addresses.add(address)
    countries, edition, locations = Counter(), None, {}
    unknown = 0
    try:
        with sqlite3.connect(Path(database).resolve().as_uri() + '?mode=ro', uri=True, timeout=1) as db:
            edition = db.execute('SELECT edition FROM metadata LIMIT 1').fetchone()[0]
            for ip in addresses:
                key = ip.version.to_bytes(1, 'big') + ip.packed
                row = db.execute('SELECT end,country FROM ranges WHERE start<=? ORDER BY start DESC LIMIT 1', (key,)).fetchone()
                code = row[1] if row and key <= row[0] and row[1] not in ('ZZ', 'XX') else None
                if code and len(code) == 2 and code.isascii() and code.isalpha() and code.isupper():
                    countries[code] += 1
                    locations[ip] = code
                else:
                    unknown += 1
    except (sqlite3.Error, OSError, TypeError, IndexError):
        countries.clear()
        unknown, edition = len(addresses), None
    result = {'observed_at': int(time.time()), 'scope': 'single_observer',
            'unique_public_ips': len(addresses), 'ready_connections': ready,
            'excluded_connections': excluded, 'unknown_ips': unknown,
            'countries': [{'code': code, 'count': count} for code, count in sorted(countries.items())],
            'database_edition': edition, 'geolocation_available': edition is not None,
            'refresh_seconds': 60}
    if secret:
        epoch = int(time.time()) // 86400
        # Rotating, keyed identifiers are ONLY shared over authenticated HTTPS
        # between configured observers. Neither IPs nor these tokens are public.
        result['epoch'] = epoch
        result['identities'] = [{'token': hmac.new(secret.encode(), f'{epoch}:{ip}'.encode(), hashlib.sha256).hexdigest(),
                                 'country': locations.get(ip) if edition else None} for ip in addresses]
    return result


def load_observers(path=Path('/var/lib/atho-explorer/map-observers.json')):
    if not path.exists():
        return None
    value = json.loads(path.read_text())
    if not isinstance(value.get('key'), str) or len(value['key']) < 64:
        raise ValueError('Invalid map observer credential')
    origins = value.get('origins')
    if not isinstance(origins, list) or len(origins) > 3 or len(set(origins)) != len(origins):
        raise ValueError('Invalid observer count')
    for origin in origins:
        url = urlsplit(origin)
        if url.scheme != 'https' or not url.hostname or url.username or url.password or url.port not in (None,443) or url.path or url.query or url.fragment:
            raise ValueError('Observer must be an HTTPS origin')
    return value


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def read_observer(origin, key, genesis):
    request = Request(origin+'/api/v1/explorer/node-map-share', headers={'X-Atho-Map-Key': key, 'Accept':'application/json'})
    with build_opener(NoRedirect).open(request, timeout=3) as response:
        raw = response.read(512*1024+1)
    if len(raw)>512*1024:
        raise ValueError('Observer response too large')
    result = json.loads(raw)
    if result.get('success') is not True or result.get('genesis_hash')!=genesis or result.get('network_id')!='atho-mainnet':
        raise ValueError('Observer identity mismatch')
    return result['data']


def combine(samples, expected, now=None):
    now = int(time.time()) if now is None else now
    peers, times, editions = {}, [], []
    ready = excluded = 0
    for sample in samples:
        try:
            stamp = sample['observed_at']
            identities = sample['identities']
            if sample['epoch']!=now//86400 or not isinstance(stamp,int) or not now-120<=stamp<=now+30 or not isinstance(identities,list) or len(identities)>4096:
                continue
            sample_ready, sample_excluded = sample.get('ready_connections',0), sample.get('excluded_connections',0)
            edition = sample.get('database_edition')
            if not isinstance(sample_ready,int) or not 0<=sample_ready<=4096 or not isinstance(sample_excluded,int) or not 0<=sample_excluded<=4096:
                continue
            if edition is not None and (not isinstance(edition,str) or len(edition)!=7 or not edition[:4].isdigit() or edition[4]!='-' or not edition[5:].isdigit() or not 1<=int(edition[5:])<=12):
                continue
            pending = {}
            for peer in identities:
                token, code = peer['token'], peer['country']
                if not isinstance(token,str) or len(token)!=64 or any(c not in '0123456789abcdef' for c in token):
                    raise ValueError('Invalid token')
                if code is not None and (not isinstance(code,str) or len(code)!=2 or not code.isascii() or not code.isupper() or not code.isalpha()):
                    raise ValueError('Invalid country')
                if token in pending:
                    raise ValueError('Duplicate observer identity')
                pending[token] = code
            for token, code in pending.items():
                # Disagreement between databases is unlocated, not a guessed pin.
                peers[token] = code if token not in peers else peers[token] if peers[token]==code else None
            times.append(stamp)
            if edition:
                editions.append(edition)
            ready += sample_ready
            excluded += sample_excluded
        except (KeyError, TypeError, ValueError):
            continue
    if not times:
        raise ValueError('No fresh observers')
    counts = Counter(code for code in peers.values() if code)
    return {'scope':'observer_union', 'observed_at':min(times), 'unique_public_ips':len(peers),
            'countries':[{'code':code,'count':count} for code,count in sorted(counts.items())],
            'unknown_ips':sum(code is None for code in peers.values()), 'ready_connections':ready,
            'excluded_connections':excluded, 'database_edition':min(editions) if editions else None,
            'geolocation_available':bool(editions), 'refresh_seconds':60,
            'observers_available':len(times), 'observers_expected':expected}
