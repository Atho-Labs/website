"""Public bundle scope and security policy regression checks."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('bundle', Path(__file__).with_name('build_cloudflare.py'))
bundle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundle)


class BundleTests(unittest.TestCase):
    def test_public_scope(self):
        for name in ('server/web_wallet_preview.py', 'scripts/check_wallet_rng.py',
                     '.git/config', '.env', 'assets/.env', 'webwallet/engine/src/lib.rs',
                     'webwallet/engine/target/secret.json', 'assets/docs/private.pdf',
                     'ionos-upload/index.html', 'README.md', 'hosting/cloudflare/_headers'):
            self.assertFalse(bundle.public_path(name), name)
        for name in ('index.html', 'releases.html', '404.html', 'wallet-guide.html', 'public-node.html', 'webwallet/index.html',
                     'webwallet/education/index.html', 'webwallet/assets/engine/atho_web_wallet_bg.wasm',
                     'assets/files/atho-whitepaper.pdf', 'explore/index.html'):
            self.assertTrue(bundle.public_path(name), name)

    def test_policy_overrides_detach_before_setting(self):
        text = (bundle.ROOT / 'hosting/cloudflare/_headers').read_text()
        for block in text.split('\n\n'):
            if block.startswith('/webwallet/'):
                self.assertLess(block.index('! Content-Security-Policy'), block.index('  Content-Security-Policy:'))
                self.assertLess(block.index('! Permissions-Policy'), block.index('  Permissions-Policy:'))
        self.assertIn('Cache-Control: no-store', text)
        self.assertIn("script-src 'none'", text)
        self.assertIn("script-src 'self' 'wasm-unsafe-eval'", text)
        self.assertIn('camera=(self)', text)
        self.assertIn('camera=()', text)
        self.assertTrue(all(len(line)<2000 for line in text.splitlines()))

    def test_built_bundle(self):
        if not bundle.OUT.exists():
            self.skipTest('Run build_cloudflare.py first for artifact checks')
        for path in bundle.OUT.rglob('*'):
            if path.is_file() and path.name not in {'_headers', '_redirects', 'build-manifest.json'}:
                self.assertTrue(bundle.public_path(str(path.relative_to(bundle.OUT))), str(path))
        manifest = json.loads((bundle.OUT / 'webwallet/build-manifest.json').read_text())
        for name, digest in manifest['sha256'].items():
            self.assertEqual(hashlib.sha256((bundle.OUT / name).read_bytes()).hexdigest(), digest, name)
        self.assertTrue((bundle.OUT / '404.html').is_file())
        self.assertFalse((bundle.OUT / 'webwallet/engine').exists())
        self.assertFalse((bundle.OUT / 'server').exists())
        self.assertIn('Download now <small>v1.0.1</small>', (bundle.OUT / 'index.html').read_text())
        release = (bundle.OUT / 'releases.html').read_text()
        self.assertIn('id="v1-0-1"', release)
        self.assertIn('releases/download/v1.0.1/atho-v1.0.1-source.tar.gz', release)


if __name__ == '__main__':
    unittest.main()
