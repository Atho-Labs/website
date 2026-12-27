"""Exercise local equivalents of the deployed clean URL rules."""
import functools
import http.client
import sys
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from runweb import CleanURLHandler, ThreadedHTTPServer


class Routes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadedHTTPServer(("127.0.0.1", 0), functools.partial(CleanURLHandler, directory=str(ROOT)))
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def request(self, path, method="GET"):
        connection = http.client.HTTPConnection(*self.server.server_address)
        connection.request(method, path)
        response = connection.getresponse()
        result = response.status, dict(response.getheaders()), response.read()
        connection.close()
        return result

    def test_all_clean_pages_and_legacy_redirects(self):
        for name in sorted(CleanURLHandler.pages):
            with self.subTest(page=name):
                status, headers, body = self.request("/" + name)
                self.assertEqual(status, 200)
                self.assertIn("text/html", headers["Content-type"])
                self.assertIn(b"ATHO", body)
                status, headers, _ = self.request(f"/{name}.html?source=old")
                self.assertEqual(status, 301)
                self.assertEqual(headers["Location"], f"/{name}?source=old")

    def test_home_explorer_and_assets(self):
        for old, new in (("/index.html", "/"), ("/explore/index.html", "/explore/"), ("/explore/network/index.html", "/explore/network/")):
            status, headers, _ = self.request(old)
            self.assertEqual((status, headers["Location"]), (301, new))
        for path in ("/", "/explore/", "/explore/network/", "/assets/media/network-share-card.png", "/favicon.ico", "/assets/media/favicon-96.png", "/assets/media/apple-touch-icon.png", "/assets/files/atho-whitepaper.pdf"):
            self.assertEqual(self.request(path)[0], 200, path)
        self.assertEqual(self.request("/docs", "HEAD")[0], 200)
        self.assertEqual(self.request("/missing-page")[0], 404)


if __name__ == "__main__":
    unittest.main()
