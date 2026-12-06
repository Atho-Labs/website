# Atho Website

Static public site for `atho.io`.

## Current Pages

- `index.html`: protocol homepage and current network status
- `docs.html`: searchable, section-based implementation documentation
- `networks.html`: isolated network modes, ports, and current availability
- `join.html`: desktop and headless build guide
- `roadmap.html`: project status and launch gates
- `explore/index.html`: mainnet Explorer coming-soon page
- `contact.html`: security, source, and community channels

## Source-Grounded Content

The public copy tracks the current Atho source repository:

- 35-second target blocks with per-block retargeting over a bounded 24-interval window
- Falcon-512 transaction authorization
- SHA3-384 block proof of work
- seven 1,000,000-block finite reward eras beginning at 8 ATHO
- 15,875,000 ATHO soft-cap milestone through height 7,000,000
- permanent 0.0625 ATHO tail reward from height 7,000,001, with no hard maximum supply
- serialized-byte fee anti-spam policy; transaction proof of work is not part of Launch V1
- adaptive 1,000,000-3,000,000-vbyte block budget within 12,000,000-byte/weight hard bounds
- mandatory X25519 + ML-KEM-768 encrypted P2P transport on public modes
- loopback-only raw RPC and HTTP API boundaries
- desktop and headless operator/wallet binaries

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

`assets/files/atho-whitepaper.pdf` is copied from the current source repository
and is the only protocol PDF published in the deployment bundle. Research-only
private-layer and channel papers are intentionally excluded from implemented
feature claims and downloads.

## Local Preview

```bash
python3 runweb.py --open
```

Default URL: `http://127.0.0.1:8081/`

## IONOS Bundle

```bash
bash scripts/build_ionos_bundle.sh
```

This rebuilds:

- `ionos-upload/`
- `ionos-upload.zip`

The generated static bundle contains the pinned, read-only public testnet API
address used by the live Explorer and homepage status check.
