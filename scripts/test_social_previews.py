"""Public share artwork, metadata and origin isolation regression checks."""
import hashlib
from html.parser import HTMLParser
from pathlib import Path
import struct
import unittest

ROOT=Path(__file__).resolve().parents[1]
class Tags(HTMLParser):
 def __init__(self,text):super().__init__();self.meta={};self.feed(text)
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='meta':self.meta.setdefault(a.get('property',a.get('name')),[]).append(a.get('content'))
class SocialTests(unittest.TestCase):
 def test_public_metadata_and_artwork(self):
  for page,host,image,original in [
   ('explore/index.html','explorer.atho.io','network-share-card-v002.png','network-share-card.png'),
   ('explore/network/index.html','explorer.atho.io','network-share-card-v002.png','network-share-card.png'),
   ('webwallet/index.html','webwallet.atho.io','webwallet-share-card-v002.png','webwallet-share-card-v001.png')]:
   with self.subTest(page=page):
    tags=Tags((ROOT/page).read_text()).meta
    for name in ('og:type','og:title','og:url','og:image','og:image:secure_url','og:image:type','og:image:width','og:image:height','og:image:alt','twitter:card','twitter:title','twitter:description','twitter:image','twitter:image:alt'):
     self.assertEqual(len(tags.get(name,[])),1,name)
    url='https://'+host+'/assets/media/'+image
    self.assertEqual(tags['og:image'],[url]);self.assertEqual(tags['twitter:image'],[url]);self.assertEqual(tags['og:image:secure_url'],[url])
    self.assertEqual(tags['og:image:type'],['image/png'])
    raw=(ROOT/'assets/media'/image).read_bytes()
    self.assertEqual(hashlib.sha256(raw).digest(),hashlib.sha256((ROOT/'assets/media'/original).read_bytes()).digest())
    self.assertLess(len(raw),5*1024*1024)
    width,height=struct.unpack('>II',raw[16:24])
    self.assertEqual((width,height),(int(tags['og:image:width'][0]),int(tags['og:image:height'][0])))
 def test_only_public_cards_relax_embedding(self):
  text=(ROOT/'hosting/cloudflare/_headers').read_text()
  for name in ('network-share-card-v002.png','webwallet-share-card-v002.png'):
   block=text.split('/assets/media/'+name+'\n',1)[1].split('\n\n',1)[0]
   self.assertIn('! Cross-Origin-Resource-Policy',block)
   self.assertIn('Cross-Origin-Resource-Policy: cross-origin',block)
   self.assertIn('! Cache-Control',block)
   self.assertIn('Cache-Control: public, max-age=31536000, immutable',block)
  wallet=text.split('https://webwallet.atho.io/*\n',1)[1].split('\n\n',1)[0]
  self.assertIn('Cross-Origin-Resource-Policy: same-origin',wallet)
  self.assertIn('Cache-Control: no-store, no-transform',wallet)
  self.assertIn("form-action 'none'",wallet)
if __name__=='__main__':unittest.main()
