#!/usr/bin/env python3
"""Publish the matching Atho paper and reproducible, integer-atom supply projection.

Usage: python3 scripts/sync_public_documents.py ../Atho-Alpha-main
Requires Python-Markdown and BeautifulSoup. Does not alter the protocol checkout.
"""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import markdown
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
ATOMS = 100_000_000
BLOCKS_PER_YEAR = 900_820
ERA_BLOCKS = 1_000_000
REWARDS = [800_000_000, 400_000_000, 200_000_000, 100_000_000,
           50_000_000, 25_000_000, 12_500_000]
TAIL = 6_250_000


def supply_atoms(height):
    remaining = height
    total = 0
    for reward in REWARDS:
        count = min(remaining, ERA_BLOCKS)
        total += count * reward
        remaining -= count
    return total + remaining * TAIL


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    constants = (source / "crates/atho-core/src/constants.rs").read_text()
    expected = {"ATOMS_PER_ATHO": ATOMS, "BLOCK_TIME_SECONDS": 35,
                "BASE_SUBSIDY_ATHO": 8, "HALVING_INTERVAL_BLOCKS": ERA_BLOCKS,
                "BOOTSTRAP_ERA_COUNT": 7, "BOOTSTRAP_SUPPLY_ATHO": 15_875_000,
                "GENESIS_COINBASE_ATOMS": 0}
    for name, value in expected.items():
        match = re.search(rf"pub const {name}:\s*[^=]+\s*=\s*([0-9_]+);", constants)
        if match is None or int(match[1].replace("_", "")) != value:
            raise SystemExit(f"Consensus {name} changed: review projection before publishing")
    if not re.search(r"TAIL_REWARD_ATOMS:\s*u64\s*=\s*ATOMS_PER_ATHO\s*/\s*16;", constants):
        raise SystemExit("Tail reward changed: review projection before publishing")
    assert (86_400 // 35) * 365 == BLOCKS_PER_YEAR
    revision = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    source_paths = ["docs/whitepaper/ATHO_WHITE_PAPER.md", "docs/whitepaper/ATHO_TECHNICAL_SPECIFICATION.md",
                    "ATHO_WHITE_PAPER.pdf", "ATHO_TECHNICAL_SPECIFICATION.pdf"]
    if subprocess.check_output(["git", "-C", str(source), "status", "--porcelain", "--", *source_paths], text=True).strip():
        raise SystemExit("Commit source documents before publishing their matching public copies")
    md = source / "docs/whitepaper/ATHO_WHITE_PAPER.md"
    pdf = source / "ATHO_WHITE_PAPER.pdf"
    files = ROOT / "assets/files"
    files.mkdir(exist_ok=True)
    shutil.copyfile(pdf, files / "atho-whitepaper.pdf")
    shutil.copyfile(source / "ATHO_TECHNICAL_SPECIFICATION.pdf", files / "atho-technical-specification.pdf")
    page = BeautifulSoup((ROOT / "index.html").read_text(), "html.parser")
    page.title.string = "Atho White Paper | Version 1.0"
    page.find("link", rel="canonical")["href"] = "https://atho.io/whitepaper"
    for meta in page.select('meta[property="og:title"], meta[property="og:description"], meta[name="description"], meta[name="twitter:title"], meta[name="twitter:description"]'):
        meta["content"] = "Atho Version 1.0 white paper: peer-to-peer electronic cash, Lattice and Hash signatures, proof of work, issuance, and wallet safety."
    page.select_one('meta[property="og:url"]')["content"] = "https://atho.io/whitepaper"
    page.select_one('meta[name="twitter:image:alt"]')["content"] = "Atho Version 1.0 white paper"
    main_node = page.select_one("main")
    for link in page.select('.site-nav a[href^="#"]'):
        link["href"] = "./" + link["href"]
    main_node.clear()
    main_node["class"] = "container paper-shell"
    toolbar = BeautifulSoup('<div class="paper-toolbar"><span>WHITE PAPER · VERSION 1.0 · 10 DECEMBER 2026</span><a class="button button-primary" href="./assets/files/atho-whitepaper.pdf" download>Download PDF ↓</a></div>', "html.parser")
    main_node.append(toolbar)
    article = page.new_tag("article", attrs={"class": "paper-content"})
    rendered = markdown.markdown(md.read_text(), extensions=["tables", "fenced_code", "sane_lists", "toc"])
    content = BeautifulSoup(rendered, "html.parser")
    for link in content.select('a[href]'):
        if Path(link["href"]).name in {"ATHO_TECHNICAL_SPECIFICATION.md", "ATHO_TECHNICAL_SPECIFICATION.pdf"}:
            link["href"] = "./assets/files/atho-technical-specification.pdf"
    for table in content.select("table"):
        wrapper = content.new_tag("div", attrs={"class": "docs-table-wrap", "tabindex": "0", "role": "region", "aria-label": "Paper comparison table"})
        table.wrap(wrapper)
        hint = content.new_tag("p", attrs={"class": "table-scroll-hint"})
        hint.string = "Comparison table · swipe horizontally or use the arrow keys to see every column."
        wrapper.insert(0, hint)
    for number, diagram in enumerate(content.select("pre"), 1):
        figure = content.new_tag("figure", attrs={"class": "paper-figure"})
        diagram.wrap(figure)
        caption = content.new_tag("figcaption", attrs={"id": f"paper-diagram-{number}"})
        caption.string = "Protocol diagram · original layout preserved. Swipe horizontally or use the arrow keys if needed."
        figure.insert(0, caption)
        diagram["tabindex"] = "0"
        diagram["role"] = "region"
        diagram["aria-labelledby"] = f"paper-diagram-{number}"
        if "Block n-1" in diagram.get_text():
            block_fields = ["previous hash", "commitments", "time / target", "proof of work"]
            source_rows = [line for line in diagram.get_text().splitlines() if line.startswith("|")]
            if len(source_rows) != len(block_fields) or any(row.count(field) != 3 for row, field in zip(source_rows, block_fields)):
                raise SystemExit("Paper block diagram changed: review the mobile equivalent before publishing")
            diagram["class"] = "paper-chain-original"
            caption.string = "Block linkage · each new block commits to its predecessor. The same chain is stacked on narrow screens."
            chain = content.new_tag("div", attrs={"class": "paper-block-chain", "role": "group", "aria-label": "Three linked blocks, oldest to newest"})
            for label in ["Block n-1", "Block n", "Block n+1"]:
                card = content.new_tag("div", attrs={"class": "paper-block"})
                title = content.new_tag("h3")
                title.string = label
                card.append(title)
                fields = content.new_tag("ul")
                for field in block_fields:
                    item = content.new_tag("li")
                    item.string = field
                    fields.append(item)
                card.append(fields)
                chain.append(card)
            figure.append(chain)
    article.append(content)
    main_node.append(article)
    (ROOT / "whitepaper.html").write_text(str(page).rstrip() + "\n")

    points = []
    for year in range(101):
        height = year * BLOCKS_PER_YEAR
        atoms = supply_atoms(height)
        issued = atoms - supply_atoms(max(0, height - BLOCKS_PER_YEAR)) if year else 0
        points.append({"year": year, "height": height, "supply_atoms": atoms,
                       "supply_atho": f"{atoms // ATOMS}.{atoms % ATOMS:08d}",
                       "year_issuance_atoms": issued})
    assert supply_atoms(0) == 0
    assert supply_atoms(7_000_000) == 15_875_000 * ATOMS
    assert supply_atoms(7_000_001) == 15_875_000 * ATOMS + TAIL
    assert points[100]["supply_atoms"] == 21_067_625 * ATOMS
    payload = {"source_commit": revision, "years": 100, "blocks_per_protocol_year": BLOCKS_PER_YEAR,
               "target_seconds": 35, "unit": "integer atoms; 100000000 atoms per ATHO",
               "note": "Target-cadence projection, not a calendar prediction or a hard supply cap.", "points": points}
    (files / "supply-100-years.json").write_text(json.dumps(payload, indent=2) + "\n")
    # Include each reward-era boundary, not just year-end samples, in the vector curve.
    heights = sorted({p["height"] for p in points} | {i * ERA_BLOCKS for i in range(1, 8)})
    x = lambda h: 90 + h / (100 * BLOCKS_PER_YEAR) * 860
    y = lambda a: 320 - (a / ATOMS) / 24_000_000 * 270
    line = " ".join(f"{x(h):.2f},{y(supply_atoms(h)):.2f}" for h in heights)
    ticks = "".join(f'<text x="{90+i*8.6}" y="350" text-anchor="middle">{i}</text>' for i in [0, 10, 25, 50, 75, 100])
    grid = "".join(f'<path d="M90 {y(i*ATOMS):.2f}H950" stroke="#233044"/><text x="76" y="{y(i*ATOMS)+5:.2f}" text-anchor="end">{i//1_000_000}M</text>' for i in [0, 8_000_000, 16_000_000, 24_000_000])
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 400" role="img" aria-labelledby="title desc">
<title id="title">ATHO supply over 100 protocol years</title><desc id="desc">Seven finite eras reach 15.875 million after about 7.77 years. The permanent tail increases supply to 21,067,625 ATHO at year 100. No hard maximum.</desc>
<rect width="1000" height="400" rx="12" fill="#06090f"/><g font-family="monospace" font-size="16" fill="#b9cbe2">{grid}{ticks}<text x="90" y="30">ATHO SUPPLY</text><text x="500" y="385" text-anchor="middle">Protocol years at target cadence</text><text x="430" y="90" fill="#91bfff">15.875M soft cap → permanent tail</text></g>
<polyline points="{line}" fill="none" stroke="#5aa2ff" stroke-width="3" stroke-linejoin="round"/>
</svg>'''
    (files / "supply-100-years.svg").write_text(svg + "\n")
    mobile_line = " ".join(f"{75+h/(100*BLOCKS_PER_YEAR)*490:.2f},{y(supply_atoms(h)):.2f}" for h in heights)
    mobile_ticks = "".join(f'<text x="{75+i*4.9}" y="354" text-anchor="middle">{i}</text>' for i in [0, 25, 50, 75, 100])
    mobile_grid = "".join(f'<path d="M75 {y(i*ATOMS):.2f}H565" stroke="#233044"/><text x="62" y="{y(i*ATOMS)+7:.2f}" text-anchor="end">{i//1_000_000}M</text>' for i in [0, 8_000_000, 16_000_000, 24_000_000])
    mobile_svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 400" role="img" aria-labelledby="title desc"><title id="title">100-year ATHO supply projection</title><desc id="desc">Supply reaches 21,067,625 ATHO at year 100. The permanent tail continues, with no hard maximum.</desc><rect width="600" height="400" rx="12" fill="#06090f"/><g font-family="monospace" font-size="22" fill="#b9cbe2">{mobile_grid}{mobile_ticks}<text x="75" y="30">ATHO SUPPLY</text><text x="320" y="390" text-anchor="middle">Protocol years</text></g><polyline points="{mobile_line}" fill="none" stroke="#5aa2ff" stroke-width="4" stroke-linejoin="round"/></svg>'''
    (files / "supply-100-years-mobile.svg").write_text(mobile_svg + "\n")
    source_paths = ["docs/whitepaper/ATHO_WHITE_PAPER.md", "docs/whitepaper/ATHO_TECHNICAL_SPECIFICATION.md",
                    "ATHO_WHITE_PAPER.pdf", "ATHO_TECHNICAL_SPECIFICATION.pdf"]
    dirty = bool(subprocess.check_output(["git", "-C", str(source), "status", "--porcelain", "--", *source_paths], text=True).strip())
    manifest = {"source_commit": revision, "source_documents_dirty": dirty,
                "whitepaper_source_sha256": hashlib.sha256(md.read_bytes()).hexdigest(),
                "whitepaper_pdf_sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
                "technical_specification_source_sha256": hashlib.sha256((source / source_paths[1]).read_bytes()).hexdigest(),
                "technical_specification_pdf_sha256": hashlib.sha256((source / source_paths[3]).read_bytes()).hexdigest(),
                "reviewed_on": date.today().isoformat(), "status": "Experimental Launch V1; public explorer follows testnet"}
    (files / "source-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Published matching paper and 100-year supply projection from {revision[:7]}")


if __name__ == "__main__":
    main()
