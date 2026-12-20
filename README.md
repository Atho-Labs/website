# Atho Website

Static public site for `atho.io`.

## Current Pages

- `index.html`: protocol homepage and current network status
- `docs.html`: searchable, section-based implementation documentation
- `whitepaper.html`: matching Version 1.0 paper, in the website’s dark theme, with PDF download
- `simulator.html` (`/simulator`): browser-local Monetary Policy Lab, linked from the Technology menu, documentation and footer
- `networks.html`: isolated network modes, ports, and current availability
- `join.html`: desktop and headless build guide
- `roadmap.html`: project status and launch gates
- `explore/index.html` (`/explore/`): live testnet explorer dashboard and detail views
- `contact.html`: security, source, and community channels

The homepage hero links directly to the live testnet Explorer. Public status
copy distinguishes testnet availability from the scheduled mainnet launch;
countdown expiry does not assert that mainnet has activated. Shared polish
keeps touch targets, focus indicators and reduced-motion behavior consistent.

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

Mainnet is not publicly active. The Explorer follows a separate current testnet
archive node. Regnet remains the disposable local development mode.

## Documentation Architecture

- `assets/js/docs-content.js`: documentation sections, aliases, and HTML content
- `assets/js/docs.js`: navigation, search, hash routing, and previous/next flow
- `assets/js/site-data.js`: homepage cards, network constants, links, and footer
- `assets/js/site.js`: shared rendering, social actions, interaction, and navigation
- `explore/index.html`, `assets/js/explorer.mjs`, `assets/css/explorer.css`: responsive explorer
- `assets/js/explorer-config.mjs`: explicit public API/network identity configuration
- `assets/js/explorer-layout.mjs`: bounded proportional mempool layout and precise block-age labels
- `server/`: read-only gateway, canonical analytics index, service templates and tests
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

For the private, real-data explorer preview run `bash scripts/preview_explorer.sh`,
then open **http://127.0.0.1:8082/explore/**. Keep that terminal open. The script
reuses an existing healthy local preview/tunnel and reconnects a newly started
tunnel after interruptions. Plain `runweb.py` serves the static site only; the
explorer also needs its loopback API tunnel on port 8090. No public deployment
or GitHub push is performed by the preview command.

Public pages use `/docs`, `/whitepaper`, `/join`, `/networks`, `/roadmap` and
`/contact` and `/simulator`; the home page is `/` and Explorer is `/explore/`. The IONOS bundle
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
assets. The public Explorer is a live testnet dashboard; backend services are
deployed separately and excluded from the static bundle. See [server/README.md](server/README.md)
for the API hostname, service layout, network identity and verification commands.
GitHub’s configured IONOS Deploy Now workflow handles hosting deployment separately;
building the ZIP alone does not prove that atho.io has changed.

## Monetary Policy Lab

The black/cobalt responsive lab keeps supply, counterfactual caps, holding
dilution, hypothetical cap/price, nominal/real value, mining revenue, payment
fees and conditional resource capacity in one shared, validated scenario.
The default is the tail milestone, five years, $1M cap, 0.5% cap CAGR and a
$10,000 holding—not live market data. No wallet connection or price feed.

The starting view has five main controls, a plain-English outcome and larger,
high-contrast results. An always-available “Edit inputs” shortcut opens the mobile
scenario drawer. Custom time, holdings units, policy comparisons, fees and mining
settings remain in grouped “More options” disclosures. Non-default advanced
assumptions are flagged explicitly; simplifying the view never resets them.
Secondary charts and extra presets expand on demand. Expanded charts remeasure
their viewport so labels stay readable rather than magnifying a hidden chart.

- `assets/files/monetary-config.json`: versioned Launch V1 baseline, source commit,
  fee floor and ASWB resource constants; compare against the recorded source
  before updating. Simulation does not modify consensus.
- `assets/js/monetary-engine.mjs`: pure BigInt issuance/height arithmetic,
  rational year conversion, cap clipping and log-domain valuation selectors.
- `assets/js/simulator.mjs`: shared state, validated URL sharing, presets,
  session-only comparison snapshots, responsive SVG charts, synchronized
  inspectors, lazy accessible data tables and local CSV/PNG exports.
- `assets/css/simulator.css`: scoped layout; mobile collapsible scenario and
  chart axes sized for the viewport rather than scaled-down desktop text.

Protocol-year mode deliberately uses **900,820** blocks, matching the monetary
policy: floor(86,400/35) × 365. Exact 365-day mode instead uses the rational
31,536,000/35 cadence (901,028 whole blocks in the first year); custom cadence
changes projection only. Endpoints are always computed from the same origin.
Ceilings of 21M/84M/105M are counterfactual Atho schedules, not other assets’
emissions; fully issued denominators are separately labeled.

Fee policy modes use measured raw/vbyte sizes and the actual profile-aware floor;
manual mode and direct fees are explicitly illustrative/user-supplied. Capacity
is only a conditional packing bound using entered sizes, signer groups and
overhead. It is not supported/measured TPS, a serialization estimator, a block
template validator, or an attack-cost model. Current real chain limits, relay,
UTXO, script and dust checks remain separate. Mining totals use either disclosed
constant-price snapshots or midpoint-priced cumulative intervals.

Run after starting the preview on port 8082:

```bash
python3 scripts/check_simulator.py --base http://127.0.0.1:8082
python3 -m unittest discover -s scripts -p 'test_clean_routes.py'
python3 scripts/check_public_site.py --base http://127.0.0.1:8082
python3 scripts/build_simulator_card.py
```

The simulator browser check also runs `scripts/test_monetary_engine.mjs` inside
Chromium (Node is optional). It checks boundary vectors, real break-even,
extreme values, validated sharing, six viewport widths, mobile navigation and
CSV/PNG downloads. The share-card generator rebuilds a deterministic native
SVG and 1200×630 PNG advertised by the simulator’s Open Graph/Twitter tags.
Search/social platforms control their own preview caches.
