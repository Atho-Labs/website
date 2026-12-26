#!/usr/bin/env python3
"""Local-only wallet preview and narrow public-data/signed-relay gateway.

No RPC access, secret storage, server signing, arbitrary upstreams or admin routes.
Deploy the static wallet only after configuring the equivalent HTTPS controls.
"""
from __future__ import annotations
import argparse
from collections import defaultdict, deque
import functools
import http.server
import http.client
import json
from pathlib import Path
import re
import socketserver
import sys
import threading
import time
from urllib.parse import parse_qs, urlsplit, urlencode, unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runweb import CleanURLHandler
from server.wallet_upstreams import UpstreamPool, TESTNET_BOOTSTRAPS, validate_endpoint

HASH = r"[0-9a-f]{96}"
GENESIS = {
    "testnet": "00006f7abea3c676bff95b632e00dc0c4a4a2d1ba9339e54b288b650ffcd4cbec7ea46c09ec3331c35070eede5750786",
    "mainnet": "000003c6a2b7d602fccc2e5ba81989b9de6d7c53034e1312b8253873e697f46db6adeb2b4edef767192d4c7b436cb68b",
}
CSP = "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; img-src 'self' data: blob:; font-src 'self'; worker-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'"
READ = re.compile(rf"/(?:network|status|capabilities|tip|headers|tx/{HASH}/(?:proof|status)|outpoint/{HASH}/[0-9]{{1,10}})")
POST = {"/wallet/sync", "/tx/broadcast", "/tx/test-accept", "/outpoints/status/batch"}
MAX_BODY = 128 * 1024
MAX_REPLY = 2 * 1024 * 1024


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_field")
        result[key] = value
    return result


def validate_post(path, value):
    if not isinstance(value, dict):
        raise ValueError("invalid_request")
    if path in {"/tx/broadcast", "/tx/test-accept"}:
        if set(value) != {"raw_tx_hex"} or not isinstance(value["raw_tx_hex"], str) or not re.fullmatch(r"[0-9a-f]{2,120000}", value["raw_tx_hex"]) or len(value["raw_tx_hex"]) % 2:
            raise ValueError("invalid_signed_transaction")
    elif path == "/wallet/sync":
        allowed = {"addresses", "min_confirmations", "address_cursor", "address_limit", "result_cursor", "result_limit", "expected_tip_hash", "expected_mempool_fingerprint"}
        addresses = value.get("addresses")
        if set(value) - allowed or not isinstance(addresses, list) or not 1 <= len(addresses) <= 64:
            raise ValueError("invalid_address_batch")
        if any(not isinstance(a, str) or not re.fullmatch(r"[AT][2-9A-HJ-NP-Za-hjkmnp-z]{52}", a) for a in addresses) or len(set(addresses)) != len(addresses):
            raise ValueError("invalid_address_batch")
        for key in ("min_confirmations", "address_cursor", "address_limit", "result_cursor", "result_limit"):
            if key in value and (type(value[key]) is not int or not 0 <= value[key] <= 100_000):
                raise ValueError("invalid_pagination")
        if value.get("result_limit", 64) > 256 or value.get("address_limit", 64) > 64:
            raise ValueError("batch_limit_exceeded")
        for key, length in (("expected_tip_hash", 96), ("expected_mempool_fingerprint", 64)):
            if key in value and (not isinstance(value[key], str) or not re.fullmatch(rf"[0-9a-f]{{{length}}}", value[key])):
                raise ValueError("invalid_snapshot_token")
    elif path == "/outpoints/status/batch":
        rows = value.get("outpoints")
        if set(value) != {"outpoints"} or not isinstance(rows, list) or not 1 <= len(rows) <= 64:
            raise ValueError("invalid_outpoint_batch")
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"txid", "output_index"} or not isinstance(row["txid"], str) or not re.fullmatch(HASH, row["txid"]) or type(row["output_index"]) is not int or not 0 <= row["output_index"] <= 0xFFFFFFFF:
                raise ValueError("invalid_outpoint")
    else:
        raise ValueError("method_not_allowed")


class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    def __init__(self, address, handler, upstreams):
        self.upstreams = {n: ([validate_endpoint(u) for u in v] if isinstance(v, (list, tuple)) else [validate_endpoint(v)] if v else []) for n, v in upstreams.items()}
        self.pool = UpstreamPool()
        self.slots = threading.BoundedSemaphore(4)
        # A large transaction preflight/relay must not consume every read slot.
        self.relay_slots = threading.BoundedSemaphore(1)
        self.workers = threading.BoundedSemaphore(16)
        self.rates = defaultdict(deque)
        self.rate_lock = threading.Lock()
        super().__init__(address, handler)

    def server_close(self):
        self.pool.close()
        super().server_close()

    def process_request(self, request, client_address):
        if not self.workers.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self.workers.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.workers.release()

    def handle_error(self, *_):
        pass


class Handler(CleanURLHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(12)

    def log_message(self, *_):
        # No queried addresses, payment bytes, URL parameters or user data logs.
        pass

    def end_headers(self):
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.send_header("Permissions-Policy", "camera=(self), microphone=(), geolocation=()")
        super().end_headers()

    def valid_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in {f"127.0.0.1:{port}", f"localhost:{port}"}

    def reply(self, code, value):
        raw = json.dumps(value, separators=(",", ":"), allow_nan=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def error(self, code, message):
        self.reply(code, {"success": False, "error": {"code": message}})

    def do_GET(self):
        if not self.valid_host():
            return self.error(403, "invalid_host")
        if self.path.startswith("/wallet-api/"):
            return self.proxy(False)
        return super().do_GET()

    def do_HEAD(self):
        if not self.valid_host() or self.path.startswith("/wallet-api/"):
            return self.error(405, "method_not_allowed")
        return super().do_HEAD()

    def do_POST(self):
        if not self.valid_host():
            return self.error(403, "invalid_host")
        origin = self.headers.get("Origin")
        if origin not in {f"http://127.0.0.1:{self.server.server_port}", f"http://localhost:{self.server.server_port}"}:
            return self.error(403, "cross_origin_request_denied")
        return self.proxy(True)

    def list_directory(self, path):
        self.send_error(404)
        return None

    def send_head(self):
        path = unquote(urlsplit(self.path).path)
        if ".." in path or any(part.startswith(".") for part in path.split("/") if part) or path.startswith(("/server/", "/scripts/", "/webwallet/engine/", "/ionos-upload/")):
            self.send_error(404)
            return None
        resolved = Path(self.translate_path(path)).resolve()
        if not resolved.is_relative_to(ROOT) or resolved.suffix.lower() not in {"", ".html", ".css", ".js", ".mjs", ".wasm", ".svg", ".png", ".ico", ".jpg", ".jpeg", ".webp", ".woff", ".woff2", ".pdf"}:
            self.send_error(404)
            return None
        return super().send_head()

    def proxy(self, write):
        parts = urlsplit(self.path)
        match = re.fullmatch(r"/wallet-api/(mainnet|testnet)/v1(/.*)", parts.path)
        if not match:
            return self.error(404, "route_not_found")
        selected, route = match.groups()
        upstreams = self.server.upstreams.get(selected)
        if not upstreams:
            return self.error(503, "testnet_offline" if selected == "testnet" else "network_not_configured")
        if write and route not in POST or not write and not READ.fullmatch(route):
            return self.error(405, "method_not_allowed")
        query = parse_qs(parts.query, keep_blank_values=True)
        if query and (route != "/headers" or write or set(query) - {"from", "count"}):
            return self.error(400, "invalid_query")
        if query:
            try:
                if any(len(v) != 1 or not re.fullmatch(r"\d{1,8}", v[0]) for v in query.values()) or not 1 <= int(query.get("count", ["128"])[0]) <= 512:
                    raise ValueError
            except ValueError:
                return self.error(400, "invalid_header_range")
        with self.server.rate_lock:
            queue = self.server.rates[self.client_address[0]]
            now = time.monotonic()
            while queue and queue[0] < now - 1:
                queue.popleft()
            if len(queue) >= 40:
                return self.error(429, "rate_limited")
            queue.append(now)
        payload = None
        if write:
            try:
                if self.headers.get("Transfer-Encoding") or len(self.headers.get_all("Content-Length", [])) != 1 or self.headers.get_content_type() != "application/json":
                    raise ValueError("invalid_content_type")
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= MAX_BODY:
                    return self.error(413, "request_too_large")
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise ValueError("incomplete_request")
                value = json.loads(raw, object_pairs_hook=unique_object, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("invalid_number")))
                validate_post(route, value)
                payload = json.dumps(value, separators=(",", ":")).encode()
            except (ValueError, RecursionError, UnicodeError):
                return self.error(400, "invalid_request")
        signed = route in {"/tx/broadcast", "/tx/test-accept"}
        if signed and not self.server.relay_slots.acquire(timeout=2):
            return self.error(503, "gateway_busy")
        if not self.server.slots.acquire(timeout=2):
            if signed:self.server.relay_slots.release()
            return self.error(503, "gateway_busy")
        try:
            suffix = route + ("?" + urlencode({k: v[0] for k, v in query.items()}) if query else "")
            signed = route in {"/tx/broadcast", "/tx/test-accept"}
            timeout = min(90, 15 + len(value["raw_tx_hex"]) // 2 // 4096) if signed else 6
            deadline = time.monotonic() + timeout + 6
            value = None
            last_error = "network_unavailable"
            for upstream in self.server.pool.order(selected, upstreams):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                try:
                    status, raw = self.server.pool.request(upstream, suffix, payload, min(timeout, remaining), MAX_REPLY)
                    result = json.loads(raw, object_pairs_hook=unique_object, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("invalid_number")))
                    if status != 200 or not isinstance(result, dict) or result.get("success") is not True:
                        detail = result.get("error") if isinstance(result, dict) else None
                        # Native v1 errors use a string; gateways may use {code}.
                        # Losing not_found prevents every first transaction relay.
                        code = detail.get("code", "upstream_rejected") if isinstance(detail, dict) else detail
                        if not isinstance(code, str) or not re.fullmatch(r"[a-z0-9_]{1,80}", code):
                            code = "upstream_rejected"
                        if status in (429, 500, 502, 503, 504) or status == 404 and route in {'/network','/status','/capabilities'}:
                            last_error = code
                            self.server.pool.failed(upstream)
                            if route == '/tx/broadcast':
                                return self.error(503, 'broadcast_outcome_unknown')
                            continue
                        # Never relay a write again after an ambiguous transport
                        # failure. The browser reconciles the encrypted outbox.
                        return self.error(status if status in (400,403,404,409,410,413) else 502, code)
                    if not isinstance(result.get("data"), dict) or result.get("genesis_hash") != GENESIS[selected] or result.get("network_id") != "atho-" + selected:
                        last_error = "network_identity_mismatch"
                        self.server.pool.failed(upstream)
                        if route == '/tx/broadcast':
                            return self.error(502, 'network_identity_mismatch')
                        continue
                    if route == '/status' and (result['data'].get('chain_synced') is not True or result['data'].get('safe_to_serve') is False):
                        last_error = 'node_not_synced'
                        self.server.pool.failed(upstream)
                        continue
                    value = result
                    self.server.pool.healthy(selected, upstream)
                    break
                except (OSError, http.client.HTTPException, ValueError, RecursionError) as error:
                    if isinstance(error, ValueError) and str(error) == 'response_too_large':
                        return self.error(413, 'response_too_large')
                    self.server.pool.failed(upstream)
                    last_error = "network_unavailable"
                    if route == "/tx/broadcast":
                        return self.error(503, "broadcast_outcome_unknown")
            if value is None:
                return self.error(502 if last_error == "network_identity_mismatch" else 503, last_error)
            # Avoid exposing local paths, seed topology or operator diagnostics.
            if route == "/network":
                value["data"] = {k: value["data"].get(k) for k in ("network_id", "genesis_hash", "node_version", "genesis")}
            elif route == "/status":
                value["data"] = {k: value["data"].get(k) for k in ("height", "chain_synced", "safe_to_serve", "tip_hash", "tip_timestamp", "api")}
            return self.reply(200, value)
        except (OSError, http.client.HTTPException, ValueError, KeyError, RecursionError):
            return self.error(503, "network_unavailable")
        finally:
            self.server.slots.release()
            if signed:self.server.relay_slots.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8083)
    parser.add_argument("--testnet", action="append", help="Explicit local private-testnet node. Public testnet is offline.")
    parser.add_argument("--mainnet", default="http://127.0.0.1:8080")
    args = parser.parse_args()
    args.testnet = args.testnet or list(TESTNET_BOOTSTRAPS)
    try:
        for url in args.testnet: validate_endpoint(url)
        if args.mainnet and (urlsplit(args.mainnet).hostname != '127.0.0.1' or urlsplit(args.mainnet).scheme != 'http'):
            raise ValueError('Mainnet requires an explicit loopback listener; no testnet fallback')
        if args.mainnet: validate_endpoint(args.mainnet)
    except ValueError as error:
        parser.error(str(error))
    handler = functools.partial(Handler, directory=str(ROOT))
    server = Server(("127.0.0.1", args.port), handler, {"testnet": args.testnet, "mainnet": args.mainnet})
    print(f"Local wallet: http://127.0.0.1:{args.port}/webwallet/", flush=True)
    print("Local testing only. No deployment, RPC exposure or key storage on this server.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
