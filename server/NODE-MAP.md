# Explorer node geography

`GET /api/v1/explorer/node-map` returns country aggregates, observation time,
unknown counts and observer coverage. Like other explorer data it is wrapped in
the mainnet identity envelope. Arbitrary query parameters are rejected.

Only live handshake-ready connections are counted. Public IPv4, IPv6 and mapped
IPv4 addresses are normalized and deduplicated by IP, not by socket port. Private,
reserved, multicast, CGNAT and malformed addresses are excluded. Discovery address
books are not evidence of a live node. A public IP is not a person, unique node or
proof of an open listening port. This is a partial observation, never a census.

## Data and attribution

Geometry is a simplified, self-hosted derivative of Natural Earth 1:110m countries
(v5.1.2), public domain. Country markers use label positions, not node coordinates.
Small territories absent from this scale remain in the country list and totals.
IP country estimates use DB-IP Country Lite (CC BY 4.0, reduced accuracy, monthly
editions). Both providers and the DB-IP license are linked in each map view.

Regenerate geometry:

```sh
python3 scripts/build_node_map_data.py --world assets/media/node-world.json
```

Download the current CSV gzip from the official
[DB-IP download page](https://db-ip.com/db/download/ip-to-country-lite), then build
a **new** SQLite path with `--country-csv`, `--database` and `--edition YYYY-MM`.
Check the provider's published file checksums and row count. Install the result as
`/var/lib/atho-explorer/geo-country.sqlite`, readable by the gateway service only.
Replace it atomically; no gateway or node restart is needed for database refresh.
Refresh monthly. The UI warns when an edition is over 63 days old. A missing or
corrupt database never invents locations: public IPs remain counted as unlocated.
Provider ranges are stored; peer addresses and peer history are not written.

## Optional multi-observer coverage

Without private configuration, the endpoint covers only its local observer.
To combine up to four observers, provision a mode-0600 service-owned file at
`/var/lib/atho-explorer/map-observers.json`. It contains `key` (a shared randomly
generated secret of at least 64 characters) and `origins` (up to three other HTTPS
origins, no paths, userinfo or query). Keep this file out of Git, the Pages bundle,
command arguments, logs and frontend code. Restart gateways **one at a time**;
do not restart full nodes or miners.

Observers exchange daily rotating HMAC-SHA256 IP tokens and country codes through
`/explorer/node-map-share`, requiring `X-Atho-Map-Key`. Unauthorized requests get
404. Authenticated responses are `no-store`; redirect following is disabled so
credentials cannot follow a redirect. The public endpoint strips all identifiers
and publishes only the deduplicated country totals. Tokens are not authentication
for node consensus; they are a privacy boundary for this read-only map service.

Cross-observer snapshots older than 120 seconds, with mismatching genesis/network,
wrong token epoch, malformed records or oversized payloads are discarded. Country
disagreement for one token becomes unlocated. Failure of an observer produces an
explicit partial-coverage count; failure of all observers produces 503, not zero
nodes. Midnight token rollover can briefly reduce coverage until caches refresh.
The map is approximate: connections change between non-simultaneous samples.

Version-2 private shares add normalized IP family and per-IP connection/direction
counts. Public country rows expose only aggregate IPv4/IPv6 peer counts, connection
sightings and the number of observers seeing those peers. Public connection totals
sum observer links; they are not deduplicated peer counts or a network-wide census.
Direction is relative to the observer, not proof a peer is publicly reachable.
New collectors accept old private shares, but mark detailed statistics incomplete
and return null for unavailable details rather than inventing zeroes. Core node
protocols, consensus, peer limits and wallet behavior are unchanged.

## Bounded work and verification

Private samples are coalesced and cached for 50 seconds; public unions for 55
seconds. These expire before the 60-second browser poll to avoid a repeated old
snapshot at a cache boundary. Node reads use existing bounded
slots. A separate four-worker map pool isolates slow observer DNS/TLS from the
dashboard pool. The entire collection has a 3.5-second deadline, with three-second
HTTPS socket timeouts and a 512 KiB response cap. Late work is bounded by that
pool rather than blocking the response or spawning threads. Database queries use the indexed IP
range table and no external geolocation API. Frontend assets are self-hosted;
geography loads separately from the dashboard and only on Overview / Network.
Expanded map dialogs pause dashboard replacement, but a single independent map
clock continues refreshing both inline and expanded geography once per minute.
The two views share the same request. Hidden tabs pause checks and catch up on
visibility return. Zoom, country selection and focus survive map updates. The
countdown is hidden from screen readers to avoid one-second live announcements.
The map owns its client-side snapshot cache and bypasses the generic API cache;
two overlapping 60-second caches could otherwise skip a refresh at the boundary.
No tile SDK is loaded.

```sh
python3 -m unittest discover -s server -q
python3 scripts/check_explorer_node_map.py
python3 scripts/test_network_content.py
```

Browser checks replay explicitly synthetic geography and dashboard fixtures
without accessing wallet files or live nodes. They cover seven viewport widths, both placements, selection,
zoom, expansion, Escape/focus restoration and empty, unlocated, stale, partial,
invalid and unavailable feeds. Synthetic counts are never deployment data.
