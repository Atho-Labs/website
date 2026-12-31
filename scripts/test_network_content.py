"""Static share metadata and geography privacy regressions; no wallet/network I/O."""
from html.parser import HTMLParser
from pathlib import Path
import struct
import unittest

ROOT=Path(__file__).resolve().parents[1]

class Tags(HTMLParser):
    def __init__(self,text):
        super().__init__();self.tags=[];self.feed(text)
    def handle_starttag(self,tag,attrs):self.tags.append((tag,dict(attrs)))

class NetworkContentTests(unittest.TestCase):
    def test_network_has_crawler_readable_share_metadata(self):
        text=(ROOT/'explore/network/index.html').read_text();tags=Tags(text).tags
        meta={a.get('property',a.get('name')):a.get('content') for tag,a in tags if tag=='meta'}
        self.assertIn('Atho Network',meta['og:title'])
        self.assertEqual(meta['og:url'],'https://explorer.atho.io/network/')
        self.assertEqual(meta['og:image'],'https://explorer.atho.io/assets/media/network-share-card-v002.png')
        self.assertEqual(meta['twitter:image'],meta['og:image'])
        self.assertEqual(meta['twitter:card'],'summary_large_image')
        self.assertIn(('link',{'rel':'canonical','href':'https://explorer.atho.io/network/'}),tags)
        self.assertIn('https://explorer.atho.io/network/',(ROOT/'sitemap.xml').read_text())

    def test_share_image_is_standard_size_and_bounded(self):
        image=(ROOT/'assets/media/network-share-card.png').read_bytes()
        self.assertEqual(image[:8],b'\x89PNG\r\n\x1a\n')
        self.assertEqual(struct.unpack('>II',image[16:24]),(1200,630))
        self.assertLess(len(image),800*1024)

    def test_network_entry_uses_same_application_assets(self):
        pages=[Tags((ROOT/name).read_text()).tags for name in ('explore/index.html','explore/network/index.html')]
        def assets(tags):return [(tag,a.get('src',a.get('href'))) for tag,a in tags if tag=='script' or tag=='link' and a.get('rel')=='stylesheet']
        self.assertEqual(assets(pages[0]),assets(pages[1]))
        self.assertTrue(any(tag=='a' and a.get('data-view')=='network' and a['href']=='/explore/network/' for tag,a in pages[0]))

    def test_timer_and_data_remain_first_party(self):
        text=(ROOT/'assets/js/explorer-node-map.mjs').read_text()
        self.assertIn('sampledAt+60000',text)
        self.assertIn("api('/explorer/node-map',0)",text)
        self.assertIn("document.addEventListener('visibilitychange',tick)",text)
        self.assertIn('if(document.hidden)return',text)
        self.assertIn(":'—'",text)  # Missing fields are not assumed to be zero.
        self.assertIn("Number.isSafeInteger(n)",text)
        self.assertNotIn('remote_addr',text)
        self.assertNotIn('X-Atho-Map-Key',text)
        self.assertNotIn('navigator.geolocation',text)

if __name__=='__main__':unittest.main()
