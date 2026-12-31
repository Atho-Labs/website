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
 assert tags.meta['og:image:secure_url']==tags.meta['og:image']
 assert tags.meta['og:image:type']=='image/png'
 assert tags.meta.get('twitter:image:alt')
 image_url=tags.meta['og:image'];assert urlsplit(image_url).hostname==urlsplit(url).hostname
 status,image_headers,image=get(image_url);assert status==200
 assert image_headers['content-type'].split(';')[0]=='image/png'
 assert image_headers.get('cross-origin-resource-policy')=='cross-origin'
 assert 'immutable' in image_headers.get('cache-control','')
 assert 'no-store' not in image_headers.get('cache-control','')
 image_path=ROOT/urlsplit(image_url).path.lstrip('/')
 assert hashlib.sha256(image).digest()==hashlib.sha256(image_path.read_bytes()).digest(),image_url
 if 'webwallet' in url:
  assert 'no-store' in headers['cache-control']
  assert headers.get('cross-origin-resource-policy')=='same-origin'
  assert headers.get('cross-origin-opener-policy')=='same-origin'
  assert headers['cache-control'].count('no-store')==1
  # Pages supplies ACAO:* on public static HTML; private wallet state is local.
  assert headers.get('access-control-allow-credentials')!='true'
  assert "default-src 'none'" in headers['content-security-policy']
 for ua in ('facebookexternalhit/1.1','Twitterbot/1.0','Discordbot/2.0','Slackbot-LinkExpanding 1.0'):
  status,_,raw=get(url,ua);assert status==200,(url,ua,status)
  assert Tags(raw).meta['og:image']==image_url
  image_status,image_bot_headers,_=get(image_url,ua)
  assert image_status==200,(image_url,ua,image_status)
  assert image_bot_headers.get('cross-origin-resource-policy')=='cross-origin'
 results.append({'url':url,'status':200,'image':image_url,'image_sha256':hashlib.sha256(image).hexdigest(),'crawler_checks':'HTTP page/image checks with Facebook, Twitter, Discord and Slack user-agent strings; not a platform render test'})
 print('PASS: HTTPS, canonical URL and unchanged share image:',url,flush=True)
for old,target in [('/explore','/'),('/explore/','/'),('/explore/index.html','/'),('/explore/network','/network/'),('/explore/network/','/network/'),('/explore/network/index.html','/network/'),('/epore','/'),('/elpore','/'),('/explorer','/')]:
 for host in ('atho.io','www.atho.io'):
  status,headers,_=get('https://'+host+old+'?view=blocks&network=mainnet')
  expected='https://explorer.atho.io'+target+'?view=blocks&network=mainnet'
  assert status==(302 if args.temporary else 301) and headers['location']==expected,(host,old,status,headers.get('location'))
  results.append({'url':'https://'+host+old,'status':status,'location':expected})
for source,target in [('https://webwallet.atho.io/explore/','https://explorer.atho.io/'),('https://webwallet.atho.io/explore/network/','https://explorer.atho.io/network/'),('https://webwallet.atho.io/webwallet','https://webwallet.atho.io/'),('https://webwallet.atho.io/webwallet/','https://webwallet.atho.io/'),('https://webwallet.atho.io/webwallet/index.html','https://webwallet.atho.io/'),('https://explorer.atho.io/network/index.html','https://explorer.atho.io/network/')]:
 status,headers,_=get(source+'?utm_source=twitter&view=blocks')
 assert status==301 and headers['location']==target+'?utm_source=twitter&view=blocks',(source,status,headers.get('location'))
 results.append({'url':source,'status':status,'location':headers['location']})
for app in ('explorer','webwallet'):
 for scheme in ('http','https'):
  for path in ('/','/assets/media/','/network/' if app=='explorer' else '/webwallet/'):
   source=scheme+'://www.'+app+'.atho.io'+path+'?utm_source=twitter&network=mainnet'
   status,headers,_=get(source)
   expected='https://'+app+'.atho.io'+path+'?utm_source=twitter&network=mainnet'
   assert status==301 and headers.get('location')==expected,(source,status,headers.get('location'))
   results.append({'url':source,'status':status,'location':expected})
for url in ('https://atho.io/' ,'https://atho.io/webwallet/?legacy=1','https://www.atho.io/webwallet/?legacy=1'):
 assert get(url)[0]==200,url
for host in ('atho.io','explorer.atho.io','webwallet.atho.io'):
 assert get('https://'+host+'/missing-subdomain-check')[0]==404,host
print('PASS: Explorer redirects preserve queries; homepage and legacy wallet remain available; missing routes return 404.')
print(json.dumps(results,indent=2))
