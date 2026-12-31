#!/usr/bin/env python3
"""Read-only HTTPS redirect/share-card checks; no browser, wallet or signer."""
import argparse
import hashlib
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--temporary',action='store_true',help='Verify the initial reversible 302 rules before promotion')
args=parser.parse_args()
ROOT=Path(__file__).resolve().parents[1]
class NoRedirect(HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None
opener=build_opener(NoRedirect())
def get(url,ua='AthoReleaseCheck/1.0'):
 try:r=opener.open(Request(url,headers={'User-Agent':ua}),timeout=25)
 except HTTPError as e:r=e
 with r:return r.status,{k.lower():v for k,v in r.headers.items()},r.read()
class Tags(HTMLParser):
 def __init__(self,raw):super().__init__();self.meta={};self.canonical=None;self.feed(raw.decode())
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='meta':self.meta[a.get('property',a.get('name'))]=a.get('content')
  if tag=='link' and a.get('rel')=='canonical':self.canonical=a.get('href')
results=[]
for url,source in [('https://explorer.atho.io/','explore/index.html'),('https://explorer.atho.io/network/','explore/network/index.html'),('https://webwallet.atho.io/','webwallet/index.html')]:
 status,headers,raw=get(url);assert status==200,(url,status)
 tags=Tags(raw);expected=Tags((ROOT/source).read_bytes())
 assert tags.canonical==url,(url,tags.canonical)
 for key in ('og:image','og:title','og:description','twitter:image','twitter:card'):
  assert tags.meta.get(key)==expected.meta.get(key),(url,key)
 assert tags.meta['og:url']==url
 image_url=tags.meta['og:image'];assert urlsplit(image_url).hostname=='atho.io'
 status,image_headers,image=get(image_url);assert status==200
 assert image_headers['content-type'].split(';')[0]=='image/png'
 image_path=ROOT/urlsplit(image_url).path.lstrip('/')
 assert hashlib.sha256(image).digest()==hashlib.sha256(image_path.read_bytes()).digest(),image_url
 if 'webwallet' in url:
  assert 'no-store' in headers['cache-control']
  assert "default-src 'none'" in headers['content-security-policy']
 for ua in ('facebookexternalhit/1.1','Twitterbot/1.0'):
  status,_,raw=get(url,ua);assert status==200,(url,ua,status)
  assert Tags(raw).meta['og:image']==image_url
 results.append({'url':url,'status':200,'image':image_url,'image_sha256':hashlib.sha256(image).hexdigest(),'crawler_checks':'Facebook and Twitter metadata served without JavaScript'})
 print('PASS: HTTPS, canonical URL and unchanged share image:',url,flush=True)
for old,target in [('/explore','/'),('/explore/','/'),('/explore/index.html','/'),('/explore/network','/network/'),('/explore/network/','/network/'),('/explore/network/index.html','/network/'),('/epore','/'),('/elpore','/'),('/explorer','/')]:
 for host in ('atho.io','www.atho.io'):
  status,headers,_=get('https://'+host+old+'?view=blocks&network=mainnet')
  expected='https://explorer.atho.io'+target+'?view=blocks&network=mainnet'
  assert status==(302 if args.temporary else 301) and headers['location']==expected,(host,old,status,headers.get('location'))
  results.append({'url':'https://'+host+old,'status':status,'location':expected})
for url in ('https://atho.io/','https://atho.io/webwallet/?legacy=1','https://www.atho.io/webwallet/?legacy=1'):
 assert get(url)[0]==200,url
for host in ('atho.io','explorer.atho.io','webwallet.atho.io'):
 assert get('https://'+host+'/missing-subdomain-check')[0]==404,host
print('PASS: Explorer redirects preserve queries; homepage and legacy wallet remain available; missing routes return 404.')
print(json.dumps(results,indent=2))
