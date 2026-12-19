#!/usr/bin/env python3
"""Rasterize the code-native share-card SVG with the existing brand mark."""
from pathlib import Path
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True,
                                args=['--disable-dev-shm-usage', '--allow-file-access-from-files'])
    page = browser.new_page(viewport={'width':1200,'height':630}, device_scale_factor=1)
    page.goto((root/'assets/media/explorer-share-card.svg').as_uri(),wait_until='networkidle')
    page.locator('svg').screenshot(path=str(root/'assets/media/explorer-share-card.png'))
    browser.close()
print('Rebuilt explorer share card: 1200 × 630')
