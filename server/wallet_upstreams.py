"""Fixed operator-configured wallet endpoints; no browser-controlled hosts.

Healthy connections are reused exclusively, never shared between requests.
Failures cool an endpoint down; application rejections are not transport errors.
"""
import http.client
import threading
import time
from urllib.parse import urlsplit

TESTNET_BOOTSTRAPS = ()  # Public testnet is offline; private peers are explicit.


def validate_endpoint(url):
    parsed = urlsplit(url)
    if parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ('', '/'):
        raise ValueError('Endpoint must be an origin without credentials or a path')
    if parsed.scheme == 'http' and parsed.hostname == '127.0.0.1' and parsed.port:
        return url.rstrip('/')
    raise ValueError('Only explicit loopback node listeners are allowed')


class UpstreamPool:
    def __init__(self):
        self.lock = threading.Lock()
        self.health = {}
        self.idle = {}
        self.preferred = {}

    def order(self, network, endpoints):
        now = time.monotonic()
        with self.lock:
            preferred = self.preferred.get(network)
            ready = [u for u in endpoints if self.health.get(u, (0, 0))[1] <= now]
            # Do not storm every unavailable endpoint during an outage.
            if not ready:
                return []
            return sorted(ready, key=lambda u: (u != preferred, endpoints.index(u)))

    def failed(self, endpoint):
        with self.lock:
            failures = min(4, self.health.get(endpoint, (0, 0))[0] + 1)
            self.health[endpoint] = (failures, time.monotonic() + min(60, 5 * 2**failures))
            for _, connection in self.idle.pop(endpoint, []):
                connection.close()

    def healthy(self, network, endpoint):
        with self.lock:
            self.health[endpoint] = (0, 0)
            self.preferred[network] = endpoint

    def request(self, endpoint, route, payload, timeout, max_reply, allow_idle_retry=True):
        started = time.monotonic()
        parsed = urlsplit(endpoint)
        connection = None
        with self.lock:
            idle = self.idle.pop(endpoint, [])
            for used, candidate in idle:
                if connection is None and time.monotonic() - used < 25:
                    connection = candidate
                else:
                    candidate.close()
        reused = connection is not None
        if connection is None:
            cls = http.client.HTTPSConnection if parsed.scheme == 'https' else http.client.HTTPConnection
            connection = cls(parsed.hostname, parsed.port, timeout=timeout)
        connection.timeout = timeout
        if connection.sock:
            connection.sock.settimeout(timeout)
        reusable = False
        try:
            connection.request('POST' if payload is not None else 'GET', '/api/v1' + route,
                               body=payload, headers={'Content-Type':'application/json','Accept':'application/json'})
            response = connection.getresponse()
            raw = response.read(max_reply + 1)
            if len(raw) > max_reply:
                raise ValueError('response_too_large')
            status = response.status
            reusable = not response.will_close and connection.sock is not None
            return status, raw
        except (OSError, http.client.HTTPException):
            # An upstream may close a previously healthy idle socket. Recover a
            # safe read on a new socket once instead of cooling down the whole
            # endpoint. Never replay a possibly accepted broadcast.
            remaining = timeout - (time.monotonic() - started)
            if reused and allow_idle_retry and route != '/tx/broadcast' and remaining > 0:
                connection.close()
                return self.request(endpoint, route, payload, remaining, max_reply, False)
            raise
        finally:
            if reusable:
                with self.lock:
                    idle = self.idle.setdefault(endpoint, [])
                    if len(idle) < 2:
                        idle.append((time.monotonic(), connection))
                    else:
                        connection.close()
            else:
                connection.close()

    def close(self):
        with self.lock:
            for idle in self.idle.values():
                for _, connection in idle:
                    connection.close()
            self.idle.clear()
