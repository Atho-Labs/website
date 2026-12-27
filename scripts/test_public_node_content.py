"""Offline content, privacy boundaries and asset checks for the public-node guide."""
from html.parser import HTMLParser
from pathlib import Path
import re
import struct
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.nodes = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


class PublicNodeGuideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / 'public-node.html').read_text()
        cls.doc = Document(cls.text)

    def test_clear_safe_instructions(self):
        for phrase in ('TCP 56000', 'Port on your PC', 'Port on Portmap',
                       'Explicit static endpoint', 'Save Node Settings',
                       'PCP/NAT-PMP', 'CGNAT', 'wallet does', 'private VPN address',
                       'No mining required', 'turn-off', 'not a Web Wallet',
                       'availability, terms and provider limits can change',
                       'Do not forward RPC', 'must finish its P2P handshake'):
            self.assertIn(phrase, self.text)
        self.assertNotIn('https://portmapping.io', self.text)
        self.assertNotIn('guaranteed free forever', self.text.lower())
        self.assertNotRegex(self.text, r'/(?:home|Users|dev/shm)/|BEGIN [A-Z ]*PRIVATE KEY')
        self.assertFalse(any(tag in {'form', 'input', 'iframe'} for tag, _ in self.doc.nodes))

    def test_links_and_fragments(self):
        ids = {a['id'] for _, a in self.doc.nodes if 'id' in a}
        for tag, attrs in self.doc.nodes:
            for key in ('href', 'src'):
                if key not in attrs:
                    continue
                url = urlsplit(attrs[key])
                if url.netloc or url.scheme:
                    continue
                if not url.path:
                    if url.fragment:
                        self.assertIn(url.fragment, ids)
                    continue
                path = ROOT / url.path.lstrip('/')
                self.assertTrue(path.exists() or path.with_suffix('.html').exists(), attrs[key])
            if tag == 'a' and attrs.get('target') == '_blank':
                self.assertIn('noopener', attrs.get('rel', ''))
        canonical = [a['href'] for tag, a in self.doc.nodes if tag == 'link' and a.get('rel') == 'canonical']
        self.assertEqual(canonical, ['https://atho.io/public-node'])

    def test_six_images_are_local_explicit_and_metadata_safe(self):
        images = [a for tag, a in self.doc.nodes if tag == 'img' and '/node-guide/' in a.get('src', '')]
        self.assertEqual(len(images), 6)
        total = 0
        for attrs in images:
            self.assertGreater(len(attrs['alt']), 50)
            self.assertEqual(attrs.get('loading'), 'lazy')
            self.assertTrue(int(attrs['width']) > 0 and int(attrs['height']) > 0)
            data = (ROOT / attrs['src'].lstrip('/')).read_bytes()
            total += len(data)
            self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
            offset = 8
            while offset < len(data):
                size = struct.unpack('>I', data[offset:offset + 4])[0]
                kind = data[offset + 4:offset + 8]
                self.assertNotIn(kind, (b'eXIf', b'tEXt', b'zTXt', b'iTXt'), attrs['src'])
                offset += size + 12
        self.assertLess(total, 2_000_000, 'Keep screenshots light for mobile readers')
        self.assertIn('Illustrated status example', self.text)
        self.assertIn('isolated offline demo', self.text)
        self.assertIn('not live data', self.text)

    def test_discoverable_and_published(self):
        for name in ('assets/js/site.js', 'assets/js/site-data.js', 'join.html',
                     'assets/js/docs-content.js', 'sitemap.xml', 'runweb.py',
                     'scripts/build_cloudflare.py'):
            self.assertIn('public-node', (ROOT / name).read_text(), name)
        self.assertIn('test_public_node_content.py', (ROOT / 'scripts/build_cloudflare.sh').read_text())


if __name__ == '__main__':
    unittest.main()
