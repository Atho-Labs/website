#!/usr/bin/env python3
"""Render a reproducible, native-vector social card; no remote assets or prices."""
import base64
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    mark = base64.b64encode((ROOT / "assets/media/logo-mark-transparent.png").read_bytes()).decode()
    config = json.loads((ROOT / "assets/files/monetary-config.json").read_text())
    # Same official integer supply schedule, sampled at whole protocol years.
    rewards = list(map(int,config['rewardsAtoms']))
    era, tail, atoms = int(config['eraBlocks']), int(config['tailAtoms']), int(config['atomsPerCoin'])
    annual_blocks = int(config['protocolBlocksPerYear'])
    def supply(h):
        return (sum(max(0,min(era,h-j*era))*r for j,r in enumerate(rewards)) + max(0,h-era*len(rewards))*tail) / atoms
    points = " ".join(f"{690+y*4.1:.2f},{494-supply(y*annual_blocks)/22000000*220:.2f}" for y in range(101))
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
<rect width="1200" height="630" fill="#030609"/>
<defs><pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1" fill="#16466b"/></pattern><linearGradient id="blue"><stop stop-color="#102c46"/><stop offset="1" stop-color="#071019"/></linearGradient></defs>
<rect x="650" width="550" height="630" fill="url(#grid)"/>
<image href="data:image/png;base64,{mark}" x="55" y="40" width="51" height="46"/>
<g fill="#edf7ff" font-family="monospace"><text x="120" y="74" font-size="29" font-weight="700">ATHO</text>
<text x="58" y="148" font-size="16" fill="#56b4ff">// MONETARY POLICY LAB</text>
<text x="55" y="222" font-size="48" font-weight="700">Understand</text><text x="55" y="279" font-size="48" font-weight="700">the supply.</text>
<text x="55" y="336" font-size="42" fill="#b0d8ff">Explore the tail.</text>
<text x="58" y="389" font-size="19" fill="#a9c0d8">Supply · holdings · mining · fees</text>
<rect x="55" y="434" width="555" height="105" rx="10" fill="url(#blue)" stroke="#244764"/>
<text x="76" y="467" font-size="14" fill="#9bb8d3">PROTOCOL YEAR</text><text x="76" y="510" font-size="29">{annual_blocks:,} blocks</text>
<text x="346" y="467" font-size="14" fill="#9bb8d3">ANNUAL TAIL</text><text x="346" y="510" font-size="25">{annual_blocks*tail/atoms:,.2f} ATHO</text>
<text x="700" y="195" font-size="18">Scheduled supply · 100 years</text>
<text x="700" y="232" font-size="30" fill="#80c6ff">{supply(100*annual_blocks)/1e6:.3f}M ATHO</text>
<path d="M690 494H1110 M690 394H1110 M690 294H1110" stroke="#1f364b"/>
<polyline points="{points}" fill="none" stroke="#3ca3ff" stroke-width="4"/>
<text x="690" y="525" font-size="15" fill="#9bb8d3">Genesis</text><text x="1010" y="525" font-size="15" fill="#9bb8d3">100 years</text>
<text x="58" y="590" font-size="19" fill="#63b9ff">atho.io/simulator</text><text x="700" y="590" font-size="14" fill="#9bb8d3">Height-based rules. Not a price forecast.</text></g></svg>'''
    output = ROOT / "assets/media/simulator-share-card.svg"
    output.write_text(svg)
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome",headless=True,args=["--disable-dev-shm-usage"])
        page = browser.new_page(viewport={"width":1200,"height":630},device_scale_factor=1)
        page.goto(output.as_uri())
        page.locator("svg").screenshot(path=str(ROOT / "assets/media/simulator-share-card.png"))
        browser.close()
    print("Rendered 1200×630 simulator share card (SVG + PNG)")


if __name__ == "__main__":
    main()
