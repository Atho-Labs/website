#!/usr/bin/env python3
"""Render the existing brand mark on an opaque black browser-icon canvas.

Deterministic asset packaging, not a new logo. Requires Playwright/Chrome.
"""
import base64
import struct
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]


def main():
    logo = base64.b64encode((ROOT / "assets/media/logo-mark-transparent.png").read_bytes()).decode()
    pngs = {}
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True,
                                    args=["--disable-dev-shm-usage"])
        page = browser.new_page(device_scale_factor=1)
        for size in (16, 32, 48, 96, 180, 192):
            page.set_viewport_size({"width": size, "height": size})
            page.set_content(f'<style>html,body{{margin:0;width:100%;height:100%;background:#000;overflow:hidden}}img{{width:100%;height:100%;object-fit:contain}}</style><img alt="Atho" src="data:image/png;base64,{logo}">')
            page.locator("img").evaluate("e => e.decode()")
            pngs[size] = page.screenshot()
        browser.close()
    for size in (96, 192):
        (ROOT / f"assets/media/favicon-{size}.png").write_bytes(pngs[size])
    (ROOT / "assets/media/apple-touch-icon.png").write_bytes(pngs[180])
    sizes = (16, 32, 48)
    offset = 6 + 16*len(sizes)
    entries = []
    for size in sizes:
        entries.append(struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(pngs[size]), offset))
        offset += len(pngs[size])
    (ROOT / "favicon.ico").write_bytes(struct.pack("<HHH", 0, 1, len(sizes)) + b"".join(entries) + b"".join(pngs[s] for s in sizes))
    print("Rendered black-background PNG, Apple and multi-size ICO icons")


if __name__ == "__main__":
    main()
