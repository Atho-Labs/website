# Atho — Official Website, Web Wallet & Explorer

The official public source repository for [atho.io](https://atho.io): the Atho
website, browser-based Web Wallet, blockchain Explorer, documentation and
supporting API services. Built around a shared black-and-cobalt design, with
responsive layouts for desktop and mobile.

This repository makes the Web Wallet and Explorer source available alongside
the website—not just their public pages. Developers can inspect the interfaces,
review the service boundaries, run local previews and contribute improvements.

**Contact:** [genull@proton.me](mailto:genull@proton.me) ·
[Official contact page](https://atho.io/contact) ·
[Atho Labs on GitHub](https://github.com/Atho-Labs)

## Explore Atho

| Project | Public page | Source and documentation |
| --- | --- | --- |
| Official website | [atho.io](https://atho.io) | [Homepage](index.html), [shared styles](assets/css/), [shared scripts](assets/js/) |
| Web Wallet — Beta v0.01 | [Open Web Wallet](https://atho.io/webwallet/) | [Wallet guide](webwallet/README.md), [browser interface](webwallet/), [Rust/WASM engine](webwallet/engine/), [wallet gateway](server/web_wallet_preview.py) |
| Wallet safety education | [Read before using the wallet](https://atho.io/webwallet/education/) | [Education page](webwallet/education/index.html) |
| Wallet how-to guide | [Create, receive, send and recover](https://atho.io/wallet-guide) | [Wallet Guide](wallet-guide.html) |
| Public node guide | [Open your node to incoming peers](https://atho.io/public-node) | [Portmap and desktop setup](public-node.html) |
| Blockchain Explorer | [Open Explorer](https://atho.io/explore/) | [Explorer interface](explore/index.html), [client code](assets/js/explorer.mjs), [backend and operations guide](server/README.md) |
| Protocol documentation | [Documentation](https://atho.io/docs) · [Whitepaper](https://atho.io/whitepaper) | [Documentation content](assets/js/docs-content.js), [published papers](assets/files/) |

### Web Wallet

Create a new 12-word wallet or import an existing recovery phrase, manage
profile-aware addresses, receive payments with QR codes and review payments
before signing. The wallet supports both Atho signature profiles, encrypted
browser storage, encrypted backup downloads, optional separate send-passphrase
protection and automatic locking. Keys are generated and transactions signed
in the browser; the gateway does not hold wallet keys.

Use the Web Wallet for small, everyday balances. Read the
[wallet safety guide](https://atho.io/webwallet/education/) before setup and
keep an offline recovery backup: clearing browser site data can remove the
local wallet. For substantial holdings, use a verified desktop wallet or an
appropriate offline/cold-storage workflow. An online browser wallet is not
air-gapped.

Network selection does not imply that both networks are available. Testnet and
mainnet have separate identities and configuration; an unavailable mainnet
connection must never fall back to testnet. Local header and inclusion checks
do not eliminate reliance on the indexed service for current unspent state and
history. See the [wallet implementation and testing guide](webwallet/README.md)
for recovery limits, trust boundaries, build instructions and regression checks.

### Explorer

Browse blocks, transactions and addresses; inspect pending network activity,
holder distribution, mining information and historical charts. The open source
includes the responsive browser interface and the read-only gateway/indexer.
The validating full node and API services run separately from static website
hosting. See the [service guide](server/README.md) for network configuration,
indexing, API boundaries and operational checks.

## Quick start

```bash
git clone https://github.com/Atho-Labs/website.git
cd website
python3 runweb.py --open
```

Open **http://127.0.0.1:8081/** or
**http://127.0.0.1:8081/webwallet/**. The launcher includes the restricted local
wallet gateway; a generic static server alone cannot provide wallet API routes.
For the dedicated wallet preview, run `python3 server/web_wallet_preview.py`
and open **http://127.0.0.1:8083/webwallet/**. Explorer API setup and the
real-data preview are described below and in [server/README.md](server/README.md).
Use disposable test wallets for development—never real recovery phrases in
tests, screenshots, issues or logs.

## Contributing and reporting issues

Use [GitHub Issues](https://github.com/Atho-Labs/website/issues) for ordinary
bugs, documentation corrections and feature requests. Include the affected
page, browser/device, selected network, version or commit, and reproducible
steps. Review the relevant wallet or service guide and run the checks for the
component you change before opening a pull request.

Report security concerns privately to
[genull@proton.me](mailto:genull@proton.me?subject=Atho%20Website%20Security%20Report).
Do not post recovery phrases, private keys, passwords, API credentials or
sensitive diagnostic data. Atho support does not need your recovery phrase.

## Publishing

Current Core release: [v1.0.1](https://github.com/Atho-Labs/Atho-Core/releases/tag/v1.0.1).
The homepage and [releases page](releases.html) link to its signed source archive,
verification materials, compatibility guidance and synchronization/explorer patch
notes. This is source-only, not a prebuilt desktop installer. The Web Wallet
keeps its separate Beta version. Update these labels and run
`python3 scripts/test_release_content.py` and
`python3 scripts/check_release_page.py` when publishing a new Core release.

**Cloudflare Pages publishes this website automatically from GitHub `main`.**
The workflow stays simple: edit, commit and push. Cloudflare runs the gateway
regression checks, builds the public-only bundle and publishes it to
`https://atho.io` and `https://www.atho.io`. Confirm the **Cloudflare Pages**
commit check succeeds before announcing a release; a Git push alone does not
prove publication. Keep wallet users on their original hostname: browser wallet
storage belongs to that exact origin.

Build settings, security headers, verification and rollback instructions are in
[hosting/cloudflare/README.md](hosting/cloudflare/README.md). The full node and
wallet/Explorer API services remain on the existing VPS and deploy separately.
No backend source or credentials are included in the public bundle. IONOS
workflows and bundle tooling are retained for manual rollback only; ordinary
pushes no longer invoke IONOS Deploy Now.

## Current Pages

- `public-node.html` (`/public-node`): an illustrated, mobile-friendly desktop guide to Portmap.io, OpenVPN, safe P2P forwarding, explicit endpoint advertisement, external verification and shutdown. Provider illustrations are labeled; the native-client capture uses an isolated offline demo. No account credentials or live wallet information are used. Run `python3 scripts/test_public_node_content.py` and `python3 scripts/check_public_node_guide.py` before publishing guide changes.

- `index.html`: protocol homepage and current network status
- `docs.html`: searchable, section-based implementation documentation
- `whitepaper.html`: matching Version 1.0 paper, in the website’s dark theme, with PDF download
- `simulator.html` (`/simulator`): browser-local Monetary Policy Lab, linked from the Technology menu, documentation and footer
- `networks.html`: isolated network modes, ports, and current availability
- `join.html`: desktop and headless build guide
- `roadmap.html`: project status and launch gates
- `explore/index.html` (`/explore/`): mainnet explorer dashboard and detail views
- `contact.html`: security, source, and community channels

The homepage hero links to the Web Wallet, mainnet Explorer and official
[Atho-Core downloads](https://github.com/Atho-Labs/Atho-Core). Nodes are online
at genesis; block production awaits operator activation. Public testnet is offline. Shared polish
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

The Explorer defaults to mainnet with bounded failover across four validating
archive gateways. Testnet selection displays an offline notice; private testnets
require explicitly configured peers. Regnet remains the disposable development mode.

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

## IONOS Bundle (manual rollback)

```bash
bash scripts/build_ionos_bundle.sh
```

This rebuilds:

- `ionos-upload/`
- `ionos-upload.zip`

The generated static bundle includes the matching public papers and projection
assets. The public Explorer is a mainnet dashboard; backend services are
deployed separately and excluded from the static bundle. See [server/README.md](server/README.md)
for the API hostname, service layout, network identity and verification commands.
The retained IONOS workflow is manual-only. Cloudflare Pages is the active
publishing provider; building this ZIP does not update either hosting service.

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
