# Atho mainnet services

The public website explorer is `https://atho.io/explore/`. Its read-only HTTPS
API is `https://74-208-219-116.sslip.io/api/v1`, served by Caddy on the IONOS VPS.
The temporary hostname points at the explorer node; change `assets/js/explorer-config.mjs`
and the Caddy hostname when a dedicated domain is ready. The website never
selects mainnet by date. Network ID and genesis are checked on both sides.

## Mainnet staging and deployment layout

- Build the current core source and verify the staged file checksums before installation.
- Node binaries: `/opt/atho-mainnet/bin/athod`, `atho-cli`, `atho-mine` and `atho-address`.
- Fresh archive data: `/var/lib/atho-mainnet`; old testnet directories are not reused.
- Node service: `atho-mainnet-node.service`, non-root `atho` user.
- Gateway: `/opt/atho-explorer/server/explorer_gateway.py`, Python 3.11+ stdlib.
- Derived SQLite/WAL index: `/var/lib/atho-explorer/index-mainnet.sqlite`, separate
  non-login `atho-explorer` user, gateway service with a 384 MiB memory limit.
- Caddy terminates HTTPS on ports 80/443. Mainnet P2P is TCP port 56000.
- Raw RPC 9010, node HTTP 8080 and gateways 8090/8091 bind **only to loopback**.
  Signed-transaction relay is enabled; mining and administrative APIs are disabled.
  No server wallet or private payout keys are installed. RPC uses the
  node's owner-only cookie; no operator password is embedded in this repo.

Install the included service templates after installing the binaries and
creating their service users/data directories. Caddy is the only public HTTPS
entry point; never publish the underlying node or gateway ports directly. Use
`systemctl status atho-mainnet-node atho-explorer-gateway atho-web-wallet-gateway caddy` for status.
Never copy an incompatible old chain into the fresh directory.

The repeatable operator installer is `install_mainnet.py`. It checks a staged
SHA-256 manifest, backs up previous service configuration, stops inventoried
testnet services, installs separate mainnet data/index paths, and verifies the
pinned genesis and block-zero status. It never deletes chain data or starts a
miner. Credentials, payout lists and the staging archive stay outside Git.

`atho-mainnet-miner.service` is disabled and additionally requires an explicit
root-created `/etc/atho-mainnet/MINING_APPROVED` marker. Do not create that marker
until the operator authorizes activation. The three miner hosts hold the
validated public payout list at `/etc/atho-mainnet/reward-addresses.txt`; no
private keys are needed. The native miner advances its address after an accepted
block and wraps after the final address. A process restart currently starts at
the first address again, which can reuse a receive address but does not lose
funds. CPU budgets reserve one core for validation and networking.

Public testnet is offline. Private testnets require explicitly configured peers
from [Atho-Core](https://github.com/Atho-Labs/Atho-Core). Browser wallets default
to mainnet while retaining separately scoped local testnet wallets. The browser
engine, gateways and explorer all pin the current mainnet genesis hash.

## Data and operational boundaries

The full node alone validates consensus. The gateway is an allowlisted GET
proxy and a rebuildable public-data analytics index, not a wallet, miner,
signer, consensus implementation, or remote RPC tunnel. It checks network
identity, caps responses at 4 MiB, limits upstream concurrency to four and
gateway workers to 24, and rate-limits clients (5 requests/s, burst 30).
Identical upstream lookups share one in-flight request, including consistent
not-found errors. Each upstream/snapshot cache also has an 8 MiB serialized-byte
budget, not just an entry limit. Oversized full-block indexing reads fall back
to summaries and bounded transaction/input/output pages, never a larger cap.
Caddy must remain the only public path to the loopback gateway so forwarded
client addresses come from the trusted local reverse proxy. CORS allows only
the Atho website and the two documented local preview origins.

The index scans canonical blocks in bounded batches, marks spent outputs
atomically and rolls back disconnected blocks, including spent flags. It
never mutates the node database. Analytics show their indexed height while
catching up. Public error messages and logs omit URL/search histories and
credentials. Peer IP addresses are removed from the public peer endpoint.

Small blocks use a complete bounded node response rather than separate reads
for every transaction. Holder rankings use an indexed materialized balance
table updated in the same transaction as spent outputs; migration and reorg
rollback rebuild it from canonical outputs. Dashboard/holder snapshots are
bounded to 128 cache entries and coalesce concurrent cold requests. Pagination
remains bounded; no unbounded history is loaded into the browser.
Detail pages load a lightweight tip instead of requiring dashboard analytics.
The browser caps streamed response bytes before JSON parsing and bounds its
cached payloads to 8 MiB as well as 150 entries.
Transient browser requests use bounded failover between fixed HTTPS gateways; not-found, wrong
network, oversized and rate-limit responses are not blindly retried. Failed
refreshes preserve the last successful view with an explicit stale-data notice;
missing/noncanonical records are not kept as current data. Hash search falls
back from transaction to block only on a genuine not-found response.
Each configured host runs its own validating node and gateway. Fixed HTTPS
origins are listed in `assets/js/mainnet-network.mjs`; normal reads prefer the
last healthy endpoint. All responses must match the network and pinned genesis.
This is availability failover, not independent quorum verification. Uncertain
transaction broadcasts are never automatically replayed across endpoints.

The dashboard samples up to 500 newest pending transactions. Extra pages are
combined only while their node mempool fingerprints match; a changing pool
falls back to its first consistent page. The default Fit activity map fills
the graphic with pending activity, with tile areas proportional to pending
vbytes so quiet periods remain readable. Omitted pending bytes are grouped.
The separate capacity meter always shows actual block-budget usage. Block
scale restores capacity-relative tile areas with unused vbyte capacity dark. It is
not a proposed miner template or a promise of next-block inclusion: raw bytes,
signature work and miner policy can constrain a block independently. Fee-rate
statistics describe only shown transactions. Mainnet is the default; selecting
testnet shows an offline notice and repository link, never relabeled mainnet data.

The explorer has its own compact header/footer. Its share image is generated
from the tracked SVG and existing brand mark with
`python3 scripts/build_explorer_share.py` (1200 by 630 pixels).

Amounts are stored as integer atoms and served as decimal strings in derived
results. The browser formats these with BigInt to eight decimals. Output
totals include change and self-transfers, not economic payment volume.
Historical fees are calculated from canonical indexed prevouts minus outputs;
fee/profile enrichment is withheld unless the requested block hash matches.
Signature profiles are classified from **spent inputs**, not destinations;
coinbase is excluded from profile-adoption statistics. Holder lists are
addresses, not identities; immature mining rewards are included. Mining
distribution is reward-address distribution, not an assertion about pools.
The overview and transaction browser cover the last seven days. Chart points
open their exact UTC time bucket; pagination fixes its start/end timestamps so
new arrivals do not shift the current results. `/explorer/transactions` accepts
bounded `limit`, `offset`, `since` and `until` parameters (at most 30 days).
`/explorer/series?days=1|7|30` uses hourly bins for 1/7 days and four-hour bins
for 30 days, with true timestamp spacing and partial edge bins. Missing
difficulty/work-rate estimates remain gaps. Work rate uses observed header work
and elapsed time within each bin; it is not a network census. Detail timestamps
use the visitor's local time. Output-value charts include change. Holder rank
bands and listed balances share one database snapshot; their percentages use
all funded-address balances, not a market price or a count of people.
Live block/mempool tiles retain their DOM identity for lightweight transitions;
reduced-motion preferences disable animation. Copy icons preserve full identifiers.
All inline line charts support mouse/finger scrubbing with a timestamp/value
readout and keyboard point selection. Inline touch gestures leave vertical page
scrolling available; automatic polling pauses during an active drag. Expanded
charts default to scrubbing too, with an explicit Pan toggle for moving a zoomed
window; wheel/pinch zoom and keyboard controls remain available. Pointer updates
are animation-frame bounded and do not fetch additional data.
Chart summaries show the displayed UTC date range and the arithmetic mean per
observed bin/point; zeroes count, missing values do not, and partial bins are not
extrapolated. Zoom/pan recomputes the summary for the visible observations.
The overview block strip supports native touch scrolling, mouse dragging,
keyboard navigation and accessible left/right arrow controls without a visible
scrollbar. Subtle blue chain links connect adjacent block tiles and move with
the existing live-update animations. The overview has no milestone sharing,
health strip, separate refresh card or header refresh button. Data updates every
eight seconds; browser offline/online events also trigger warnings/recovery.
Delayed/stale updates are indicated in the existing status/notice area, without
an additional card; a successful refresh clears the warning.
Overview transaction activity and signature profiles are stacked at full width.
Every chart has an Expand control, including the mempool map, balance donut and
profile distribution. Expanded views are local snapshots, require no additional
API request, and pause automatic background refresh until closed. Native modal
focus handling supports keyboard navigation, Escape and a visible Close control.
Expand controls are icon-only with accessible labels. Expanded line charts
support mouse-wheel and pinch zoom (bounded to 32×, with tighter observation-based
limits for sparse data), explicit drag-to-pan, reset and keyboard selection.
Pinch sensitivity is softened, moving two fingers pans the visible range, and
gesture redraws are coalesced to animation frames. Chart gestures stay within
the modal without magnifying or clipping the page; pointer cancellation clears
gesture state. Tap/hover readouts show the nearest observed value and UTC
time; an explicit link opens transaction buckets. Null observations stay gaps,
and these interactions reuse the loaded data without extra API requests.
Restrained semantic accents distinguish transaction IDs (violet), addresses
(soft blue), values (pale green) and fees (muted gold). Mining reward badges retain
their original muted slate styling. Explicit profile labels remain
authoritative; address colors do not infer a signature profile. Subtle hover
transitions honor reduced-motion preferences without continuous animation.
Block identifiers use a distinct muted peach accent, shared by block detail
headings and hashes; transaction/address detail identifiers retain their list
colors. The Network view presents chain identity and chain-derived metrics,
not the explorer host's uptime, software, peer counts or operational status.
It no longer requests peer telemetry to render that view. Backend monitoring
and public API contracts are unchanged; delayed-data warnings remain visible.
Block details include ordinary grid rows with clickable/copyable on-chain
recipients, the actual coinbase output total, included transaction fees and
transaction count. There is no separate reward card or summary panel. This does
not identify or authenticate a miner/pool operator.
Reward output reads are bounded to 25; split rewards link to the paged transaction
for more. Later block transaction pages fetch just the first transaction to
locate the reward. Failed optional output reads do not hide the block summary;
genesis and non-address outputs are labeled without inventing an address.
Before analytics enrichment, a complete bounded reward-output page can supply
the payout total through exact integer-atom addition; partial output pages are
never presented as the total, and unsafe numeric amounts are not rounded.
Mempool fee colors use fixed bands (≤1, >1–2, >2–5, >5–10, >10 atoms/vB),
shared with the visible legend. Color does not promise mining priority. The
top-aligned summary distinguishes whole-pool totals from shown-sample statistics.
Search uses an icon-only action and a concise in-field placeholder, with full
search instructions retained in its accessible label. Complete addresses trigger
a debounced read-only `/address-check` preview, including unfunded addresses of
either supported profile. Editing clears stale results; hashes and heights do
not trigger address checks. Wrong-network inputs are identified without showing
a fabricated check. The check is a comparison aid, not proof of ownership.
The explorer presents one full node's observation, not a network-wide census.

After a node/index restart, verify `/status`, `/explorer/dashboard` and their
genesis hashes, compare the node and analytics tip, then follow a new block.
Keep normal host security updates and firewall maintenance in place. Monitor
disk space, chain growth, node peer count and index lag. Snapshot the derived
SQLite database with SQLite's backup API if needed; never copy a live WAL
database without its transaction-consistent backup procedure.

## Verification

The simplest local test command (starts the private SSH tunnel and preview,
cleans up the tunnel when you stop it) is:

```sh
bash scripts/preview_explorer.sh
```

For a separately managed tunnel instead:

```sh
ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8090:127.0.0.1:8090 root@74.208.219.116
```

Localhost previews automatically use `http://127.0.0.1:8090/api/v1` rather
than the prepared public hostname. Open `http://127.0.0.1:8082/explore/`.

```sh
python3 -m unittest discover -s server -v
python3 runweb.py --port 8082 --no-open
python3 scripts/check_explorer.py
python3 scripts/check_explorer_recovery.py
python3 scripts/check_explorer_refinements.py
python3 scripts/check_explorer_chart_gestures.py
python3 scripts/check_explorer_block_rewards.py
python3 scripts/check_live_explorer.py
python3 scripts/check_public_site.py --base http://127.0.0.1:8082
python3 scripts/check_mainnet_transport.py
python3 scripts/build_cloudflare.py
```

Browser checks require Python Playwright and installed Google Chrome. Explorer
fixtures are synthetic, never production data. The Cloudflare Pages bundle
excludes this entire `server/` directory; backend services deploy separately to
the VPSs. Monitor storage growth: the small VPS disks are not a long-term
capacity guarantee for archive nodes. Both AWS bootstrap instances use attached
static IPv4 addresses. Keep those allocations attached: releasing a static IP
requires updating the bootstrap list, HTTPS origins and deployed configuration.
