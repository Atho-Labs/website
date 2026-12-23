#!/usr/bin/env python3
"""Responsive browser checks. Serve the site on localhost:8081 first.

Uses installed Google Chrome and Python Playwright. No node/npm build required.
"""
import argparse
import json
import hashlib
from pathlib import Path
from urllib.parse import urlsplit, unquote

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PAGES = ["index.html", "join.html", "networks.html", "roadmap.html",
         "contact.html", "explore/", "whitepaper.html", "simulator.html"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8081")
    args = parser.parse_args()
    # Validate local static assets/links without following external sites.
    for path in [*ROOT.glob("*.html"), ROOT / "explore/index.html"]:
        soup = BeautifulSoup(path.read_text(), "html.parser")
        if path.name == '404.html':
            assert soup.select_one('meta[name="robots"]')['content'] == 'noindex'
            assert soup.select_one('a[href="/"]')
            continue  # A non-indexable error document has no canonical page.
        assert ".html" not in soup.select_one('link[rel="canonical"]')["href"], path.name
        assert urlsplit(soup.select_one('link[rel="icon"][sizes="96x96"]')["href"]).path == "/assets/media/favicon-96.png", path.name
        for link in soup.select("a[href]"):
            url = urlsplit(link["href"])
            assert url.netloc or not url.path.endswith(".html"), (path.name, link["href"])
        for node in soup.select("[href], [src]"):
            value = urlsplit(node.get("href", node.get("src", "")))
            if value.scheme or value.netloc or not value.path:
                continue
            target = ROOT / unquote(value.path).lstrip("/") if value.path.startswith("/") else path.parent / unquote(value.path)
            assert target.exists() or target.with_suffix(".html").exists(), (path.name, value.path)
    data = json.loads((ROOT / "assets/files/supply-100-years.json").read_text())
    manifest=json.loads((ROOT / "assets/files/source-manifest.json").read_text())
    assert not manifest['source_documents_dirty']
    for name,key in [('atho-whitepaper.pdf','whitepaper_pdf_sha256'),('atho-technical-specification.pdf','technical_specification_pdf_sha256')]:
        assert hashlib.sha256((ROOT/'assets/files'/name).read_bytes()).hexdigest()==manifest[key]
    assert len(data["points"]) == 101
    assert data["points"][100]["supply_atho"] == "21067625.00000000"
    assert all(b["supply_atoms"] >= a["supply_atoms"] for a, b in zip(data["points"], data["points"][1:]))
    errors = []
    checks = 0
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True,
                                    args=["--disable-dev-shm-usage"])
        page = browser.new_page()
        page.on("pageerror", lambda err: errors.append(str(err)))
        # Avoid network-dependent font loading; fallbacks must remain usable.
        page.route("https://fonts.googleapis.com/**", lambda route: route.abort())
        page.route("https://fonts.gstatic.com/**", lambda route: route.abort())
        sections = page.evaluate("[]")
        for width in [320, 390, 540, 768, 1024, 1440]:
            page.set_viewport_size({"width": width, "height": 900})
            for route in PAGES:
                page.goto(f"{args.base}/{route}", wait_until="networkidle")
                assert not urlsplit(page.url).path.endswith(".html"), page.url
                if route != "explore/":
                    page.locator(".nav-dropdown").first.wait_for(state="attached")
                else:
                    assert page.locator("#network-select").count() == 1
                    assert page.locator("#explorer-nav a").count() == 8
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (width, route, "horizontal overflow")
                if route == "roadmap.html":
                    assert 'Explorer live' in page.locator('.status-summary-grid').inner_text()
                    assert page.locator(".status-summary-grid article").count() == 3
                    assert page.locator(".status-summary-grid").evaluate("e => getComputedStyle(e).display === 'grid'")
                    assert page.locator(".gate-list > div").first.evaluate("e => getComputedStyle(e).display === 'grid'")
                    if width > 800:
                        assert page.locator(".status-summary-grid").evaluate("e => getComputedStyle(e).gridTemplateColumns.split(' ').length === 3")
                if route == "networks.html":
                    assert page.locator(".network-local-note").evaluate("e => parseFloat(getComputedStyle(e).paddingLeft) >= 22")
                if route == "index.html":
                    assert page.locator('.simple-hero .simple-actions a[href="./explore/"]').count()==1
                    assert page.locator('.simple-hero a[href="./simulator"]').count()==0
                    assert 'Live on testnet' in page.locator('.project-facts').inner_text()
                    assert page.locator('meta[property="og:image"]').get_attribute('content').split('?')[0].endswith('/og-share-card.png')
                    for spec in ("897 bytes", "1,281 bytes", "32 bytes", "64 bytes", "Private key"):
                        assert spec in page.locator(".signature-grid").inner_text(), spec
                    for removed in ("Address / lock", "Work per signer group", "Fee basis", "Role"):
                        assert removed not in page.locator(".signature-grid dt").all_text_contents(), removed
                    assert page.locator(".simple-hero-orbit").evaluate("e => getComputedStyle(e).animationName === 'none' && getComputedStyle(e, '::after').animationName === 'none'")
                if route == "join.html":
                    assert page.locator(".build-command-band").evaluate("e => parseFloat(getComputedStyle(e).paddingLeft) >= 20")
                    if width >= 900:
                        assert page.locator(".build-path-grid").evaluate("e => getComputedStyle(e).gridTemplateColumns.split(' ').length === 2")
                if width == 320 and route == "index.html":
                    alpha = page.evaluate("""async () => {
                        const i = new Image(); i.src = '/assets/media/favicon-96.png?v=20261211';
                        await i.decode(); const c = document.createElement('canvas');
                        c.width = c.height = 96; const x = c.getContext('2d');
                        x.drawImage(i, 0, 0); return x.getImageData(0, 0, 1, 1).data[3];
                    }""")
                    assert alpha == 0, "Browser favicon must retain transparency"
                if route == "whitepaper.html":
                    assert page.locator(".paper-figure pre").count() == 4
                    for diagram in page.locator(".paper-figure pre").all():
                        assert diagram.evaluate("e => getComputedStyle(e).whiteSpace === 'pre' && getComputedStyle(e).overflowX === 'auto'")
                        assert diagram.get_attribute("tabindex") == "0"
                    chain = page.locator(".paper-figure pre").filter(has_text="Block n-1")
                    # The original three-block diagram must remain exactly seven lines,
                    # not silently soft-wrap while the page itself reports no overflow.
                    assert len(chain.inner_text().strip().splitlines()) == 7
                    if width <= 700:
                        assert page.locator(".paper-block-chain").is_visible()
                        assert page.locator(".paper-block").count() == 3
                        assert not chain.is_visible()
                        assert page.locator(".paper-block-chain").evaluate("e => e.scrollWidth <= e.clientWidth")
                    else:
                        assert chain.evaluate("e => e.clientHeight >= parseFloat(getComputedStyle(e).lineHeight) * 7")
                    assert page.locator(".table-scroll-hint").count() == page.locator(".paper-content table").count()
                if width < 980 and route != "explore/":
                    page.locator("[data-menu-toggle]").click()
                    page.wait_for_function("getComputedStyle(document.querySelector('.nav-panel')).opacity === '1'")
                    assert page.locator("[data-menu-toggle]").get_attribute("aria-expanded") == "true"
                    assert page.locator(".nav-panel").evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(7, 9, 13)"
                    assert page.locator(".nav-panel").evaluate("el => el.scrollWidth <= el.clientWidth + 1"), (route, width, "menu overflow")
                    page.keyboard.press("Escape")
                    assert page.locator("[data-menu-toggle]").get_attribute("aria-expanded") == "false"
                checks += 1
            page.goto(f"{args.base}/docs.html", wait_until="networkidle")
            if width < 980:
                page.locator("[data-docs-toggle]").click()
                page.locator("[data-menu-toggle]").click()
                page.wait_for_function("getComputedStyle(document.querySelector('.nav-panel')).opacity === '1'")
                assert page.locator("[data-docs-toggle]").get_attribute("aria-expanded") == "false"
                assert not page.locator(".docs-mobile-head").is_visible()
                assert page.locator(".nav-panel").evaluate("e => { const a = e.querySelector('a'); const r = a.getBoundingClientRect(); return e.contains(document.elementFromPoint(r.left + 10, r.top + 10)); }")
                page.keyboard.press("Escape")
                assert page.locator(".docs-mobile-head").is_visible()
            sections = page.evaluate("async () => (await import('./assets/js/docs-content.js?v=20261211-specs')).docsSectionOrder")
            for section in sections:
                page.goto(f"{args.base}/docs.html#{section}", wait_until="networkidle")
                page.locator(".docs-view-title").wait_for()
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (width, section, "docs overflow")
                if width < 1120:
                    page.locator("[data-docs-toggle]").click()
                    page.wait_for_function("document.querySelector('.docs-sidebar').getBoundingClientRect().left >= -1")
                    page.keyboard.press("Escape")
                checks += 1
        page.set_viewport_size({"width": 390, "height": 844})
        page.goto(f"{args.base}/index.html", wait_until="networkidle")
        page.screenshot(path="/tmp/atho-website-mobile.png", full_page=True)
        page.locator("[data-menu-toggle]").click()
        page.wait_for_function("getComputedStyle(document.querySelector('.nav-panel')).opacity === '1'")
        page.screenshot(path="/tmp/atho-website-menu.png")
        page.goto(f"{args.base}/docs.html#monetary-policy", wait_until="networkidle")
        page.locator("[data-supply-table] table").wait_for()
        assert "21,067,625" in page.locator("[data-supply-table]").inner_text()
        page.screenshot(path="/tmp/atho-website-supply.png", full_page=True)
        page.set_viewport_size({"width": 1440, "height": 1000})
        page.goto(f"{args.base}/index.html", wait_until="networkidle")
        page.screenshot(path="/tmp/atho-website-desktop.png", full_page=True)
        expired=browser.new_page()
        expired.route('https://fonts.googleapis.com/**',lambda route:route.abort())
        expired.route('https://fonts.gstatic.com/**',lambda route:route.abort())
        expired.add_init_script('Date.now=()=>Date.parse("2027-01-02T12:00:00Z")')
        expired.goto(f'{args.base}/',wait_until='networkidle')
        assert 'CHECK PROJECT STATUS' in expired.locator('.hero-countdown-label').inner_text()
        assert expired.locator('[data-countdown-days]').inner_text()=='0'
        assert 'MAINNET COMING SOON' in expired.locator('.launch-status').inner_text()
        expired.close()
        browser.close()
    assert not errors, errors
    print(f"PASS: {checks} page/viewport checks; all documentation sections, mobile menus, local links, supply boundaries, and browser JS errors checked.")


if __name__ == "__main__":
    main()
