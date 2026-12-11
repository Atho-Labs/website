# Atho Website

Static public site for `atho.io`.

## Current Pages

- `index.html`: protocol homepage and current network status
- `docs.html`: searchable, section-based implementation documentation
- `whitepaper.html`: matching Version 1.0 paper, in the website’s dark theme, with PDF download
- `networks.html`: isolated network modes, ports, and current availability
- `join.html`: desktop and headless build guide
- `roadmap.html`: project status and launch gates
- `explore/index.html`: mainnet Explorer coming-soon page
- `contact.html`: security, source, and community channels

## Source-Grounded Content

The public copy tracks the current Atho source repository:

- 35-second target blocks with per-block retargeting over a bounded 24-interval window
- Lattice Falcon-512 and Hash SLH-DSA-SHAKE-128s transaction authorization
- SHA3-384 block proof of work
- seven 1,000,000-block finite reward eras beginning at 8 ATHO
- 15,875,000 ATHO soft-cap milestone through height 7,000,000
- permanent 0.0625 ATHO tail reward from height 7,000,001, with no hard maximum supply
- profile-aware fee floor: max(600, raw bytes) atoms for Lattice; max(600, vbytes) for Hash; no transaction proof of work
- adaptive 1,000,000-3,000,000-vbyte block budget within 12,000,000-byte/weight hard bounds
- mandatory X25519 + ML-KEM-768 encrypted P2P transport on public modes
- loopback-only raw RPC and HTTP API boundaries
- desktop and headless wallets: both profiles by default, optional single-profile scope, matching recovery and offline signing
- ASWB-01 parent-derived 31,000–93,000 shared work units: Lattice group 1, Hash group 64
- reset development P2P/storage namespace; work-aware validation, mining and durable epoch state;
  mainnet performance and multi-node qualification remain separate release gates
- light-client headers/proofs, compact filters, durable change cursor and WebSocket events; authenticated non-spend proofs are not provided

Mainnet is not publicly active. The Explorer is a static coming-soon experience
until mainnet launches. Regnet remains the disposable local development mode.

## Documentation Architecture

- `assets/js/docs-content.js`: documentation sections, aliases, and HTML content
- `assets/js/docs.js`: navigation, search, hash routing, and previous/next flow
- `assets/js/site-data.js`: homepage cards, network constants, links, and footer
- `assets/js/site.js`: shared rendering, social actions, interaction, and navigation
- `explore/index.html`: static mainnet Explorer coming-soon experience
- `assets/css/site.css`: shared black-and-cobalt responsive design system

Older hash routes are mapped to the closest current section where practical.

## Public Download

`assets/files/atho-whitepaper.pdf` and the referenced technical-specification PDF
are copied from the source commit recorded in `assets/files/source-manifest.json`.
The manifest hashes both papers' Markdown/PDF and records whether the source
documents were uncommitted during generation. Published refreshes must use
committed sources. `whitepaper.html` renders the same Markdown
source as the paper; its tables and sections retain the website’s dark theme. Research-only
private-layer and channel papers are intentionally excluded from implemented
feature claims and downloads.

## Local Preview

Public pages use `/docs`, `/whitepaper`, `/join`, `/networks`, `/roadmap` and
`/contact`; the home page is `/` and Explorer is `/explore/`. The IONOS bundle
includes `.htaccess`: legacy `.html` requests redirect permanently to their
clean equivalent, with query strings retained. HTML filenames remain internal.
`runweb.py` mirrors these routes for local previews (plain `http.server` does not).

The browser/search favicons reuse the existing blue mark with transparency,
matching the original browser icon. The Apple touch icon keeps an opaque black tile.
Rebuild with `python3 scripts/build_brand_icons.py`; all pages advertise the
same transparent ICO, 96/192px PNG and Apple touch icon. Search engines choose when to
recrawl and whether to display the icon; deployment does not force an immediate
search-result refresh.

```bash
python3 runweb.py --open
```

Default URL: `http://127.0.0.1:8081/`

## Content synchronization and checks

```bash
python3 scripts/sync_public_documents.py ../Atho-Alpha-main
python3 scripts/check_public_site.py
```

The generator requires Python-Markdown and BeautifulSoup; browser checks require
Python Playwright and Google Chrome. Start the local preview before checks.
`assets/files/source-manifest.json` records the source commit and paper hashes.
The 100-year supply SVG and all 101 annual JSON samples use integer atoms and
900,820 whole blocks per 365-day protocol year. The curve includes era boundaries.
This is target-cadence accounting, not a calendar prediction or a hard cap.
Website summaries must also be reviewed against the source when refreshing papers.

`brand.css` preserves the established black/cobalt presentation independently of
the in-progress base CSS cleanup; `polish.css` owns current responsive fixes.

## IONOS Bundle

```bash
bash scripts/build_ionos_bundle.sh
```

This rebuilds:

- `ionos-upload/`
- `ionos-upload.zip`

The generated static bundle includes the matching public papers and projection
assets. The public Explorer is a mainnet coming-soon page, not a testnet dashboard.
GitHub’s configured IONOS Deploy Now workflow handles hosting deployment separately;
building the ZIP alone does not prove that atho.io has changed.
