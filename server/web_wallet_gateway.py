"""API-only HTTPS reverse-proxy backend. Bind loopback behind Caddy only."""
import http.server
from server.web_wallet_preview import Handler, Server

ORIGINS = {'https://atho.io', 'https://www.atho.io', 'https://webwallet.atho.io'}

class PublicHandler(Handler):
    def end_headers(self):
        origin = self.headers.get('Origin')
        if origin in ORIGINS:
            self.send_header('Access-Control-Allow-Origin', origin)
            self.send_header('Vary', 'Origin')
        super().end_headers()

    def do_GET(self):
        if not self.valid_host():
            return self.error(403, 'invalid_host')
        return self.proxy(False)

    def do_POST(self):
        if not self.valid_host() or self.headers.get('Origin') not in ORIGINS:
            return self.error(403, 'cross_origin_request_denied')
        return self.proxy(True)

    def do_OPTIONS(self):
        if not self.valid_host() or self.headers.get('Origin') not in ORIGINS:
            return self.error(403, 'cross_origin_request_denied')
        if self.headers.get('Access-Control-Request-Method') not in {'GET', 'POST'} or self.headers.get('Access-Control-Request-Headers', '').lower() not in {'', 'content-type'}:
            return self.error(403, 'preflight_denied')
        self.send_response(204)
        self.send_header('Access-Control-Allow-Methods', 'GET, POST')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Content-Length', '0')
        self.end_headers()

if __name__ == '__main__':
    with Server(('127.0.0.1', 8091), PublicHandler,
                {'testnet': [], 'mainnet': ['http://127.0.0.1:8080']}) as server:
        server.serve_forever()
