"""Release-link and source-only upgrade regressions; no network or wallet access."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
VERSION = 'v1.0.1'
RELEASE = 'https://github.com/Atho-Labs/Atho-Core/releases'
ASSETS = {'atho-v1.0.1-source.tar.gz', 'SHA256SUMS', 'SHA256SUMS.sig',
          'VERIFYING-RELEASE.md', 'release-tag-ssh.pub', 'release-public-v1.json'}


class Links(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.hrefs = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            self.hrefs.append(dict(attrs).get('href', ''))


class ReleaseContentTests(unittest.TestCase):
    def test_latest_download_and_all_six_verification_assets(self):
        text = (ROOT / 'releases.html').read_text()
        links = Links(text).hrefs
        for name in ASSETS:
            self.assertIn(f'{RELEASE}/download/{VERSION}/{name}', links)
        self.assertIn(f'{RELEASE}/tag/{VERSION}', links)
        self.assertIn('id="v1-0-1"', text)
        self.assertEqual(text.count('Latest release'), 1)

    def test_homepage_and_current_status_are_not_stale(self):
        home = (ROOT / 'index.html').read_text()
        self.assertIn('Download now <small>v1.0.1</small>', home)
        self.assertNotIn('v1.0.0', home)
        self.assertIn('Atho Core v1.0.1', (ROOT / 'assets/js/site-data.js').read_text())
        self.assertIn('Mainnet live · Atho Core v1.0.1',
                      (ROOT / 'assets/js/docs-content.js').read_text())

    def test_historical_release_preserved_and_upgrade_limits_explicit(self):
        text = (ROOT / 'releases.html').read_text()
        self.assertIn(f'{RELEASE}/tag/v1.0.0', Links(text).hrefs)
        self.assertIn('does not include prebuilt installers', text)
        self.assertIn('Do not delete wallets or reset the database.', text)
        self.assertIn('not sustained SSD throughput', text)
        self.assertIn('mixed-version synchronization checks passed', text)


if __name__ == '__main__':
    unittest.main()
