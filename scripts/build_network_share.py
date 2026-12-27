"""Render a brand-native social card and the crawler-readable Network entry page.

No live counts, peer addresses, user browser profile or geolocation requests.
The card is an original HTML/SVG composition using our existing map geometry.
"""
import argparse
import base64
from html import escape
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]


def page():
    text=(ROOT/'explore/index.html').read_text()
    title='Atho Network | Peers Around the World'
    description='Explore connected Atho peers around the world. Country insights, observed peer connections and network health, updated every minute with IP privacy.'
    text=text.replace('<title>Atho Explorer</title>',f'<title>{title}</title>')
    text=text.replace('href="https://atho.io/explore/"','href="https://atho.io/explore/network/"')
    text=re.sub(r'(<meta name="description" content=")[^"]*',lambda m:m[1]+description,text)
    for key,content in [('og:title',title),('og:description',description)]:
        text=re.sub(r'(<meta property="'+key+r'" content=")[^"]*',lambda m:m[1]+content,text)
    text=text.replace('<meta name="twitter:card"', '<meta property="og:url" content="https://atho.io/explore/network/"><meta name="twitter:title" content="'+title+'"><meta name="twitter:description" content="'+description+'"><meta name="twitter:image" content="https://atho.io/assets/media/network-share-card.png?v=1"><meta name="twitter:card"')
    text=text.replace('id="view-title">Network overview','id="view-title">Network')
    text=text.replace('data-site-base="../"','data-site-base="../../"')
    text=text.replace('href="?view=', 'href="/explore/?view=')
    output=ROOT/'explore/network/index.html';output.parent.mkdir(exist_ok=True);output.write_text(text)


def image():
    from playwright.sync_api import sync_playwright
    world=json.loads((ROOT/'assets/media/node-world.json').read_text())
    paths=''.join(f'<path d="{escape(c["path"])}"/>' for c in world['countries'])
    logo=base64.b64encode((ROOT/'assets/media/logo-mark-transparent.png').read_bytes()).decode()
    html=f'''<!doctype html><html><head><style>
    *{{box-sizing:border-box}}body{{margin:0;width:1200px;height:630px;overflow:hidden;background:#06111d;color:#eef6ff;font-family:Arial,sans-serif}}
    .card{{height:630px;position:relative;padding:44px 56px;background:radial-gradient(ellipse at 75% 65%,#123e60 0,transparent 65%),linear-gradient(135deg,#0d2034,#030b14);border-top:5px solid #36a8f5}}
    .brand{{display:flex;align-items:center;gap:16px;font-size:24px;letter-spacing:3px;font-weight:700}}.brand img{{width:51px;height:46px;object-fit:contain}}.brand span{{color:#91acc4;letter-spacing:0;font-size:21px;font-weight:400;margin-left:6px}}
    h1{{font-size:58px;line-height:1.05;letter-spacing:-2px;margin:38px 0 14px;position:relative;z-index:2}}.sub{{font-size:24px;color:#a9c7df;position:relative;z-index:2;margin:0}}
    .world{{position:absolute;width:850px;height:425px;left:320px;top:190px;opacity:.9}}.world path{{fill:#153c59;stroke:#4b8bb5;stroke-width:.75;stroke-linejoin:round}}
    .footer{{position:absolute;left:56px;bottom:42px;z-index:2}}.pill{{display:inline-block;padding:12px 18px;border:1px solid #3d779e;border-radius:30px;background:#0b2236;color:#8dd2ff;font-size:17px}}.url{{display:block;font-size:20px;margin-top:18px;color:#dbeeff}}.credit{{position:absolute;bottom:22px;right:32px;font-size:12px;color:#6f95b2}}
    </style></head><body><div class="card"><div class="brand"><img alt="" src="data:image/png;base64,{logo}">ATHO <span>Explorer</span></div><h1>The Atho network.</h1><p class="sub">Peers. Connections. A global view.</p><svg class="world" viewBox="0 0 900 450" aria-hidden="true">{paths}</svg><div class="footer"><span class="pill">Mainnet · Privacy-first insights</span><span class="url">atho.io/explore/network/</span></div><span class="credit">Map geometry: Natural Earth · Public domain</span></div></body></html>'''
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True)
        tab=browser.new_page(viewport={'width':1200,'height':630},device_scale_factor=1)
        tab.set_content(html,wait_until='load')
        tab.screenshot(path=str(ROOT/'assets/media/network-share-card.png'))
        browser.close()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--page-only',action='store_true');args=parser.parse_args()
    page()
    if not args.page_only:image()
